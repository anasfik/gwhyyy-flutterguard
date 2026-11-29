# FlutterGuard Server and Analytics Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development.

**Goal:** Preserve the website and add private operational metrics with explicit
CLI-only consent, without transmitting scan data.

**Architecture:** Existing nginx serves public static content; one Python WSGI
backend owns bounded ingestion, SQLite counters and owner dashboard. CLI wraps
its existing entry point; the offline engine and `runCli` output contract stay
unchanged.

**Tech Stack:** nginx, Python stdlib SQLite/security, Gunicorn, native HTML/CSS/JS,
Kotlin/JVM17 native HTTP client.

**Spec:** `docs/superpowers/specs/2026-11-29-server-analytics-design.md`

## Global Constraints

- No scan-derived telemetry or identifiers; exact CLI event body only.
- No retries/queues; unknown/declined/CI sends nothing; failures never alter scans.
- Keep public HTML/MD routes and headers; keep Android offline and unchanged.
- Owner auth fails closed; no-store/noindex private responses; no CORS.
- No remote actions, commits or deployment; use `opencode-go/hy4-flash-free`.

## Review Focus

- Bad JSON, duplicate/extra keys, wrong schema type and oversized bodies rejected.
- Auth/CSRF/cache bypass cannot expose statistics or change collection controls.
- Concurrent updates and stale daily rows preserve bounded, correct counters.
- Noninteractive/CI/corrupt consent and unavailable config always send nothing.
- Backend/transport timeout must not affect outputs or leave a retry queue.

### Task 1: Server, private dashboard and preserved public site

**Files:** create `server/app.py`, `server/test_app.py`, `server/Dockerfile`,
`server/requirements.txt`, `server/dashboard.*`, `compose.yaml`,
`docs/server.md`; modify `nginx.conf`, `Dockerfile`, privacy HTML/Markdown.

**Interfaces:** POST `/api/events` exact schema above returns 204 accepted;
GET `/api/health` readiness JSON; owner GET `/api/admin/stats`,
GET `/api/admin/export`, POST `/api/admin/settings` body
`{"enabled":true|false}` and `X-FG-Admin: 1`. Owner settings controls both sources.
Internal nginx site-request collection is unreachable through public proxy.
Stats report only daily totals by event and allowlisted route, UTC, 90 days.

- [ ] Write failing stdlib unittest coverage for ingestion, auth, extra fields,
  limits, disabled state, retention, concurrent increments, export and CSRF.
- [ ] Observe RED, implement minimal WSGI backend and test real loopback HTTP.
- [ ] Build dashboard using locked CSS tokens and spec states; preserve static
  nginx behavior, add compose persistent storage and secret-config documentation.
- [ ] Run `python3 -m unittest discover -s server -p 'test_*.py' -v`; all PASS.
- [ ] Run nginx/container configuration check and existing
  `python3 tests/check_site.py LOCAL_URL SCREENSHOT_DIR` against local stack.
- [ ] Write report in `/tmp/opencode/fg-server-task1-report.md`, no commit.

### Task 2: Consent-gated CLI usage event

**Repo:** `/home/gwhyyy/.local/share/opencode/worktree/c21566/detection-roadmap`.
**Files:** entry `cli/src/main/java/com/flutterguard/cli/Main.kt`;
create adjacent `Telemetry.kt` and matching CLI `TelemetryTest.kt`; update
`docs/cli.md` and precise product-wide privacy claims only.

**Interfaces:** production URI `https://flutterguard.dev/api/events`;
public CLI command `flutterguard analytics status|enable|disable`.
Interactive explicit acceptance via console, unknown prompt defaults no, no
console/CI no prompt or send. Persist versioned local preference atomically in
XDG_CONFIG_HOME/flutterguard/analytics.json or ~/.config/flutterguard/analytics.json.
Java native HTTP uses <=1s connect and <=2s total request, no redirects/retries,
no disk queue. `runCli` remains unchanged and all its direct callers stay local.

- [ ] Read callers/docs; write failing tests for first prompt/yes/no/EOF/CI,
  existing consent noninteractive off, corrupt preference, revoke, exact body,
  transport failure/timeout and unchanged command results.
- [ ] Observe RED; implement only entry wrapper + native config/HTTP helper.
- [ ] Verify tests with native loopback HTTP capture, not mocked-only transport.
- [ ] Run repo-selected `:cli:test :cli:installDist` offline under
  `/tmp/opencode/flutterguard-build.lock`; preserve all existing tests.
- [ ] Document consent fields, source-IP caveat, disable/status and CI behavior.
- [ ] Report `/tmp/opencode/fg-server-task2-report.md`, no commit.

### Task 3: Integrated proof and review

- [ ] Read complete diff and child reports; run a read-only code-review child for
  each implementation wave. Fix blocking findings with reviewed regression tests.
- [ ] Locally send the CLI exact event, observe aggregate increase, pause and
  verify no increase; test unauthorized access and injected extra scan fields.
- [ ] Capture dashboard 1440px/390px; verify keyboard, errors, console, overflow.
- [ ] Check public homepage/guide contract and offline CLI output behavior.
- [ ] Record PASS/FAIL/NOT RUN, auth deployment prerequisites and residual limits.
