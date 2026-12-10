# F-Droid MR — ready to paste

Snapshot prepared 2026-12-10 after PR anasfik/FlutterGuard#5 was merged
(fastlane metadata now on the app repo `main`). Values below are filled from
the current app-repo release; this file is submission material, not public
copy, so exact tag/version values belong here.

## Owner steps (browser only, no VM)

1. Open https://gitlab.com/fdroid/fdroiddata while logged in as `anasfik`.
2. Fork the repo if GitLab prompts you.
3. Create the file `metadata/com.flutterguard.app.yml` with the YAML below.
4. Open a merge request with the description text below.

## File: metadata/com.flutterguard.app.yml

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
  - versionName: 0.4.1
    versionCode: 11
    commit: v0.4.1
    subdir: app
    gradle:
      - assembleRelease
    sudo: []
    prebuild: echo "sdk.dir=$ANDROID_HOME" > ../local.properties

AutoUpdateMode: Version %v
UpdateCheckMode: Tags
CurrentVersion: 0.4.1
CurrentVersionCode: 11
```

## Merge request description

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

Source is MIT-licensed. The F-Droid build rebuilds from the tagged release.
Fastlane metadata (descriptions, icon, screenshots) is in the app repo under
fastlane/metadata/android/en-US/.
```

## Open item to confirm at submission

- `prebuild: echo "sdk.dir=$ANDROID_HOME" > ../local.properties` mirrors the
  documented local build (`./gradlew :app:assembleRelease`). If the F-Droid
  build server already provides `local.properties`, drop that line before
  opening the MR. See `docs/marketing/fdroid-submission-draft.md` in the site
  repo for the full draft and checklist.
