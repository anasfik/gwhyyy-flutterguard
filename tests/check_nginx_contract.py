#!/usr/bin/env python3
"""Isolated nginx contract checks for the private backend and mirror.

Run: python3 tests/check_nginx_contract.py
Uses throwaway configs on loopback ports; never touches host nginx or user
containers. Requires the installed nginx binary and a git checkout for the
pre-change nginx.conf parity comparison.
"""
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (" :: " + str(detail) if detail else ""))
    if not ok:
        FAILS.append(name)


class Capture(BaseHTTPRequestHandler):
    def _handle(self):
        length = int(self.headers.get("Content-Length") or "0")
        body = self.rfile.read(length) if length else b""
        self.server.seen.append({
            "method": self.command,
            "path": self.path,
            "headers": {k.lower(): v for k, v in self.headers.items()},
            "body": body,
        })
        self.send_response(204 if self.path in ("/_collect", "/api/events") else 200)
        self.end_headers()
        if self.path not in ("/_collect", "/api/events"):
            self.wfile.write(b'{"status":"ok"}')

    do_GET = _handle
    do_POST = _handle

    def log_message(self, *args):
        pass


def make_config(repo_conf, directory, port, capture_port, prefix):
    directory.mkdir(parents=True, exist_ok=True)
    text = repo_conf.read_text()
    lines, seen_listen = [], False
    for line in text.splitlines():
        if re.match(r"^\s*listen\s", line):
            if seen_listen:
                continue
            lines.append("    listen 127.0.0.1:%d;" % port)
            seen_listen = True
        else:
            lines.append(line)
    text = "\n".join(lines) + "\n"
    text = text.replace("root /usr/share/nginx/html;", "root %s;" % ROOT)
    text = re.sub(r"proxy_pass http://127\.0\.0\.1:\d+",
                  "proxy_pass http://127.0.0.1:%d" % capture_port, text)
    text = text.replace("/var/log/nginx/access.log", str(directory / (prefix + "-access.log")))
    site = directory / (prefix + "-site.conf")
    site.write_text(text)
    wrapper = directory / (prefix + "-wrapper.conf")
    wrapper.write_text(
        "worker_processes 1;\ndaemon off;\n"
        "error_log %s info;\npid %s;\nevents { worker_connections 64; }\n"
        "http {\n"
        "access_log %s;\n"
        "client_body_temp_path %s/body;\nproxy_temp_path %s/proxy;\n"
        "fastcgi_temp_path %s/fastcgi;\nuwsgi_temp_path %s/uwsgi;\n"
        "scgi_temp_path %s/scgi;\n"
        "include %s;\n}\n" % (
            directory / (prefix + "-error.log"), directory / (prefix + "-nginx.pid"),
            directory / (prefix + "-combined.log"), directory, directory,
            directory, directory, directory, site))
    return wrapper


def request(port, path, method="GET", body=None, headers=None):
    req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path), data=body,
                                 method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=3) as resp:
            return resp.status, dict(resp.headers), resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, dict(exc.headers), exc.read()


def main():
    if shutil.which("nginx") is None:
        print("NOT RUN: nginx binary unavailable")
        return 2
    original = subprocess.run(["git", "-C", str(ROOT), "show", "HEAD:nginx.conf"],
                              capture_output=True, check=True).stdout.decode()
    with tempfile.TemporaryDirectory(prefix="fg-nginx-contract-") as tmp:
        base = Path(tmp)
        capture = ThreadingHTTPServer(("127.0.0.1", 0), Capture)
        capture.seen = []
        thread = threading.Thread(target=capture.serve_forever, daemon=True)
        thread.start()
        cport = capture.server_address[1]
        supplied = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "nginx.conf"
        current = make_config(supplied, base / "current", 18090, cport, "cur")
        (base / "original.conf").write_text(original)
        prior = make_config(base / "original.conf", base / "original", 18091, cport, "orig")
        wrappers = []
        for wrapper in (current, prior):
            test = subprocess.run(["nginx", "-t", "-c", str(wrapper), "-p", str(wrapper.parent)],
                                  capture_output=True)
            check("nginx -t %s" % wrapper.parent.name, test.returncode == 0,
                  test.stderr.decode().strip())
            if test.returncode:
                print(test.stderr.decode())
                return 1
        procs = [subprocess.Popen(["nginx", "-c", str(w), "-p", str(w.parent)])
                 for w in (current, prior)]
        time.sleep(0.6)
        for proc, prefix in zip(procs, ("cur", "orig")):
            if proc.poll() is not None:
                log = (base / prefix / (prefix + "-error.log"))
                raise RuntimeError("nginx %s exited: %s" % (
                    prefix, log.read_text() if log.exists() else proc.returncode))
        try:
            # Legitimate event first, while the bucket is empty.
            status, _, _ = request(18090, "/api/events", "POST",
                                   b'{"schema":1,"event":"cli.completed"}',
                                   {"Content-Type": "application/json"})
            check("legitimate event accepted", status == 204, status)

            big = b'{"schema":1,"event":"cli.completed","pad":"' + b"x" * 9000 + b'"}'
            status, _, _ = request(18090, "/api/events", "POST", big,
                                   {"Content-Type": "application/json"})
            check("9 KiB body capped by nginx (413)", status == 413, status)
            check("oversized body never proxied",
                  not any(len(r["body"]) > 8192 for r in capture.seen))

            codes = [request(18090, "/api/events", "POST",
                             b'{"schema":1,"event":"cli.completed"}',
                             {"Content-Type": "application/json"})[0] for _ in range(12)]
            check("ingest burst returns 429", 429 in codes and 204 in codes,
                  {code: codes.count(code) for code in set(codes)})

            capture.seen.clear()
            sentinels = {
                "Authorization": "Basic c2VudGluZWw=",
                "Cookie": "session=secret",
                "Referer": "https://evil.example/path?x=1",
                "User-Agent": "sentinel-agent",
                "Origin": "https://evil.example",
                "X-Forwarded-For": "203.0.113.9",
                "X-FG-Route": "/evil",
            }
            status, _, _ = request(18090, "/flutter-security/?secret=query",
                                   headers={"Accept-Encoding": "identity", **sentinels})
            check("public page still served", status == 200, status)
            mirror = [r for r in capture.seen if r["path"].startswith("/_collect")]
            check("mirror subrequest reaches collector", len(mirror) == 1,
                  repr([(r["method"], r["path"], sorted(r["headers"])) for r in capture.seen]))
            if mirror:
                seen = mirror[0]
                check("mirror path only, no query", seen["path"] == "/_collect", seen["path"])
                forwarded = sorted(seen["headers"])
                check("only fixed mirror headers forwarded",
                      forwarded == ["host", "x-fg-route"], forwarded)
                check("mirror route is allowlisted path",
                      seen["headers"].get("x-fg-route") == "/flutter-security/",
                      seen["headers"].get("x-fg-route"))
                check("no sentinel header or body forwarded",
                      not any(v in repr(seen) for v in sentinels.values())
                      and seen["body"] == b"", repr(seen))
            status, _, _ = request(18090, "/_collect", "POST", b"",
                                   {"X-FG-Route": "/evil"})
            check("collector not publicly routable", status == 404, status)

            class NoRedirect(urllib.request.HTTPRedirectHandler):
                def redirect_request(self, req, fp, code, msg, headers, newurl):
                    return None

            opener = urllib.request.build_opener(NoRedirect)

            def location(port, path):
                req = urllib.request.Request("http://127.0.0.1:%d%s" % (port, path))
                try:
                    with opener.open(req, timeout=3) as r:
                        return r.status, r.headers.get("Location", "")
                except urllib.error.HTTPError as exc:
                    return exc.code, exc.headers.get("Location", "")

            for path in ("/privacy", "/about", "/cli", "/flutter-security"):
                old_status, old_loc = location(18091, path)
                new_status, new_loc = location(18090, path)
                old_loc = re.sub(r"127\.0\.0\.1:18091", "HOST", old_loc)
                new_loc = re.sub(r"127\.0\.0\.1:18090", "HOST", new_loc)
                check("no-slash redirect parity %s" % path,
                      (old_status, old_loc) == (new_status, new_loc)
                      and new_status == 301,
                      ((old_status, old_loc), (new_status, new_loc)))
        finally:
            for wrapper in (current, prior):
                subprocess.run(["nginx", "-s", "quit", "-c", str(wrapper),
                                "-p", str(wrapper.parent)], capture_output=True)
            for proc in procs:
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.terminate()
            capture.shutdown()
            capture.server_close()
            thread.join(timeout=3)
    print("\nfailures: %d" % len(FAILS))
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
