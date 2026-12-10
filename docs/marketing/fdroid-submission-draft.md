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
- No current store screenshots in the repos checked; existing screenshots predate the current story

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
Inspect a Flutter APK on your phone — manifest, strings, assets, signing. Fully offline.
```

`full_description.txt`

```text
FlutterGuard reads a released Flutter APK on the device itself.

It reports, in one pass:
- package identity, permissions, exported components, backup and cleartext policy
- strings, hostnames, and package references compiled into lib/<abi>/libapp.so
- bundled flutter_assets, including configuration that ships to every user
- dependency evidence from package references and license notices
- the signing certificate and signature schemes

Findings are separated into confirmed artifact facts, leads worth
investigating, and inventory. A static match is a lead, not proof of a
vulnerability.

Everything runs on-device. FlutterGuard has no INTERNET permission, no
account, and no telemetry. Reports stay in private storage unless you export
them as JSON or Markdown.

A source-built CLI runs the same engine from a terminal, with JSON and
optional SARIF output. See https://flutterguard.dev/cli/

Inspect only apps you own or have written permission to test.
```

`changelogs/<versionCode>.txt` — one file per release at submission time,
copied from the changelog page; do not invent entries.

## Owner pre-submit checklist

1. Capture 3–5 fresh screenshots from the current build on a device
   (scan running, report sections, an export) and add them under
   `fastlane/metadata/android/en-US/images/phoneScreenshots/`.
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
