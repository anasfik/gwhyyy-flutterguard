# F-Droid submission draft

Status: prepared 2026-12-10, **not submitted**. The account `anasfik` on
gitlab.com is verified active. Submission needs the owner logged in at
gitlab.com/fdroid/fdroiddata in a browser; no token is held on the VM, by design.

Verified app facts used here (read from `anasfik/FlutterGuard`):

- Package: `com.flutterguard.app` (release flavor; the `.dev` suffix flavor is not for stores)
- License: MIT (Copyright Anas Fikhi)
- Source: https://github.com/anasfik/FlutterGuard
- compileSdk 36, minSdk 26
- Permissions: `QUERY_ALL_PACKAGES`, `FOREGROUND_SERVICE`,
  `FOREGROUND_SERVICE_DATA_SYNC`, `POST_NOTIFICATIONS`
- No `INTERNET` permission: scans run on-device, nothing leaves the device
- No `fastlane/` directory in the app repo yet; fastlane metadata below is to be created
- Store assets sourced from the public Play listing (listing updated 27 November 2026):
  feature graphic, five screenshots, and the app icon; URLs in the Play assets section below.
  The screenshots show an older build UI in places; refreshing them is preferred but not blocking.

## Merge request comment (paste into the fdroiddata MR)

```text
FlutterGuard inspects a released Flutter APK on the device itself: package
manifest and policy, compiled Dart strings and symbols, bundled assets,
dependency evidence, and signing certificate. The Android app and the
source-built CLI share one inspection engine. It is offline by design.

Permission notes for reviewers:

- QUERY_ALL_PACKAGES: listing installed apps is a core feature. The user picks
  an installed Flutter app or opens one APK file; the app never uploads data.
- FOREGROUND_SERVICE / FOREGROUND_SERVICE_DATA_SYNC: long scans run as a
  foreground service so the user can see progress and cancel.
- POST_NOTIFICATIONS: progress/completion notices for those scans only.

There is no INTERNET permission, no account, no analytics, and no telemetry.
Reports stay in the app's private storage unless the user exports them.

Source is MIT-licensed. The F-Droid build rebuilds from the tagged release;
the only placeholder below is the exact tag/versionCode pair for the release
chosen at submission time.
```

## metadata/com.flutterguard.app.yml (draft for fdroiddata)

```yaml
Categories:
  - Security
License: MIT
AuthorName: Anas Fikhi
WebSite: https://flutterguard.dev
SourceCode: https://github.com/anasfik/FlutterGuard
IssueTracker: https://github.com/anasfik/FlutterGuard/issues
Changelog: https://flutterguard.dev/changelog/

Name: FlutterGuard
Summary: Inspect a Flutter APK on your phone, fully offline
Description: |-
  FlutterGuard reads a released Flutter APK on the device itself — manifest
  and policy, compiled Dart strings and symbols, bundled assets, dependency
  evidence, and the signing certificate — and separates confirmed artifact
  facts from leads worth investigating.

  Scans run locally. The app has no INTERNET permission, no account, and no
  telemetry; reports stay in private storage unless you export them.

  A source-built CLI runs the same engine in a terminal with JSON and SARIF
  output for build pipelines.

RepoType: git
Repo: https://github.com/anasfik/FlutterGuard

Builds:
  - versionName: <RELEASE_TAG>
    versionCode: <VERSION_CODE_FOR_TAG>
    commit: <RELEASE_TAG>
    subdir: app
    gradle:
      - assembleRelease
    sudo: []
    prebuild: echo "sdk.dir=$ANDROID_HOME" > ../local.properties

AutoUpdateMode: Version %v
UpdateCheckMode: Tags
CurrentVersion: <RELEASE_TAG_WITHOUT_V>
CurrentVersionCode: <VERSION_CODE_FOR_TAG>
```

Placeholder notes:

- `prebuild: echo "sdk.dir=$ANDROID_HOME" > ../local.properties` mirrors the
  documented local build (`./gradlew :app:assembleRelease`); drop or adjust it
  if the F-Droid build server already provides `local.properties` — confirm
  against the F-Droid build recipe rules at submission time.
- `CurrentVersion`/`versionName` take the plain version string without the
  `v` prefix, matching the tag convention used in the app repo.

## fastlane metadata (create in app repo at submission)

Path: `fastlane/metadata/android/en-US/`

`title.txt`

```text
FlutterGuard
```

`short_description.txt`

```text
A static security audit for the Flutter apps on your phone.
```

`full_description.txt`

```text
FlutterGuard is a static security audit for the Flutter apps already on your phone. It reads the APK the system already exposes, parses the formats that matter, and hands you a report with evidence — entirely on the device, with no network permission at all.

WHY
Flutter apps hide their logic in libapp.so and bury API keys in assets, resources.arsc and native libraries. The usual advice — "decompile it on your desktop" — can require specialist tooling and a matching Dart SDK. FlutterGuard performs static inspection on your phone without root or intercepting traffic. Scan time depends on the APK and device; large apps can take several minutes.

WHAT A REPORT CONTAINS
• Artifact: package, version, SDK range, ABIs, size, splits, base APK hash, every native library with its size and SHA-256 prefix, installer, signing schemes, signer certificate and fingerprints, debug-certificate detection.
• Flutter specifics: whether it is really Flutter, AOT or debug (JIT kernel), kernel_blob.bin size, engine version, obfuscation state, the Dart package inventory recovered from NOTICES.Z and package: URIs, and a fingerprint you can hand to a desktop follow-up.
• Manifest risk: permissions, exported components, debuggable, backup, cleartext policy, network security config, deep links per scheme.
• Secrets and endpoints: API keys for the usual providers, OAuth client IDs, JWT-like tokens, database and broker URIs with inline credentials, private key blocks, embedded certificates, .env files, plus every host with its classification and the API routes recovered from the Dart snapshot.
• SDKs and services: the third-party SDKs and AI providers shipped inside, matched from files, DEX prefixes, package names and embedded hostnames — each listed with the evidence that fired.
• A grade from A to F, with the severity breakdown that produced it.

RUN IT REPEATEDLY
Every scan is stamped and kept, so a second scan tells you what changed between two versions of the same app — new hosts, new routes, new dependencies, new findings. That diff is where the real signal is.

WHAT IT IS NOT
The grade is a triage label, not a verdict. Static matches are evidence, not proof: a key-shaped string may be a placeholder, and an SDK name may be a coincidence. Nothing is claimed about runtime behaviour, and the app never pretends to detect malware.

PRIVACY
No INTERNET permission, automatic uploads, telemetry or crash reporting. No account, ads or analytics. Scanning stays on your device. Reports live in FlutterGuard's private storage; exporting or sharing them requires your explicit action. External documentation opens in another app only when you choose. Secrets found in an APK are masked by default; revealing one is a deliberate per-item action that also blocks screenshots.

ALSO USEFUL FOR
Auditing an APK you downloaded before installing it: use the file picker or the share sheet, and the report is kept separately from any installed app of the same name.

Open source: https://github.com/anasfik/FlutterGuard
Privacy: https://gwhyyy.com/privacy/flutterguard</div><div class="za5NB">Offline static security audit for the Flutter apps on your phone.</div><div class="TKjAsc"><div><div class="lXlx5">Updated on</div><div class="xg1aie">Nov 27, 2026</div></div></div><div class="Uc6QCc"><div class="VfPpkd-dgl2Hf-ppHlrf-sM5MNb" data-is-touch-wrapper='true'><div class="VfPpkd-LgbsSe VfPpkd-LgbsSe-OWXEXe-INsAgc VfPpkd-LgbsSe-OWXEXe-dgl2Hf Rj2Mlf OLiIxf PDpWxe P62QJc LQeN7 LMoCf" jscontroller="nKuFpb" jsaction="click:cOuCgd; mousedown:UX7yZ; mouseup:lbsD7e; mouseenter:tfO1Yc; mouseleave:JywGue; touchstart:p6p2H; touchmove:FwuNnf; touchend:yfqBxc; touchcancel:JMtRjd; focus:AHmuwe; blur:O22p3e; contextmenu:mg9Pef;mlnRJb:fLiPzd;" data-idom-class="Rj2Mlf OLiIxf PDpWxe P62QJc LQeN7 LMoCf" itemprop="genre"><div class="VfPpkd-Jh9lGc"></div><span jsname="V67aGc" class="VfPpkd-vQzf8d" aria-hidden="true">Tools</span><a class="WpHeLc VfPpkd-mR
```

`changelogs/<versionCode>.txt` — one file per release at submission time,
copied from the changelog page; do not invent entries.

## Play Store assets (source for the fastlane images)

Extracted from the public Play listing on 2026-12-10. At submission time,
download the files below into `fastlane/metadata/android/en-US/images/`
in the app repo (icon as `icon.png`, screenshots under
`phoneScreenshots/`). Local working copies from this extraction are in
`/tmp/opencode/play-imgs/` on the VM (`land0.png` feature graphic,
`land1.png`..`land5.png` screenshots at `=w526-h296-rw`, `cand1.png`
icon at `=s512-rw`); the URLs below are the durable source.

- Icon (verified identical to `assets/app/icon-512.png` in this repo): https://play-lh.googleusercontent.com/gslQo2UogZ-1zSupxsDySPibKc1_oXgvbUw4v_a-plZSV02NQld8VZ9ATo_qOEaeUh_g9ehpQEeuCjjLBfzd=s512-rw
- Feature graphic: https://play-lh.googleusercontent.com/Ay47tABw9MMZTiN9FU7WmX25sGAam1EQaZhKN4V9GEeM54eXk-MK-IXOyZ7V0BRuhZWePtRn42cfgZwUvVzZVvQ=w1052-h592-rw
- Screenshot (Packages): https://play-lh.googleusercontent.com/E20aPZsH-m_OSskDyazAX_yb_i_sfIu-zmbR43AkIyYlirA9Rp0GxeNoBZ1EEPyuMjbI-ayvKGwqqPSb2DsX3lk=w1052-h592-rw
- Screenshot (Scan report): https://play-lh.googleusercontent.com/NhRWAllRzlNiNzzlX26033EoWdmu6AxGvZY00ubyG4Fa4dH5evdVZJpJZYqeKBHNHowTplvcU6f0mN4rYyQAXg=w1052-h592-rw
- Screenshot (Package detail): https://play-lh.googleusercontent.com/PnLX-Ok_7C2y6Es8wEYrW8ppLDmSRyZ1p9p7fFwffQ3kE96iFfoBBEnmVAVIZadopvQraHliinNqDvGFWeGkyA=w1052-h592-rw
- Screenshot (Export report): https://play-lh.googleusercontent.com/TD7VQNVw629RE7rmL0gK7-kLap3cHIs-uljha9mJ0m-PYHvyEaZW9ZHTD9KyBkD5hvGLCNheaolzzZCaLlQi=w1052-h592-rw
- Screenshot (Settings): https://play-lh.googleusercontent.com/VfcQ_mwX755ZRrcGQgeSpJfXeVrMJeRTN9Z7gfCSEaD6euUbtIZm0qJ4Tejg0uytlw3yphY283d5qDKmy6TZxA=w1052-h592-rw

Note: the screenshots show an older build UI in places. Reusing them is
acceptable for submission; refreshing from the current build is preferred
when the owner has a device handy. Do not copy any version string visible
in a screenshot into listing text.

## Owner pre-submit checklist

1. Download the Play assets listed above into
   `fastlane/metadata/android/en-US/images/` (icon plus screenshots).
   If a device is handy, prefer fresh screenshots from the current
   build (scan running, report sections, an export).
2. Create the four fastlane text files above in the app repo.
3. Choose the release tag to submit; fill every `<...>` placeholder in the
   metadata draft (tag, versionCode, CurrentVersion, CurrentVersionCode).
4. Confirm the F-Droid build command works locally from a clean checkout:
   `./gradlew :app:assembleRelease`.
5. Open the MR at gitlab.com/fdroid/fdroiddata while logged in as `anasfik`,
   add `metadata/com.flutterguard.app.yml`, paste the MR comment above with
   placeholders filled.

## Notes for reviewers (keep in sync)

- No version pinning in listing copy: app updates ship silently, and the
  changelog page owns version history.
- F-Droid rebuilds from source. Before submitting, verify the release build
  does not depend on network-fetched tooling beyond the normal Gradle
  dependency resolution the F-Droid build server permits.
- The `.dev` application-id flavor is a development build and must never be
  the submitted artifact.
