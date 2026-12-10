# Distribution channels, ranked (research 2026-12-10)

Evidence checked 2026-12-10 via web fetch and gh api. No invented metrics.
Already-live surfaces are listed at the end so they are not re-submitted.

## Executable now (agent can prep; owner clears the account gate)

### 1. F-Droid main repo, IzzyOnDroid first
- Listing claim verified absent: f-droid.org search and search.f-droid.org
  return no FlutterGuard app.
- Policy/procedure:
  https://f-droid.org/en/docs/Inclusion_Policy/ ,
  https://f-droid.org/en/docs/Submitting_to_F-Droid_Quick_Start_Guide/
- Why it fits: MIT, pure AndroidX/Compose deps, no Firebase/ads/analytics,
  no INTERNET permission. Public dev > 3 months.
- Prep needed in app repo: Fastlane metadata
  (`fastlane/metadata/android/en-US/short_description.txt`,
  `full_description.txt`, `images/…`, `changelogs/<versionCode>.txt`),
  every release commit tagged.
- Likely reviewer question: `QUERY_ALL_PACKAGES` — resolve with a flavor
  before submitting (manifest already supports a share/import path).
- Gate: needs a GitLab account (owner). Fast lane: IzzyOnDroid
  (https://izzyondroid.org/contributing/NewAppInclusions/) reuses the same
  metadata.
- Measure: listing live on f-droid.org; first update pulled automatically.

### 2. GitHub Marketplace Action
- Docs: https://docs.github.com/en/actions/how-tos/create-and-publish-actions/publish-in-github-marketplace
  Public repo + root `action.yml` + Marketplace Developer Agreement;
  published immediately, no GitHub review.
- Current state: no root `action.yml` (404); `.github/workflows/apk-scan.yml`
  is repo-internal CI only.
- Next: composite action — install JDK, run `:cli:installDist`, scan a path,
  upload `--sarif` via `github/codeql-action/upload-sarif`; tag `v1`.
- Gate: building the action is code work; publishing needs the owner's
  Marketplace agreement acceptance.
- Measure: listing live; external workflows referencing `anasfik/FlutterGuard`
  in GitHub code search.

## Owner-gated (maintainer/editor review)

### 3. OWASP MASTG tool page + Flutter issue
- Tool entries: https://mas.owasp.org/MASTG/tools/ ; contribution path:
  https://mas.owasp.org/contributing/writing-content/mastg-tools.instructions/
- Active: last commit 2026-12-06, 260 open issues.
- Direct hook: "Add DVFA (Damn Vulnerable Flutter App) as a reference app"
  https://github.com/OWASP/mastg/issues/4053 — offer FlutterGuard as the
  inspection step for that corpus.
- Next: PR adding a `MASTG-TOOL-XXXX` page for the CLI, mapped only to the
  MASWE checks it actually covers.
- Measure: tool page merged and linked from a MASTG test.

### 4. Android Weekly
- https://androidweekly.net/ — issue 756 dated 2026-12-06; homepage Submit
  form (`#submit-stuff`); publishes a "featured" badge for covered projects.
- Submit one item: CLI + Android app, angle = no INTERNET, runs on-device,
  SARIF for CI.
- Measure: appearance in an issue number.

### 5. Flutter Discord
- Invite https://discord.com/invite/N7Yshp4 → guild "Flutter Dev",
  72,214 members / 5,145 online (Discord invite API, 2026-12-10).
  Linked from https://flutter.dev/community .
- One screenshots + CLI-command post in the showcase channel, after reading
  server rules. Gate: self-promo rules; downside is delete/ban.
- Measure: replies on the post; `discord.com` referrers within 7 days.

## Longer pipeline / build decisions

### 6. Flutter events (2027 pipeline, honest note)
- https://flutter.dev/events — every 2026 Flutter conference is already
  past; only "Google for Developers events (DevFest and Build with AI)"
  remains for Fall–Winter 2026.
- Play: 20-min "what actually ships inside a Flutter APK" talk at a DevFest
  with the CLI as demo. Gate: CFP + travel (owner).

### 7. Official MCP registry
- Registry search for flutterguard returns 0 servers
  (https://registry.modelcontextprotocol.io/v0/servers?search=flutterguard);
  publish flow: https://github.com/modelcontextprotocol/registry (quickstart).
- Needs an actual MCP server (local stdio spawning the CLI keeps the
  no-upload story; a remote-scan variant breaks it). Build decision = owner.

## Decisions still open (previously skipped by owner)
Reddit, Hacker News, LinkedIn, Bing Webmaster: no new evidence gathered;
they remain explicit owner decisions, not defaults.

## Already live — do not resubmit
- skills.sh: https://skills.sh/anasfik/flutterguard exists
  (skill `flutter-apk-security`, 5 total installs at check time).
- dev.to articles 3136000 and 5089969.
- Awesome lists: 5 merged, 8 open (see `directory-pack.md`).
- Site machine surfaces: llms.txt, llms-full.txt, ai-catalog.json, sitemap,
  feed (see site audit).

## Unverified / unknown
- Bluesky hashtag volume: official flutter.dev account exists; post search
  API returned 403 — volume unverifiable, treat as unknown.
- ClawHub skill page returns 200 but body/search unextractable — verify in
  a browser before acting.
- F-Droid RFP issue location: old gitlab.com/fdroid/rfp 404s; quick-start
  MR route used instead.
