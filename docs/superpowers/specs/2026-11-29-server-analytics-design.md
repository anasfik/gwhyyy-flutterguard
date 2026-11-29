# FlutterGuard private operations and consent analytics

Approved scope: keep the public landing page at `/` and all existing guides;
add `/api` and a private `/dashboard` for usage, health, collection controls and
aggregate export. No content editor, release publishing, Android analytics, or
scan upload.

## Privacy contract

CLI payload is exactly `{"schema":1,"event":"cli.completed"}`. Send at most once
after a successful command execution (exit 0 or gate exit 1), only with persisted,
current-policy, affirmative consent. No scan outcomes, timings, counts, file or
package names, findings, reports, paths, IDs, OS, or other properties. No retry,
queue or identifier. The endpoint/network edge necessarily sees a source IP;
the application does not store it. Do not claim anonymity from network operators.
CLI transport cannot change command output, publication guarantees or exit status.
Unknown, declined, noninteractive and CI invocations send nothing. Consent may be
revoked using a local CLI command; opt-in is versioned and defaults to no.

Website measurement counts allowlisted public route requests, not users,
installations or verified scans. Do not store query strings, headers, IPs,
referrers, raw user agents or raw events. Keep daily SQLite counters for 90 days;
public metrics are untrusted/bot-influenced and described as such.
Keep the existing Cloudflare beacon disclosure, separate from own counters.

## Server

Preserve nginx public responses, HTML/Markdown negotiation, security/cache headers
and 404s. Proxy `/api`, `/api/…`, `/dashboard` and `/dashboard/…` to a small
Python WSGI service served by Gunicorn, backed by persistent SQLite.
Gunicorn is justified as the production HTTP runner; do not expose stdlib demo
HTTP servers to the internet. Bind the published nginx port to loopback for the
existing TLS reverse proxy. Do not mutate host nginx or deploy without approval.
Website measurement uses nginx subrequests, no browser identifiers or new beacon.

Public API: GET `/api` documents contract, GET `/api/health` is minimal readiness,
POST `/api/events` accepts the one exact CLI event (strict types/no extra keys,
JSON only, bounded size). Nginx limits ingestion requests and request bodies.
Do not log bodies, authorization headers, source IPs or query strings for backend
routes. Kill switch disables both collection sources without removing counters.

Owner: Basic auth over HTTPS, password verified against a deployment-supplied
scrypt hash, constant-time comparison, no defaults. Missing configuration fails
closed. Protect all dashboard assets and `/api/admin/…` responses with no-store,
noindex headers. Reject cross-origin writes and require custom admin request
header; no CORS. Same-origin JS controls collection and exports aggregate JSON.
No reset/delete control in this version. No new public account system.

## Dashboard

Quiet technical ledger using local Manrope, neutral site palette, teal accent,
one radius and a spacing/type token scale. Native semantic controls and tables.
Show request/CLI event totals, UTC daily trend, public route breakdown, collection
state, backend readiness, retention and exact collection limitations.
Empty: explain counts start when collection starts. Loading: retain layout.
Errors: persistent explanation and retry; never pretend failures are zero.
Controls: explicit enabled/paused text, busy/disabled feedback, visible focus,
44px targets. Auth failure must expose no private data. Mobile layout must fit
390px with readable tables and no page overflow.

## Verification and non-goals

Run backend regression tests, real HTTP ingestion/query/control/export checks,
existing public-site contract suite, desktop/mobile screenshots and keyboard/
console checks. CLI tests cover consent/CI/EOF/revocation/exact payload/timeouts,
plus loopback HTTP transport proof. Run existing CLI tests unchanged.
Data/config failures fail closed for collection; they must not affect scanning.
No deployment, remote credentials, commits, pushes or release actions in this wave.
