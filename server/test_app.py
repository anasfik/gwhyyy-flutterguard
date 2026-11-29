"""Contract tests for the private operations WSGI app.

Run: python3 -m unittest discover -s server -p 'test_*.py' -v
"""
import base64
import hashlib
import io
import json
import os
import sqlite3
import tempfile
import time
import unittest
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from threading import Event, Thread
from urllib.request import Request, urlopen
from wsgiref.simple_server import make_server
from wsgiref.util import setup_testing_defaults

import app as fg

USER = "owner"
PASSWORD = "s3cret"
ORIGIN = "https://flutterguard.dev"


def make_hash(password=PASSWORD):
    salt = b"0123456789abcdef"
    return "scrypt$" + salt.hex() + "$" + hashlib.scrypt(
        password.encode(), salt=salt, n=16384, r=8, p=1, dklen=32
    ).hex()


def auth_header(user=USER, password=PASSWORD):
    token = base64.b64encode(f"{user}:{password}".encode()).decode()
    return "Basic " + token


EVENT = b'{"schema":1,"event":"cli.completed"}'


class AppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = os.path.join(self.tmp.name, "analytics.sqlite3")
        self.env_keys = ("FG_DB_PATH", "FG_ADMIN_USER", "FG_ADMIN_HASH", "FG_PUBLIC_ORIGIN")
        self.saved = {k: os.environ.get(k) for k in self.env_keys}
        os.environ["FG_DB_PATH"] = self.db
        os.environ["FG_ADMIN_USER"] = USER
        os.environ["FG_ADMIN_HASH"] = make_hash()
        os.environ["FG_PUBLIC_ORIGIN"] = ORIGIN

    def tearDown(self):
        for k, v in self.saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def call(self, path, method="GET", body=b"", headers=None):
        environ = {}
        setup_testing_defaults(environ)
        environ.update(
            PATH_INFO=path,
            REQUEST_METHOD=method,
            QUERY_STRING="",
            CONTENT_TYPE=(headers or {}).get("Content-Type", ""),
            CONTENT_LENGTH=str(len(body)),
            **{"wsgi.input": io.BytesIO(body)},
        )
        for key, value in (headers or {}).items():
            environ["HTTP_" + key.upper().replace("-", "_")] = value
        captured = {}

        def start(status, headers, exc_info=None):
            captured["status"] = status
            captured["headers"] = {k.lower(): v for k, v in headers}

        chunks = b"".join(fg.application(environ, start))
        captured["body"] = chunks
        return captured

    def admin_headers(self, extra=None):
        headers = {"Authorization": auth_header(), "X-FG-Admin": "1"}
        headers.update(extra or {})
        return headers

    def stats(self):
        r = self.call("/api/admin/stats", headers={"Authorization": auth_header()})
        self.assertEqual(r["status"].split()[0], "200", r["body"])
        return json.loads(r["body"])

    # -- public contract -------------------------------------------------
    def test_api_contract_and_readiness(self):
        docs = self.call("/api")
        self.assertEqual(docs["status"].split()[0], "200")
        self.assertIn("/api/events", docs["body"].decode())
        health = self.call("/api/health")
        self.assertEqual(health["status"].split()[0], "200")
        self.assertEqual(json.loads(health["body"])["status"], "ok")

    def test_event_exact_body_accepted_and_counted(self):
        r = self.call("/api/events", "POST", EVENT, {"Content-Type": "application/json"})
        self.assertEqual(r["status"].split()[0], "204", r["body"])
        self.assertEqual(r["body"], b"")
        self.assertEqual(self.stats()["totals"]["cli_completed"], 1)

    def test_event_rejects_extra_keys_bool_schema_and_wrong_values(self):
        bad_bodies = [
            b'{"schema":1,"event":"cli.completed","path":"/tmp/x"}',
            b'{"schema":true,"event":"cli.completed"}',
            b'{"schema":"1","event":"cli.completed"}',
            b'{"schema":1.0,"event":"cli.completed"}',
            b'{"schema":1,"event":"cli.failed"}',
            b'{"schema":1,"event":[]}',
            b'{"schema":1,"event":{}}',
            b'{"schema":1,"event":null}',
            b'{"schema":1,"event":"cli.completed","schema":1}',
            b'{"schema":1}',
            b'{"event":"cli.completed"}',
            b'[]',
            b'not-json',
            b'',
        ]
        for body in bad_bodies:
            with self.subTest(body=body):
                r = self.call("/api/events", "POST", body, {"Content-Type": "application/json"})
                self.assertEqual(r["status"].split()[0], "400", r["body"])
        self.assertEqual(self.stats()["totals"]["cli_completed"], 0)

    def test_event_requires_json_content_type_and_bounds_body(self):
        r = self.call("/api/events", "POST", EVENT, {"Content-Type": "text/plain"})
        self.assertEqual(r["status"].split()[0], "415", r["body"])
        big = b'{"schema":1,"event":"cli.completed","pad":"' + b"x" * 9000 + b'"}'
        r = self.call("/api/events", "POST", big, {"Content-Type": "application/json"})
        self.assertEqual(r["status"].split()[0], "413", r["body"])

    def test_event_rejects_cross_origin_write(self):
        r = self.call("/api/events", "POST", EVENT,
                      {"Content-Type": "application/json", "Origin": "https://evil.example"})
        self.assertEqual(r["status"].split()[0], "403", r["body"])
        r = self.call("/api/events", "POST", EVENT,
                      {"Content-Type": "application/json", "Sec-Fetch-Site": "cross-site"})
        self.assertEqual(r["status"].split()[0], "403", r["body"])
        self.assertEqual(self.stats()["totals"]["cli_completed"], 0)

    def test_internal_collector_allowlists_routes_and_ignores_query(self):
        ok = self.call("/_collect", "POST", b"", {"X-FG-Route": "/flutter-security/?utm=x&ip=1.2.3.4"})
        self.assertEqual(ok["status"].split()[0], "204")
        self.call("/_collect", "POST", b"", {"X-FG-Route": "/admin/secret?x=1"})
        self.call("/_collect", "GET", b"", {"X-FG-Route": "/flutter-security/index.md?y=2"})
        data = self.stats()
        routes = data["totals"]["routes"]
        self.assertEqual(routes, {"/flutter-security/": 2})
        with closing(sqlite3.connect(self.db)) as conn:
            cols = {row[1] for row in conn.execute("PRAGMA table_info(counts)")}
        self.assertEqual(cols, {"day", "kind", "key", "n"})
        blob = json.dumps(data)
        for forbidden in ("utm", "1.2.3.4", "user", "session", "referrer"):
            self.assertNotIn(forbidden, blob)

    # -- owner controls --------------------------------------------------
    def test_admin_requires_auth_and_sends_private_headers(self):
        r = self.call("/api/admin/stats")
        self.assertEqual(r["status"].split()[0], "401")
        self.assertIn("www-authenticate", r["headers"])
        self.assertEqual(r["headers"]["cache-control"], "no-store")
        self.assertEqual(r["headers"]["x-robots-tag"], "noindex")
        self.assertNotIn(b"cli_completed", r["body"])
        good = self.call("/api/admin/stats", headers={"Authorization": auth_header()})
        self.assertEqual(good["status"].split()[0], "200")
        self.assertEqual(good["headers"]["cache-control"], "no-store")
        self.assertEqual(good["headers"]["x-robots-tag"], "noindex")

    def test_admin_fails_closed_without_configuration(self):
        os.environ.pop("FG_ADMIN_HASH")
        r = self.call("/api/admin/stats", headers={"Authorization": auth_header()})
        self.assertEqual(r["status"].split()[0], "503")
        self.assertNotIn(b"cli_completed", r["body"])
        os.environ["FG_ADMIN_USER"] = ""
        os.environ["FG_ADMIN_HASH"] = make_hash()
        r = self.call("/api/admin/stats", headers={"Authorization": auth_header()})
        self.assertEqual(r["status"].split()[0], "503")

    def test_admin_rejects_wrong_user_and_password(self):
        for headers in (
            {"Authorization": auth_header(user="other")},
            {"Authorization": auth_header(password="wrong")},
            {"Authorization": "Bearer nope"},
        ):
            with self.subTest(headers=headers):
                r = self.call("/api/admin/stats", headers=headers)
                self.assertEqual(r["status"].split()[0], "401")

    def test_settings_requires_admin_header_valid_bool_and_same_origin(self):
        body = b'{"enabled":false}'
        bad = [
            (body, {"Authorization": auth_header()}),
            (body, self.admin_headers({"Origin": "https://evil.example"})),
            (b'{"enabled":1}', self.admin_headers()),
            (b'{"enabled":false,"extra":1}', self.admin_headers()),
            (b'{"enabled":"false"}', self.admin_headers()),
        ]
        for payload, headers in bad:
            with self.subTest(payload=payload, headers=headers):
                r = self.call("/api/admin/settings", "POST", payload,
                              {"Content-Type": "application/json", **headers})
                self.assertIn(r["status"].split()[0], ("400", "403"), r["body"])
        ok = self.call("/api/admin/settings", "POST", body,
                       {"Content-Type": "application/json", **self.admin_headers({"Origin": ORIGIN})})
        self.assertEqual(ok["status"].split()[0], "200")
        self.assertFalse(json.loads(ok["body"])["enabled"])

    def test_malformed_admin_write_keeps_private_headers(self):
        for payload in (b'{"enabled":', b'{"enabled":true,}', b'{"enabled":true,"extra":1}'):
            with self.subTest(payload=payload):
                r = self.call("/api/admin/settings", "POST", payload,
                              {"Content-Type": "application/json", **self.admin_headers()})
                self.assertEqual(r["status"].split()[0], "400", r["body"])
                self.assertEqual(r["headers"]["cache-control"], "no-store")
                self.assertEqual(r["headers"]["x-robots-tag"], "noindex")
        big = b'{"enabled":true,"pad":"' + b"x" * 9000 + b'"}'
        r = self.call("/api/admin/settings", "POST", big,
                      {"Content-Type": "application/json", **self.admin_headers()})
        self.assertEqual(r["status"].split()[0], "413", r["body"])
        self.assertEqual(r["headers"]["x-robots-tag"], "noindex")
        public = self.call("/api/events", "POST", b'not-json',
                           {"Content-Type": "application/json"})
        self.assertEqual(public["status"].split()[0], "400")
        self.assertNotIn("x-robots-tag", public["headers"])

    def test_pause_waits_for_inflight_increment(self):
        self.call("/api/health")  # initialise schema
        entered, release = Event(), Event()
        original = fg.increment
        results = {}

        def slow_increment(conn, *args):
            entered.set()
            release.wait(5)
            return original(conn, *args)

        def post_event():
            results["event"] = self.call("/api/events", "POST", EVENT,
                                         {"Content-Type": "application/json"})

        def pause():
            results["pause"] = self.call(
                "/api/admin/settings", "POST", b'{"enabled":false}',
                {"Content-Type": "application/json", **self.admin_headers()})

        fg.increment = slow_increment
        try:
            event_thread = Thread(target=post_event, daemon=True)
            event_thread.start()
            self.assertTrue(entered.wait(3), "event never reached increment")
            pause_thread = Thread(target=pause, daemon=True)
            pause_thread.start()
            time.sleep(0.3)
            with closing(sqlite3.connect(self.db)) as conn:
                still_enabled = conn.execute("SELECT enabled FROM settings WHERE id=1").fetchone()[0]
            self.assertEqual(still_enabled, 1,
                             "pause committed while an event increment was in flight")
            release.set()
            event_thread.join(timeout=6)
            pause_thread.join(timeout=6)
        finally:
            release.set()
            fg.increment = original
        self.assertEqual(results["event"]["status"].split()[0], "204")
        self.assertEqual(results["pause"]["status"].split()[0], "200")
        data = self.stats()
        self.assertFalse(data["enabled"])
        self.assertEqual(data["totals"]["cli_completed"], 1)

    def test_settings_pauses_both_collection_sources_and_keeps_counts(self):
        self.call("/api/events", "POST", EVENT, {"Content-Type": "application/json"})
        self.call("/_collect", "POST", b"", {"X-FG-Route": "/"})
        off = self.call("/api/admin/settings", "POST", b'{"enabled":false}',
                        {"Content-Type": "application/json", **self.admin_headers()})
        self.assertEqual(off["status"].split()[0], "200")
        self.assertEqual(self.call("/api/events", "POST", EVENT,
                                   {"Content-Type": "application/json"})["status"].split()[0], "503")
        self.assertEqual(self.call("/_collect", "POST", b"",
                                   {"X-FG-Route": "/cli/"})["status"].split()[0], "204")
        data = self.stats()
        self.assertFalse(data["enabled"])
        self.assertEqual(data["totals"]["cli_completed"], 1)
        self.assertEqual(data["totals"]["routes"], {"/": 1})
        on = self.call("/api/admin/settings", "POST", b'{"enabled":true}',
                       {"Content-Type": "application/json", **self.admin_headers()})
        self.assertEqual(on["status"].split()[0], "200")
        self.assertEqual(self.call("/api/events", "POST", EVENT,
                                   {"Content-Type": "application/json"})["status"].split()[0], "204")
        self.assertEqual(self.stats()["totals"]["cli_completed"], 2)

    # -- storage behaviour ----------------------------------------------
    def test_retention_keeps_only_90_utc_days(self):
        self.call("/api/health")
        old = (date.today() - timedelta(days=100)).isoformat()
        edge = (date.today() - timedelta(days=89)).isoformat()
        with closing(sqlite3.connect(self.db)) as conn:
            conn.execute("INSERT INTO counts(day,kind,key,n) VALUES(?,?,?,?)", (old, "route", "/", 9))
            conn.execute("INSERT INTO counts(day,kind,key,n) VALUES(?,?,?,?)", (edge, "route", "/", 3))
            conn.commit()
        self.call("/api/events", "POST", EVENT, {"Content-Type": "application/json"})
        data = self.stats()
        self.assertEqual(data["retention_days"], 90)
        self.assertNotIn(old, [d["day"] for d in data["days"]])
        self.assertEqual(sum(d["cli_completed"] for d in data["days"] if d["day"] == edge), 0)
        self.assertEqual(data["totals"]["routes"], {"/": 3})

    def test_concurrent_increments_are_exact(self):
        def post(_):
            return self.call("/api/events", "POST", EVENT,
                             {"Content-Type": "application/json"})["status"]

        with ThreadPoolExecutor(max_workers=8) as pool:
            statuses = list(pool.map(post, range(200)))
        self.assertEqual(set(statuses), {"204 No Content"}, set(statuses))
        self.assertEqual(self.stats()["totals"]["cli_completed"], 200)

    def test_export_is_aggregate_attachment_json(self):
        self.call("/api/events", "POST", EVENT, {"Content-Type": "application/json"})
        r = self.call("/api/admin/export", headers={"Authorization": auth_header()})
        self.assertEqual(r["status"].split()[0], "200")
        self.assertIn("attachment", r["headers"].get("content-disposition", ""))
        self.assertEqual(r["headers"]["cache-control"], "no-store")
        payload = json.loads(r["body"])
        self.assertEqual(payload["totals"]["cli_completed"], 1)
        self.assertEqual(payload["retention_days"], 90)

    def test_dashboard_and_assets_are_private(self):
        for path, mime in (("/dashboard", "text/html"),
                           ("/dashboard/dashboard.css", "text/css"),
                           ("/dashboard/dashboard.js", "javascript")):
            with self.subTest(path=path):
                blocked = self.call(path)
                self.assertEqual(blocked["status"].split()[0], "401")
                self.assertEqual(blocked["headers"]["cache-control"], "no-store")
                self.assertNotIn(b"cli_completed", blocked["body"])
                ok = self.call(path, headers={"Authorization": auth_header()})
                self.assertEqual(ok["status"].split()[0], "200")
                self.assertIn(mime, ok["headers"]["content-type"])
                self.assertEqual(ok["headers"]["x-robots-tag"], "noindex")

    def test_real_loopback_http(self):
        server = make_server("127.0.0.1", 0, fg.application)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = "http://127.0.0.1:%d" % server.server_port
        try:
            req = Request(base + "/api/events", data=EVENT, method="POST",
                          headers={"Content-Type": "application/json"})
            with urlopen(req, timeout=3) as resp:
                self.assertEqual(resp.status, 204)
            req = Request(base + "/api/admin/stats", method="GET",
                          headers={"Authorization": auth_header()})
            with urlopen(req, timeout=3) as resp:
                self.assertEqual(json.loads(resp.read())["totals"]["cli_completed"], 1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
