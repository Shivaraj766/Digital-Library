# Digital Library Mobile

Native Android/iOS Flutter client for the existing sibling Next.js and Chitti services. No WebView, duplicated academic dataset, or mobile AI server. **In progress: not release-ready or parity-certified.** See [parity tracker](docs/PARITY_TRACKER.md) for actual checks and unresolved work.

## Local development

The installed SDK used here reports Flutter 3.47.2 / Dart 3.13.2 on an unknown channel. Resolve that environment discrepancy before claiming stable-SDK release validation; this project does not switch your global SDK.

1. Start the existing website from `../Digital-Library` with `npm run dev`. Use its existing Supabase configuration and Chitti gateway.
2. Copy `config/development.example.json` to ignored `config/development.local.json`, then set the existing project's public URL and publishable key. A local config may already have been generated from the website's public settings. Never add service-role keys, JWT signing secrets, or Chitti internal credentials.
3. Connect an Android phone with USB debugging. Run `adb reverse tcp:3000 tcp:3000` so the default loopback URL reaches the Mac's website. No emulator is needed. For iOS devices, use a reachable HTTPS development endpoint; the app does not disable iOS transport security globally.
4. Run:

```sh
flutter pub get
flutter run --dart-define-from-file=config/development.local.json
```

The existing Next.js server needs this workspace's bearer-auth changes and `/api/subjects` route. Chitti stays behind Next.js. It must have the existing configured model, embedding model, storage and Supabase settings; this project installs no AI models.

## Authentication links

Local Android/iOS handlers accept `digitallibrary://auth/callback`. Supabase SDK handles PKCE callbacks; password recovery opens the reset form only on a recovery event. Configure that exact redirect in the existing project's allowlist and verify its existing email template produces the appropriate native callback. The existing website token-hash email template may continue to target the website; **native email confirmation/recovery is not live-verified**. No dashboard changes were made. Ordinary login does not unlock the native recovery form.

Sessions use platform secure storage. Private Chitti state resets when the authenticated user changes. Test two dedicated users before release. No persistent conversation browsing exists in the website backend.

## Production builds

Production builds target the deployed Next.js backend at `https://digital-library-x8wa.vercel.app` and the shared Supabase project (`SUPABASE_URL` + public `SUPABASE_PUBLISHABLE_KEY`). No server secrets (`CHITTI_CLOUD_SECRET`, `CHITTI_BACKEND_SHARED_SECRET`, `service_role`, or Hugging Face tokens) belong in Flutter or any mobile artifact.

1. Populate ignored `config/production.local.json` from `config/production.example.json` (or `config/config.example.json`):
   - `APP_ENV`: `"production"`
   - `API_BASE_URL`: `"https://digital-library-x8wa.vercel.app"`
   - `SUPABASE_URL`: existing HTTPS Supabase project URL
   - `SUPABASE_PUBLISHABLE_KEY`: existing public `sb_publishable_...` (or legacy `anon`) key
2. Optionally create gitignored `android/key.properties` and a release keystore (`*.jks`) for release signing.
3. Build and validate:

```sh
./tool/build_android_release.sh
# Optional split APKs by ABI:
BUILD_MODE=split-apk ./tool/build_android_release.sh
# Optional Play Store App Bundle:
BUILD_MODE=aab ./tool/build_android_release.sh
```

Direct Flutter commands:

```sh
flutter build apk --release --dart-define-from-file=config/production.local.json
flutter build apk --release --split-per-abi --dart-define-from-file=config/production.local.json
flutter build appbundle --release --dart-define-from-file=config/production.local.json
```

If an APK is accidentally built without production `--dart-define-from-file` settings (leaving `API_BASE_URL` on loopback/HTTP, pointing to localhost/private hosts, or omitting Supabase keys when `APP_ENV=production`), `AppConfig.validate` rejects startup cleanly and displays non-secret diagnostics (`APP_ENV`, API origin, Supabase host, key presence).

## Quality checks

```sh
flutter analyze --no-pub
flutter test --concurrency=1 test/unit test/widget test/golden
flutter test --dart-define=RUN_LIVE=true --dart-define-from-file=config/production.local.json test/live/live_chitti_test.dart
cd ../Digital-Library
node --experimental-vm-modules --test tests/chitti-auth.test.mjs tests/chitti-cloud.test.mjs
npm run lint
```

Golden PNGs are native regression baselines, not proof of website parity. Regenerate deliberately with `flutter test --update-goldens --concurrency=1`; review their appearance. Test fixture responses are confined to tests. Physical-device install/profiling and native email confirmation/recovery against dedicated Supabase test accounts remain device-level acceptance checks.

## Builds

Debug validation outputs:

```sh
flutter build apk --debug --dart-define-from-file=config/development.local.json
flutter build appbundle --debug --dart-define-from-file=config/development.local.json
flutter build ios --debug --no-codesign --dart-define-from-file=config/development.local.json
```

Release APK output (`app-release.apk`) uses `config/production.local.json` and `android/key.properties` when present. Keep `upload-keystore.jks` and `android/key.properties` backed up securely outside Git. Gradle is configured for 1 worker (`org.gradle.workers.max=1`, `GRADLE_OPTS="-Dorg.gradle.daemon=false"`) for the 8 GB Mac.

## Architecture and source parity

- `lib/src/app`: bootstrap, app and GoRouter guards.
- `core`: configuration, secure persistence, authenticated Dio client, SSE and validation.
- `design_system`: cyan/navy theme and reusable cards.
- `features`: native auth, home, scoped academic catalog, subject search, materials, PDF viewing and Chitti.
- `shared`: providers and page shell.

Branches/years/semesters/subjects/units currently share a `CatalogScreen`; the mapping documents identify this consolidation. Academic content is requested on demand from `/api/syllabus`. Subject-folder search reads the original website catalog through `/api/subjects`. Only actual `.pdf` byte URLs open in the native viewer; Drive folders/view pages open externally. No fake five-unit material list is carried over from the website.

Reference capture: `tool/capture_website.cjs` uses an installed Playwright module, `WEBSITE_REFERENCE_URL`, and optionally `PLAYWRIGHT_MODULE`. Output stays in ignored `docs/references`; do not capture private account data. Manifest entries distinguish rendered captures from verified interactions. Read all seven audit/mapping documents before expanding scope.
