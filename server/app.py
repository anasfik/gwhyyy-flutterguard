"""Private operations API and dashboard. stdlib WSGI; Gunicorn is the runner.

No identifiers, raw events, IPs, headers or query strings are stored: only daily
counters keyed by event name / allowlisted public route.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import sqlite3
import threading
from contextlib import closing, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

SITE_ROUTES = frozenset({
    "/", "/cli/", "/privacy/", "/about/", "/contact/", "/changelog/",
    "/flutter-security/", "/flutter-apk-inspection/", "/proguard-flutter/",
    "/mobsf-alternative/", "/flutter-security-checklist/", "/flutter-release-corpus/",
})
EVENTS = frozenset({"cli.completed"})
RETENTION_DAYS = 90
MAX_BODY = 4096
REASONS = {200: "OK", 204: "No Content", 400: "Bad Request", 401: "Unauthorized",
           403: "Forbidden", 404: "Not Found", 413: "Payload Too Large",
           415: "Unsupported Media Type", 503: "Service Unavailable"}
SCRYPT = (16384, 8, 1, 32)
HASH_RE = re.compile(r"^scrypt\$([0-9a-f]{32})\$([0-9a-f]{64})$")
HERE = Path(__file__).resolve().parent
DASHBOARD = {
    "/dashboard": ("dashboard.html", "text/html; charset=utf-8"),
    "/dashboard/": ("dashboard.html", "text/html; charset=utf-8"),
    "/dashboard/dashboard.css": ("dashboard.css", "text/css; charset=utf-8"),
    "/dashboard/dashboard.js": ("dashboard.js", "application/javascript; charset=utf-8"),
}


def respond(status, body=b"", content_type=None, private=False, extra=None):
    headers = [
        ("Content-Type", content_type or "application/json; charset=utf-8"),
        ("Cache-Control", "no-store"),
        ("Referrer-Policy", "no-referrer"),
    ]
    if private:
        headers.append(("X-Robots-Tag", "noindex"))
    headers.extend(extra or [])
    return status, headers, body if isinstance(body, bytes) else json.dumps(body).encode()


def json_respond(status, payload, private=False, extra=None):
    return respond(status, payload, "application/json; charset=utf-8", private, extra)


def error(status, message, private=False, extra=None):
    return json_respond(status, {"error": message}, private, extra)


_INIT_LOCK = threading.Lock()
_INITIALISED = set()


def connect():
    path = os.environ.get("FG_DB_PATH", "")
    if not path:
        raise RuntimeError("no database configured")
    with _INIT_LOCK:
        if path not in _INITIALISED:
            with closing(sqlite3.connect(path, timeout=10, isolation_level=None)) as setup:
                setup.execute("PRAGMA busy_timeout=10000")
                setup.execute("PRAGMA journal_mode=WAL")
                setup.execute("CREATE TABLE IF NOT EXISTS counts ("
                              "day TEXT NOT NULL, kind TEXT NOT NULL, key TEXT NOT NULL, "
                              "n INTEGER NOT NULL, PRIMARY KEY(day,kind,key))")
                setup.execute("CREATE TABLE IF NOT EXISTS settings ("
                              "id INTEGER PRIMARY KEY CHECK(id=1), enabled INTEGER NOT NULL)")
                setup.execute("INSERT OR IGNORE INTO settings(id,enabled) VALUES(1,1)")
            _INITIALISED.add(path)
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)
    conn.execute("PRAGMA busy_timeout=10000")
    return conn


def enabled(conn):
    row = conn.execute("SELECT enabled FROM settings WHERE id=1").fetchone()
    return bool(row[0]) if row else True


@contextmanager
def write_tx(conn):
    """Serialise kill-switch changes with collection check+increment."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def purge(conn, today):
    cutoff = (today - timedelta(days=RETENTION_DAYS - 1)).isoformat()
    conn.execute("DELETE FROM counts WHERE day < ?", (cutoff,))


def increment(conn, day, kind, key):
    conn.execute(
        "INSERT INTO counts(day,kind,key,n) VALUES(?,?,?,1) "
        "ON CONFLICT(day,kind,key) DO UPDATE SET n=n+1", (day, kind, key))


def normalize_route(raw):
    """Only a fixed allowlist; query strings and unknown paths are discarded."""
    path = raw.split("?", 1)[0]
    if path in SITE_ROUTES:
        return path
    for suffix in ("/index.html", "/index.md"):
        if path.endswith(suffix):
            candidate = path[:-len(suffix)] + "/"
            if candidate in SITE_ROUTES:
                return candidate
    return None


def read_json(environ, private=False):
    try:
        length = int(environ.get("CONTENT_LENGTH") or "0")
    except (TypeError, ValueError):
        return None, error(400, "invalid body", private)
    if length == 0:
        return None, error(400, "invalid body", private)
    if length > MAX_BODY:
        return None, error(413, "body too large", private)
    ctype = (environ.get("CONTENT_TYPE") or "").split(";", 1)[0].strip().lower()
    if ctype != "application/json":
        return None, error(415, "json required", private)
    raw = environ["wsgi.input"].read(length)
    if len(raw) != length:
        return None, error(400, "invalid body", private)

    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError("duplicate key")
            obj[key] = value
        return obj

    try:
        return json.loads(raw.decode("utf-8"), object_pairs_hook=unique), None
    except (ValueError, UnicodeDecodeError):
        return None, error(400, "invalid json", private)


def write_allowed(environ):
    if environ.get("HTTP_SEC_FETCH_SITE") == "cross-site":
        return False
    origin = environ.get("HTTP_ORIGIN")
    if not origin:
        return True  # CLI/curl; custom admin header still required for writes
    expected = os.environ.get("FG_PUBLIC_ORIGIN", "")
    return bool(expected) and origin.rstrip("/") == expected.rstrip("/")


def authorize(environ):
    """Return (authorized, failure response). Missing config fails closed."""
    user = os.environ.get("FG_ADMIN_USER", "")
    raw = os.environ.get("FG_ADMIN_HASH", "")
    match = HASH_RE.fullmatch(raw) if user and raw else None
    if not match:
        return False, error(503, "admin unavailable", True)
    header = environ.get("HTTP_AUTHORIZATION", "")
    if not header.startswith("Basic "):
        return False, unauthorized()
    try:
        decoded = base64.b64decode(header[6:], validate=True).decode("utf-8")
    except (ValueError, UnicodeDecodeError):
        return False, unauthorized()
    sent_user, sep, sent_password = decoded.partition(":")
    if not sep:
        return False, unauthorized()
    salt, expected = bytes.fromhex(match.group(1)), bytes.fromhex(match.group(2))
    try:
        actual = hashlib.scrypt(sent_password.encode(), salt=salt,
                                n=SCRYPT[0], r=SCRYPT[1], p=SCRYPT[2], dklen=SCRYPT[3])
    except ValueError:
        actual = b"\0" * len(expected)
    if hmac.compare_digest(sent_user.encode(), user.encode()) and hmac.compare_digest(actual, expected):
        return True, None
    return False, unauthorized()


def unauthorized():
    return error(401, "authentication required", True,
                 [("WWW-Authenticate", 'Basic realm="FlutterGuard operations", charset="UTF-8"')])


def build_stats(conn, today):
    rows = conn.execute("SELECT day,kind,key,n FROM counts WHERE day <= ? ORDER BY day",
                        (today.isoformat(),)).fetchall()
    route_totals, cli_total = {}, 0
    by_day = {}
    for day, kind, key, n in rows:
        if kind == "event" and key in EVENTS:
            cli_total += n
            by_day.setdefault(day, {})["cli"] = by_day.setdefault(day, {}).get("cli", 0) + n
        elif kind == "route" and key in SITE_ROUTES:
            route_totals[key] = route_totals.get(key, 0) + n
            per = by_day.setdefault(day, {})
            per.setdefault("routes", {})[key] = per.setdefault("routes", {}).get(key, 0) + n
    days = []
    first = today - timedelta(days=RETENTION_DAYS - 1)
    for offset in range(RETENTION_DAYS):
        day = (first + timedelta(days=offset)).isoformat()
        per = by_day.get(day, {})
        days.append({"day": day, "cli_completed": per.get("cli", 0),
                     "routes": per.get("routes", {})})
    return {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "retention_days": RETENTION_DAYS,
        "enabled": enabled(conn),
        "totals": {"cli_completed": cli_total,
                   "route_requests": sum(route_totals.values()),
                   "routes": route_totals},
        "days": days,
    }


def route_request(environ, path, method):
    private = path.startswith("/api/admin") or path.startswith("/dashboard")

    if path == "/api" and method == "GET":
        return json_respond(200, {
            "service": "FlutterGuard operations",
            "retention_days": RETENTION_DAYS,
            "privacy": "Daily aggregate counters only. No identifiers, IPs, headers, "
                       "query strings or raw events are stored. Public traffic is "
                       "bot-influenced and cannot identify users or installations.",
            "endpoints": {
                "GET /api": "this document",
                "GET /api/health": "readiness",
                "POST /api/events": 'exact body {"schema":1,"event":"cli.completed"}, returns 204',
                "GET /api/admin/stats": "owner only, daily totals",
                "GET /api/admin/export": "owner only, aggregate JSON download",
                "POST /api/admin/settings": 'owner only, {"enabled":true|false}, X-FG-Admin: 1',
            },
        })

    if path == "/api/health" and method == "GET":
        try:
            with closing(connect()) as conn:
                enabled(conn)
        except sqlite3.Error:
            return error(503, "unavailable")
        return json_respond(200, {"status": "ok"})

    if path == "/api/events" and method == "POST":
        if not write_allowed(environ):
            return error(403, "cross-origin write rejected")
        payload, failure = read_json(environ)
        if failure:
            return failure
        if (not isinstance(payload, dict) or set(payload) != {"schema", "event"}
                or type(payload["schema"]) is not int or payload["schema"] != 1
                or not isinstance(payload["event"], str) or payload["event"] not in EVENTS):
            return error(400, "invalid event")
        today = datetime.now(timezone.utc).date()
        with closing(connect()) as conn, write_tx(conn):
            if not enabled(conn):
                return error(503, "collection paused")
            increment(conn, today.isoformat(), "event", "cli.completed")
            purge(conn, today)
        return respond(204)

    # Internal-only collector: nginx does not proxy this path publicly and the
    # service binds loopback. It stores only an allowlisted route per UTC day.
    if path == "/_collect" and method in ("GET", "POST"):
        route = normalize_route(environ.get("HTTP_X_FG_ROUTE", ""))
        if route:
            today = datetime.now(timezone.utc).date()
            with closing(connect()) as conn, write_tx(conn):
                if enabled(conn):
                    increment(conn, today.isoformat(), "route", route)
                    purge(conn, today)
        return respond(204)

    if private:
        ok, failure = authorize(environ)
        if not ok:
            return failure
        today = datetime.now(timezone.utc).date()

        if path in ("/api/admin/stats", "/api/admin/export") and method == "GET":
            with closing(connect()) as conn:
                purge(conn, today)
                stats = build_stats(conn, today)
            if path == "/api/admin/export":
                return json_respond(200, stats, True,
                                    [("Content-Disposition", 'attachment; filename="fg-aggregate.json"')])
            return json_respond(200, stats, True)

        if path == "/api/admin/settings" and method == "POST":
            if environ.get("HTTP_X_FG_ADMIN") != "1" or not write_allowed(environ):
                return error(403, "admin write rejected", True)
            payload, failure = read_json(environ, True)
            if failure:
                return failure
            if (not isinstance(payload, dict) or set(payload) != {"enabled"}
                    or type(payload["enabled"]) is not bool):
                return error(400, "invalid settings", True)
            with closing(connect()) as conn, write_tx(conn):
                conn.execute("UPDATE settings SET enabled=? WHERE id=1",
                             (int(payload["enabled"]),))
            return json_respond(200, {"enabled": payload["enabled"]}, True)

        if path in DASHBOARD and method == "GET":
            filename, content_type = DASHBOARD[path]
            body = (HERE / filename).read_bytes()
            return respond(200, body, content_type, True)

    return error(404, "not found", private)


class Application:
    def __call__(self, environ, start_response):
        try:
            status, headers, body = route_request(
                environ, environ.get("PATH_INFO", "/"), environ.get("REQUEST_METHOD", "GET"))
        except (sqlite3.Error, OSError, RuntimeError):
            private = environ.get("PATH_INFO", "/").startswith(("/api/admin", "/dashboard"))
            status, headers, body = error(503, "unavailable", private)
        start_response("%d %s" % (status, REASONS.get(status, "Unknown")), headers)
        return [body]


application = Application()
