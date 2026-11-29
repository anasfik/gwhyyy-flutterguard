# Privacy and data handling

Canonical: https://flutterguard.dev/privacy/

The Android app cannot send what it can read, and the CLI writes only where you point it. The site collects no accounts and no cookies.

## The Android app

FlutterGuard declares no INTERNET permission. It cannot upload a report, contact a server or fetch a lookup. Everything it reads stays on the device, and saved reports live in the app's private storage, removed when the app is uninstalled. There is no account, no sign-in, no advertising SDK and no crash reporter.

The app reads an APK you choose or an installed app you select. It does not run the app, record the screen or collect device identifiers. Values that look like credentials are masked in the interface by default and only revealed on request.

## The CLI

The CLI runs locally and reads the APK you pass to it. It writes reports to the paths you choose and makes no network request during a scan. Building the project may download Gradle dependencies, and a CI workflow that runs the CLI may upload the JSON or SARIF artifacts it produces; that upload is the workflow's decision and is visible in its configuration. Detected secret values stay masked in the JSON report the CLI writes.

## This website

The public site sets no cookies, has no login and no contact form. Our own server keeps only daily aggregate counters: one count for an explicitly consented CLI completion event, and counts for a fixed allowlist of public page routes. It stores no query strings, headers, IP addresses, referrers, raw events, user or installation identifiers. Public route counts are untrusted and bot-influenced and cannot identify visitors or verified scans. Counters are kept for 90 days in UTC; pausing collection stops both sources without deleting stored counts.

Analytics are also provided by Cloudflare Web Analytics, which reports aggregate page views and performance without cookies, without fingerprinting and without cross-site tracking. The beacon records the page path, referrer, country and basic device class in aggregate. That service is separate from our own counters, and no other third-party tracking tool is embedded by this project.

Server logs at the host and at Cloudflare necessarily process IP addresses to deliver the page and defend against abuse. They are retained under those providers' policies, not copied into a separate analytics store by this project.

## Email and GitHub

If you write to work@gwhyyy.com or security@gwhyyy.com, the message is handled by the mail provider and read by the maintainer. GitHub issues, pull requests and stars are handled by GitHub under its own privacy policy. Do not include live secrets, third-party personal data or an APK you are not allowed to share.

## External links

Pages link to GitHub and to gwhyyy.com. Following a link leaves this site and the destination's policy applies. The full legal privacy notice is published at https://gwhyyy.com/privacy/flutterguard

## Changes

If data handling changes, this page is updated with the site. The app's permission list is visible in its manifest and on the GitHub release page, so the claims above can be checked against the artifact.
