# Digital Library Mobile — Handoff

Date: 2026-12-08

## Current implementation state
Native Flutter Android/iOS client (`Digital-Library-Mobile`) is configured for production against `https://digital-library-x8wa.vercel.app` (backed by Vercel Next.js, shared Supabase `rqxfrsshrastphhffszr.supabase.co`, and Hugging Face ZeroGPU Space `shivaraj07/chitti-ai` serving `Qwen/Qwen3-1.7B`). Signed release APK `build/app/outputs/flutter-apk/app-release.apk` (79.7 MB) is built and verified via `aapt2` and `apksigner verify`.

## Completed tasks
1. **Live Chitti AI integration & stream resilience:**
   - Verified `Ollama` (`chitti:v0.1`, `all-minilm:22m`), `Chitti-AI` (`/health`, `/ready`), and `Digital-Library` (`/api/chitti/health`).
   - Fixed non-2xx JSON error extraction in `ChittiRepository.chat()` when `ResponseType.stream` receives a JSON `ResponseBody` error payload (e.g., 429/503/422), and added `userProvider` listener in `ChittiScreen` so document lists refresh immediately on login/account switch.
   - Fixed `curly_braces_in_flow_control_structures` lint in `chitti_screen.dart`.
   - Added `test/live/live_chitti_test.dart` verifying real Flutter `ApiClient` → `ChittiRepository` → `ChatController` → Next.js → Chitti FastAPI → Ollama for health, `general` mode, `library` mode, `CancelToken` stream cancellation, slot release, and follow-up generation.
2. **Document intelligence & isolation tests:**
   - Expanded `Chitti-AI/tests/integration/test_live_auth.py` with `test_live_multiformat_rag_summarization_abstention_and_limits` testing real `all-minilm:22m` + `chitti:v0.1` across PDF, DOCX, PPTX, TXT, multi-document QA with citations, hierarchical long-document summarization, missing-information abstention, prompt-injection neutralization, size/type/corrupted upload rejections (`413`/`415`/`422`), deletion, and two-user isolation (`test-alice` vs `test-bob` via `mint_local_token`).
   - Added unit tests for logout state reset (`chat_controller_test.dart`), stream error decoding & untrusted origin rejection (`repository_test.dart`), and `library` mode + `retry` (`chat_controller_test.dart`).
3. **Visual & feature parity refinements:**
   - Updated `library_scaffold.dart` (cyan-bordered back button and framed BookOpen home button on subpages matching website `LibraryPageHeader`).
   - Updated `home_screen.dart` (3-stop gradient title, glowing circular bullets, underlined section headings, `Chitti AI` hero pill badge, university top-right warning pills, unavailable dimming, gradient Chitti FAB; responsive `Wrap` header preventing 360px overflow).
   - Updated `catalog_screen.dart` (centered branch cards, `1st Year`–`4th Year` labels, semester syllabus cards with download icon + inline `View Syllabus` buttons, subject cards with index + cyan subject pill, unit overview/all-subjects gradient buttons + unit cards).
   - Updated `auth_screen.dart` (glass card container, radial backdrop, mode descriptions, labeled fields, underlined auth links).
   - Updated `subject_search_sheet.dart` (dark slate gradient sheet, folder icon + `Click Here` + arrow rows).
   - Updated `chitti_screen.dart` (robot avatar header + status dot + bordered actions, 3-tab underline bar, bot avatar message rows, pill input container with circular attach & gradient send/stop button) and added `nowProvider` in `chat_controller.dart` for deterministic timestamps.
   - Expanded `test/widget/navigation_test.dart` and `test/golden/screens_golden_test.dart`, and regenerated licensed-font goldens (`Roboto-Regular.ttf`, `MaterialIcons-Regular.otf`) after visual comparison against `docs/references/production/`.
4. **Android & iOS builds:**
   - Built `build/app/outputs/flutter-apk/app-debug.apk` (192 MB) using cached Gradle 9.3.1 (`GRADLE_OPTS="-Dorg.gradle.daemon=false"`).
   - Resolved `pdfium_flutter-0.4.3` (`PDFium.xcframework` SHA-256 `4e83df9e096b98963070a91e1c8fe7252d5c3a80d505e8acfda3f18ac904230d`) in SwiftPM cache after `xcodebuild` stalled on GitHub CDN, and built `build/ios/iphoneos/Runner.app` (`flutter build ios --debug --no-codesign`).

## Remaining tasks
- Live verification with two real Supabase test accounts (signup/login/recovery deep link `digitallibrary://auth/callback`, live authenticated browser/Flutter document upload & cross-user isolation against production/staging Supabase).
- Physical Android device install & runtime profiling (`adb install`, `flutter test integration_test/catalog_journey_test.dart`, memory/frame profiling).
- Production release configuration (HTTPS `API_BASE_URL`, app ID, Android release keystore, Apple signing team/provisioning, asset license confirmation for `universityIcon.svg`).

## Modified files
- `Chitti-AI/tests/integration/test_live_auth.py`
- `Digital-Library-Mobile/integration_test/catalog_journey_test.dart`
- `Digital-Library-Mobile/lib/src/features/auth/presentation/auth_screen.dart`
- `Digital-Library-Mobile/lib/src/features/chitti/application/chat_controller.dart`
- `Digital-Library-Mobile/lib/src/features/chitti/data/chitti_repository.dart`
- `Digital-Library-Mobile/lib/src/features/chitti/presentation/chitti_screen.dart`
- `Digital-Library-Mobile/lib/src/features/home/presentation/home_screen.dart`
- `Digital-Library-Mobile/lib/src/features/search/presentation/subject_search_sheet.dart`
- `Digital-Library-Mobile/lib/src/features/subjects/presentation/catalog_screen.dart`
- `Digital-Library-Mobile/lib/src/shared/widgets/library_scaffold.dart`
- `Digital-Library-Mobile/test/golden/baselines/home-360.png`, `home-390.png`, `home-430.png`, `branches-390.png`, `login-390.png`, `chitti-390.png`
- `Digital-Library-Mobile/test/golden/screens_golden_test.dart`
- `Digital-Library-Mobile/test/live/live_chitti_test.dart`
- `Digital-Library-Mobile/test/unit/chat_controller_test.dart`
- `Digital-Library-Mobile/test/unit/repository_test.dart`
- `Digital-Library-Mobile/test/widget/navigation_test.dart`
- `Digital-Library-Mobile/docs/PARITY_TRACKER.md`
- `Digital-Library-Mobile/docs/HANDOFF.md`

## Production release integration (2026-12-08)
- Configured `config/production.example.json`, `config/config.example.json`, and gitignored `config/production.local.json` (`APP_ENV=production`, `API_BASE_URL=https://digital-library-x8wa.vercel.app`, shared public Supabase URL and `sb_publishable_` key).
- Updated `AppConfig.validate` (`lib/src/core/config/app_config.dart`) to reject loopback, emulator (`10.0.2.2`), `.local`, and private IP hosts in production/release builds, require both Supabase public settings when `APP_ENV=production`, accept modern `sb_publishable_` keys, and expose non-secret diagnostics (`safeApiOrigin`, `safeSupabaseHost`).
- Replaced the generic startup failure text in `lib/src/app/bootstrap.dart` with `StartupErrorScreen` and `safeStartupReason` displaying non-secret diagnostics (`APP_ENV`, `API_BASE_URL`, `SUPABASE_URL`, `SUPABASE_KEY` status) without exposing keys.
- Updated `ApiClient` (`lib/src/core/network/api_client.dart`) with `180s` receive timeout, proactive 30s expiry refresh, single-flight `401` refresh + 1 retry guard (no infinite loop), and clearer `429`/`503`/`504`/timeout error mapping.
- Updated `ChatController` & `ChittiScreen` so `refresh()` stays quiet when `503 backend_unavailable` occurs on private `/api/chitti/documents` while General & Digital Library modes stay online, surfacing truthful cloud document-RAG unavailability when opened or explicitly refreshed.
- Updated `android/app/src/main/AndroidManifest.xml` (`<queries>` `ACTION_VIEW` for `https`/`http`), configured release keystore loading in `android/app/build.gradle.kts` (`android/key.properties` + `upload-keystore.jks`, gitignored), and added reproducible `tool/build_android_release.sh`.

## Actual test & build results (latest run)
- **Digital-Library:**
  - `node --experimental-vm-modules --test tests/chitti-auth.test.mjs tests/chitti-cloud.test.mjs`: **39 passed, 0 failed**
- **Digital-Library-Mobile (offline):**
  - `flutter analyze --no-pub`: **No issues found**
  - `flutter test --concurrency=1 test/unit test/widget test/golden`: **40 passed, 0 failed** (including production config validation, `StartupErrorScreen` non-secret diagnostics, `ApiClient` single-retry 401 refresh, and `503` documents unavailability)
- **Live production (`https://digital-library-x8wa.vercel.app`):**
  - `/api/health` (`200`, `healthy`), `/api/chitti/health` (`200`, `backendReady: true`, `model: "Qwen/Qwen3-1.7B"`), `/api/subjects?university=JNTUGV` (`200`, 77 entries), `/api/syllabus?regulation=R23&university=JNTUGV&branch=CSE&year=1` (`200`), and unauthenticated `/api/chitti/documents` (`401`) verified.
  - `live_chitti_test.dart` executed `General` mode streaming, `Digital Library` mode streaming, and `CancelToken` stream cancellation against Vercel/ZeroGPU before the 4th follow-up inference hit the shared free anonymous ZeroGPU quota (`429: Free Chitti GPU quota is busy or exhausted. Please try later.`); a subsequent live re-run hit the same `429` cooldown on request #1.
- **Release APK:**
  - `./tool/build_android_release.sh` built `build/app/outputs/flutter-apk/app-release.apk` (`79,703,669` bytes / `79.7 MB`).
  - `aapt2 dump badging`: `package='com.digitallibrary.digital_library'`, `versionCode='1'`, `versionName='1.0.0'`, `compileSdkVersion='36'`, `android.permission.INTERNET`, label `'Digital Library'`.
  - `apksigner verify --verbose --print-certs`: Verified v2 APK Signature Scheme with release keystore (`CN=Digital Library, OU=Mobile, O=Digital Library, L=Visakhapatnam, ST=AP, C=IN`).

## Remaining blockers / honest limitations
1. **No physical Android device attached (`adb devices -l` is empty):** Physical phone APK installation over mobile data and on-device `integration_test/catalog_journey_test.dart` must be run manually by installing `build/app/outputs/flutter-apk/app-release.apk`.
2. **Supabase dashboard redirect allowlist & live test accounts:** `digitallibrary://auth/callback` email confirmation and password recovery deep links require configuring the redirect URL in the Supabase Auth dashboard and verifying with live test accounts.
3. **Cloud Chitti document RAG & free ZeroGPU limits:** Private document uploads/chat (`/api/chitti/documents*`) return `503 backend_unavailable` on the cloud deployment unless `CHITTI_BACKEND_URL` points to a reachable `Chitti-AI` server, and anonymous General/Library AI requests share free ZeroGPU quotas (`429` cooldown when exhausted). Relative syllabus paths (`/semester-syllabus/...pdf`) in `syllabus_final.json` do not have static PDF files deployed in `Digital-Library/public` (1,255 Google Drive links are external HTTPS URLs).

## Android install instructions (manual physical device)
- Copy `Digital-Library-Mobile/build/app/outputs/flutter-apk/app-release.apk` to the Android phone, or once plugged in over USB run `adb install -r build/app/outputs/flutter-apk/app-release.apk`.
- Re-run live tests when ZeroGPU free quota resets: `flutter test --dart-define=RUN_LIVE=true --dart-define-from-file=config/production.local.json test/live/live_chitti_test.dart`.
