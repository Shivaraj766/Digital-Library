# Verification ledger

[Portfolio](../README.md) · [Architecture](ARCHITECTURE.md) · [Showcase](SHOWCASE.md)

This page records exact checks run across the workspace, preserving clear boundaries between **checks re-run on 9 December 2026**, **historical live / build checks from 8 December 2026**, and **unverified areas**. No coverage percentages, synthetic throughput benchmarks, or uptime claims are fabricated here.

## Verification matrix

| Component & scope | Command | Latest verified result | Execution date |
|---|---|---|---|
| **Next.js auth & cloud gateway tests** (39 assertions: SSR cookie vs bearer auth, malformed credentials fail closed, HMAC binding, stream delta adaptation, quota errors, cancel cleanup) | `cd Digital-Library && node --experimental-vm-modules --test tests/chitti-auth.test.mjs tests/chitti-cloud.test.mjs` | **39 passed, 0 failed** | 9 December 2026 |
| **Next.js lint & production build** (ESLint Core Web Vitals + 23 App Router routes) | `cd Digital-Library && npm run lint && npm run build` | **Passed (0 lint errors; build succeeded)** | 9 December 2026 |
| **Chitti-AI deterministic suite** (config, dataset extraction, RAG chunking/citation rules, SQLite store, API contracts & cancellation) | `cd Chitti-AI && uv run --offline pytest` | **159 passed, 3 live tests deselected** | 9 December 2026 |
| **Chitti-AI lint & formatting** | `cd Chitti-AI && uv run --offline ruff check . && uv run --offline ruff format --check .` | **Passed** | 9 December 2026 |
| **Flutter static analysis & offline test suite** (config validation, startup diagnostics, single-retry 401 refresh, SSE fragmentation, chat controller state resets, widget flows, 360/390/430 px licensed-font goldens) | `cd Digital-Library-Mobile && flutter analyze --no-pub && flutter test --concurrency=1 test/unit test/widget test/golden` | **0 analyzer issues; 40 passed, 0 failed** | 9 December 2026 |
| **Signed release APK certificate** | `JAVA_HOME='/Applications/Android Studio.app/Contents/jbr/Contents/Home' .../apksigner verify --verbose Digital-Library-Mobile/build/app/outputs/flutter-apk/app-release.apk` | **Verified (v2 APK Signature Scheme; CN=Digital Library)** | 9 December 2026 |
| **Release APK build & manifest inspection** (`app-release.apk`, 79.7 MB, `com.digitallibrary.digital_library`, `INTERNET` permission) | `./tool/build_android_release.sh` & `aapt2 dump badging` | **Built & verified** | 8 December 2026 (recorded) |
| **Production endpoint checks** (`/api/health` 200, `/api/chitti/health` 200 `Qwen/Qwen3-1.7B`, `/api/subjects?university=JNTUGV` 200 with 77 entries, `/api/syllabus` 200, unauthenticated `/api/chitti/documents` 401) | HTTP probes & `test/live/live_chitti_test.dart` (`RUN_LIVE=true`) | **Endpoints passed; live Chitti ran General, Library & CancelToken before hitting free ZeroGPU `429` quota on request #4** | 8 December 2026 (recorded); `/api/chitti/health` rechecked 9 December 2026 (`200`) |
| **Local live Ollama + RAG suite** (PDF/DOCX/PPTX/TXT indexing, citations, abstention, prompt-injection defense, two-user local token isolation) | `cd Chitti-AI && uv run pytest -m live tests/integration/test_live.py tests/integration/test_live_auth.py -v -s` | **3 passed** | 7 December 2026 (recorded) |
| **Cloud Space signed inference & admission tests** (`shivaraj07/chitti-ai` policy + live inference/HMAC/nonce/cancel checks) | Direct Gradio client & HF `policy.py` test checks | **Verified against `209c1b5`** | 8 December 2026 (recorded) |

---

## Public links

Status of URLs published in [README.md](../README.md), checked on **9 December 2026**:

| Resource | URL | Check result on 9 December 2026 |
|---|---|---|
| Production website | `https://digital-library-x8wa.vercel.app` | **Reachable (`200`), live UI captured** |
| Production AI health | `https://digital-library-x8wa.vercel.app/api/chitti/health` | **Reachable (`200`, `backendReady: true`, `Qwen/Qwen3-1.7B`)** |
| Hugging Face Space | `https://huggingface.co/spaces/shivaraj07/chitti-ai` | **Reachable (`200`)** |
| GitHub profile | `https://github.com/Shivaraj766` | **Reachable via GitHub API (`Shivaraj766`)** |
| GitHub releases check | `https://api.github.com/repos/Shivaraj766/Digital-Library/releases` | **No published release / repo assets checked (no APK download badge added)** |
| LinkedIn profile | `https://www.linkedin.com/in/shivaraj-singh` | **Blocked automated HTTP inspection; included as author-supplied link** |

---

## Honest gaps pending hardware or hosted setup

- **No attached Android device (`adb devices -l` empty):** On-device APK install verification, cellular-network runtime validation, and Flutter `integration_test/catalog_journey_test.dart` profiling have not been executed on physical hardware.
- **No iOS App Store / TestFlight distribution:** Unsigned debug compilation (`Runner.app`) succeeded previously; Apple developer team provisioning and release builds are unconfigured.
- **Live two-user Supabase & RLS tests in production:** The migration `Chitti-AI/supabase/migrations/20261206_document_rag.sql` defines RLS and vector functions, and local mocked/SQLite isolation tests pass, but live two-user tests against production Supabase Storage/`pgvector` and native `digitallibrary://auth/callback` email links remain pending dedicated test accounts and dashboard allowlisting.
- **Shared ZeroGPU free quota:** Live production AI streaming and cancellation were interrupted by shared `429` free-tier GPU exhaustion during consecutive live runs on 8 December 2026.
