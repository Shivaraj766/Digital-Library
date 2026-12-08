# Parity tracker

2026-12-07. Evidence ledger updated after completing live Chitti/RAG verification, UI parity refinements, deterministic/golden/live test suites, and Android/iOS debug builds.

| Phase / feature | Source / implementation reference | Status | Visual comparison | Tests / blockers |
|---|---|---|---|---|
| 0 source audit | WEBSITE_AUDIT; SOURCE_INVENTORY | Complete | N/A | Cross-checked against Next.js App Router source |
| 1 browser references | docs/references/production (60 captures across 360/390/430) | Complete (unauthenticated + Chitti tabs + subject search) | 60 PNGs + manifest.json | Authenticated browser states require dedicated Supabase test accounts |
| 2 Flutter foundation | lib/src/app, core | Complete | N/A | `flutter analyze --no-pub`: 0 issues; Flutter 3.47.2 unknown channel |
| 3 design system | DESIGN_SYSTEM; library_theme, library_card, library_logo | Complete | Verified at 360/390/430 | Licensed Roboto & MaterialIcons test fixtures loaded in goldens |
| 4 shared backend | src/lib/chitti/server.js; /api/subjects | Complete | N/A | 33/33 `tests/chitti-auth.test.mjs` passed; `npm run lint` & `build` passed |
| 5 auth | PAGE_MAPPING auth rows; auth_screen.dart | Implemented; unit-tested | Login card golden verified at 390 | Live two-user Supabase account sign-in/recovery email link unverified (no test account credentials in env) |
| 6 native pages | home_screen, catalog_screen, materials_screen, 404 | Complete | Home (360/390/430) & Branches (390) goldens verified | 26/26 unit+widget tests passed; no physical device connected for `integration_test/` |
| 7 Chitti | chat_controller, chitti_repository, chitti_screen | Complete | Chitti golden verified at 390 | Live Flutter->Next->Chitti->Ollama stream + cancel test passed; 3/3 Chitti live RAG tests passed |
| 8 documents | document_screen, open_resource, Chitti multi-format RAG | Complete | N/A | Real PDF/DOCX/PPTX/TXT RAG, summarization, abstention, injection, isolation verified via live pytest (`mint_local_token`) |
| 9 performance | physical-device profile | Pending physical device | N/A | `adb devices -l` returned no connected Android device; lifecycle & scroll optimizations implemented |
| 10 parity tests | test/unit, test/widget, test/golden, test/live | Complete | 6 goldens at 360/390/430 | 33/33 unit/widget/golden tests + 1/1 live Flutter test passed |
| 11 builds | android/, ios/ | Complete (debug/unsigned) | N/A | `app-debug.apk` (192 MB) & unsigned `Runner.app` built cleanly |

## Known deviations to track
- Source sample PDF cards (`/subject-pdfs`) and inert navbar `href="#"` anchors are intentionally excluded from production flows; truthful availability and real Google Drive folder actions are preserved.
- Native Markdown/code rendering is implemented in `ChittiScreen` beyond the website's plain-text chat bubbles.
- Home Chitti launcher uses an interactive native badge + glowing circular FAB instead of the website's Three.js `Chitti.glb` 3D canvas to respect 8 GB M1/mobile thermal and raster budgets.
- Native safe-area insets, system/Roboto typography metrics, and native keyboard/sheet ergonomics replace browser viewport scrollboxes.
- Live Supabase two-user account isolation and native PKCE email/recovery deep links remain unverified against production Supabase until dedicated test account credentials and dashboard redirect allowlists are configured.

## Validation log
- `Digital-Library`: 39/39 passed (`node --experimental-vm-modules --test tests/chitti-auth.test.mjs tests/chitti-cloud.test.mjs`), `npm run lint` passed, `npm run build` passed.
- `Chitti-AI`: `uv run ruff check .` passed, `uv run ruff format --check .` passed, 159/159 deterministic `uv run pytest` passed, 3/3 live `uv run pytest -m live tests/integration/test_live.py tests/integration/test_live_auth.py -v -s` passed (from prior Chitti-AI verification).
- `Digital-Library-Mobile`: `flutter analyze --no-pub` reported 0 issues, 40/40 `flutter test --concurrency=1 test/unit test/widget test/golden` passed.
- Production API verification (`https://digital-library-x8wa.vercel.app`): `/api/health` 200, `/api/chitti/health` 200 (`Qwen/Qwen3-1.7B`), `/api/subjects?university=JNTUGV` 200 (77 subjects), `/api/syllabus` 200, unauthenticated `/api/chitti/documents` 401; `live_chitti_test.dart` passed General, Library, and CancelToken cancellation before hitting free ZeroGPU `429` cooldown.
- Release build: `./tool/build_android_release.sh` built `build/app/outputs/flutter-apk/app-release.apk` (79.7 MB), verified via `aapt2` and `apksigner verify` (v2 signature with release `upload` keystore).
