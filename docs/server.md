# Private operations server

The public nginx site is unchanged for visitors. `compose.yaml` adds a small
Python WSGI backend for a private dashboard and bounded aggregate counters.
There is no CMS, release publishing, account system, session or external
tracking tool.

## Run

Public site alone (no backend; pages and guides serve normally, proxied API
routes return nginx 502):

```sh
docker build -t fg-site .
docker run --rm -p 127.0.0.1:8080:80 fg-site
```

Full stack (backend shares the site container's network namespace, so nginx's
`127.0.0.1:8000` reaches the Gunicorn bind inside the backend container; nginx
is published on loopback for the existing TLS reverse proxy):

```sh
export FG_ADMIN_USER='owner'
export FG_ADMIN_HASH="$(python3 -c 'import os,hashlib;s=os.urandom(16);print("scrypt$"+s.hex()+"$"+hashlib.scrypt(b"YOUR_PASSWORD",salt=s,n=16384,r=8,p=1,dklen=32).hex())')"
export FG_PUBLIC_ORIGIN='https://flutterguard.dev'   # exact browser origin, no path
docker compose up --build -d
```

`FG_ADMIN_USER` and `FG_ADMIN_HASH` are required. Missing, empty or malformed
values make every owner route fail closed with `503` and no data. There is no
default password and no way to recover one from the app. Store the hash in the
deployment secret store, never in the repository. Reset requires generating a
new hash and redeploying.

`FG_DB_PATH` defaults to `/data/analytics.sqlite3` in the backend image and is
persisted in the `fg-analytics` volume. `FG_PUBLIC_ORIGIN` is the only accepted
browser `Origin` for writes; requests with no `Origin` (CLI/curl) are allowed,
and `Sec-Fetch-Site: cross-site` is always rejected. There is no CORS. If
`FG_PUBLIC_ORIGIN` is unset or empty, writes carrying an `Origin` are rejected;
the compose default keeps the dashboard usable. The loopback publish and host
TLS proxy are the only TLS guarantees: do not expose that port directly, or
Basic credentials would cross the network in cleartext.

## HTTP contract

Backend routes (reached through nginx; the backend itself binds `127.0.0.1`):

| Route | Access | Result |
| --- | --- | --- |
| `GET /api` | public | JSON contract and privacy summary |
| `GET /api/health` | public | `{"status":"ok"}` when the database is reachable, else `503` |
| `POST /api/events` | public | Exact body `{"schema":1,"event":"cli.completed"}` → `204`; `400` on any extra key, wrong type (boolean `schema`, list/dict/null `event`), duplicate key or other event; `413` over 4096 bytes (nginx caps bodies at 8 KiB); `415` non-JSON; `403` cross-origin; `429` above 12 requests/minute with a 4-request burst; `503` when collection is paused |
| `POST /_collect` | nginx-internal only | Counts one allowlisted route when enabled, always `204`; not proxied publicly |
| `GET /api/admin/stats` | owner | Daily UTC totals for 90 days, totals and collection state |
| `GET /api/admin/export` | owner | Same aggregate as a JSON download, `Cache-Control: no-store` |
| `POST /api/admin/settings` | owner | Body `{"enabled":true\|false}` plus `X-FG-Admin: 1` → `200 {"enabled":…}`; `400`/`403` otherwise |
| `GET /dashboard`, `/dashboard/dashboard.css`, `/dashboard/dashboard.js` | owner | Private dashboard and assets |

Owner routes use HTTPS Basic auth (verified with scrypt, constant-time
comparison). Admin responses carry `Cache-Control: no-store`,
`X-Robots-Tag: noindex` and `Referrer-Policy: no-referrer`; auth failure returns
only `{"error":"authentication required"}` and no private data. All writes
require a same-origin request; admin writes additionally require the custom
header. No route accepts a reset or delete.

## What is stored

SQLite keeps `counts(day, kind, key, n)` and one `settings` row. `kind` is
`event` (only `cli.completed`) or `route` (only the allowlisted public paths).
Daily rows older than 90 days are removed on writes and stats reads. No
identifiers, IP addresses, query strings, headers, referrers, raw user agents,
scan outcomes or timings are stored. The endpoint sees a source IP at the
network edge; the application does not keep it, and this is not anonymity from
network operators.

Site measurement uses an nginx `mirror` subrequest. The mirror location is
`internal`, the collector path is not publicly proxied and the backend binds
loopback. The subrequest forwards only `Host` and `X-FG-Route` (the fixed,
query-free allowlisted path): original headers, query strings and bodies are
not forwarded. nginx backend access logs record method, URI and status only,
and Gunicorn's access log is disabled. Both the collection check+increment and
the kill-switch update use one `BEGIN IMMEDIATE` transaction, so a pause that
commits cannot be overtaken by an in-flight count. No-slash directory requests
keep the pre-existing canonical `301` to the trailing-slash form. Public
counters are untrusted and bot-influenced: they count route requests, not
users, installations or verified scans.

The Cloudflare Web Analytics beacon disclosure on `/privacy/` is retained. Its
aggregate figures are separate from these counters.

## Tests

```sh
python3 -m unittest discover -s server -p 'test_*.py' -v
```

The suite covers exact/strict ingestion, limits, auth and fail-closed config,
CSRF/origin, pause and resume, allowlisted collection without query or
identifier storage, 90-day retention, concurrent increments, export and real
loopback HTTP, malformed private writes and pause/in-flight-increment
serialisation. Run these against a local stack:

```sh
python3 tests/check_site.py LOCAL_URL SCREENSHOT_DIR
python3 tests/check_nginx_contract.py
python3 tests/check_dashboard_browser.py LOCAL_URL SCREENSHOT_DIR
```

The nginx script uses throwaway loopback ports, compares no-slash redirects
with `HEAD:nginx.conf`, and checks the body cap, 429 burst, query/header/body
stripping and collector routing. The browser script checks 1440px/390px table
readability, bounded scroll, keyboard access, busy/export state and failure/
stale states.
