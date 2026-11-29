FROM nginx:stable-alpine@sha256:0985e772fb9f729e6fa0980da05fca5d9c468e870eed43071545afa9d2e27d94

COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY index.html 404.html styles.css site.js site.webmanifest og-image.png og-flutter-security.png og-flutter-apk-inspection.png og-proguard-flutter.png og-mobsf-alternative.png icon-192.png icon-512.png apple-touch-icon.png robots.txt sitemap.xml llms.txt llms-full.txt humans.txt security.txt 28d5bd8ab11b364e4a6e8e4ac44d2a11.txt index.md 404.md feed.xml /usr/share/nginx/html/
COPY .well-known/security.txt .well-known/ai-catalog.json /usr/share/nginx/html/.well-known/
COPY flutter-security/ /usr/share/nginx/html/flutter-security/
COPY flutter-apk-inspection/ /usr/share/nginx/html/flutter-apk-inspection/
COPY proguard-flutter/ /usr/share/nginx/html/proguard-flutter/
COPY mobsf-alternative/ /usr/share/nginx/html/mobsf-alternative/
COPY flutter-security-checklist/ /usr/share/nginx/html/flutter-security-checklist/
COPY flutter-release-corpus/ /usr/share/nginx/html/flutter-release-corpus/
COPY changelog/ /usr/share/nginx/html/changelog/
COPY about/ /usr/share/nginx/html/about/
COPY contact/ /usr/share/nginx/html/contact/
COPY privacy/ /usr/share/nginx/html/privacy/
COPY cli/ /usr/share/nginx/html/cli/
COPY assets/app/inventory.webp assets/app/icon-512.png assets/app/demo.mp4 assets/app/demo-poster.webp assets/app/posthog.js assets/app/feature-1024x500.webp /usr/share/nginx/html/assets/app/
COPY assets/brand/ /usr/share/nginx/html/assets/brand/
COPY assets/fonts/manrope-latin.woff2 assets/fonts/OFL.txt /usr/share/nginx/html/assets/fonts/

# Public site stays standalone-capable; compose.yaml adds the private backend.
EXPOSE 80

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
  CMD wget -q -O /dev/null http://127.0.0.1/ || exit 1
