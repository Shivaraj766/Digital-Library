# Deployment and production availability

[Portfolio](../README.md) · [Architecture](ARCHITECTURE.md) · [Security](SECURITY.md) · [Verification](VERIFICATION.md)

## Production topology

| Surface | Host / target | Status | Source root |
|---|---|---|---|
| Website & shared API gateway | `https://digital-library-x8wa.vercel.app` (Vercel) | **Live** | `Digital-Library/` |
| Cloud LLM inference | `https://huggingface.co/spaces/shivaraj07/chitti-ai` (HF ZeroGPU `zero-a10g`) | **Live (quota-limited)** | Independent `Chitti-AI-Cloud` repo |
| Identity provider | Shared Supabase Auth (`rqxfrsshrastphhffszr.supabase.co`) | **Live** | Shared config across Vercel & mobile |
| Android native client | Signed release APK (`app-release.apk`, `com.digitallibrary.digital_library`) | **Built locally; not published on GitHub Releases** | `Digital-Library-Mobile/` |
| Private document RAG | FastAPI + Ollama (`all-minilm:22m`, `chitti:v0.1`) | **Local / separate host required** | `Chitti-AI/` |

![Production deployment architecture](assets/architecture/production-deployment.svg)

*Editable Mermaid source: [`production-deployment.mmd`](assets/architecture/production-deployment.mmd).*

---

## What works without the development laptop running

1. **Web browsing & academic discovery:** Home, university/regulation selection, branches, years, semesters, subjects, unit navigation, and subject-folder search work from Vercel and static JSON sources (`public/syllabus_final.json`, `public/syllabus.json`, `all_subjects_data.json`).
2. **External academic links:** Real HTTPS Google Drive links open directly via external browser / Drive apps. Relative `/semester-syllabus/...pdf` placeholder paths do not have deployed PDF binaries in `Digital-Library/public` and return `404` on Vercel.
3. **Authentication:** Supabase email/password signup, login, session persistence, and token refresh communicate directly with the existing Supabase project. (Native deep-link callback `digitallibrary://auth/callback` still requires matching Supabase dashboard Redirect URL allowlist configuration.)
4. **Chitti AI (General & Digital Library modes):** Mobile and web clients call `GET /api/chitti/health`, `POST /api/chitti/chat`, and `POST /api/chitti/chat/stream` on Vercel, which signs and relays requests to Hugging Face ZeroGPU (`Qwen/Qwen3-1.7B`).

---

## Vercel configuration

Vercel builds from root directory `Digital-Library` under Node.js `26.x`.

Server environment variables:

- **Public Supabase:** `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`
- **Cloud Chitti routing:** `CHITTI_PROVIDER=huggingface`, `CHITTI_HF_SPACE=shivaraj07/chitti-ai`, `CHITTI_CLOUD_SECRET` (sensitive, server-only)
- **Optional document backend:** `CHITTI_BACKEND_URL`, `CHITTI_BACKEND_SHARED_SECRET` (kept distinct from the Space URL because `/api/chitti/documents/*` speaks the FastAPI contract)

When deploying from a monorepo checkout via CLI, upload a clean copy excluding `.env*`, `node_modules/`, `.next/`, tests, and sibling `Chitti-AI*` / `Digital-Library-Mobile` folders.

---

## Hugging Face Space (`Chitti-AI-Cloud`)

`https://huggingface.co/spaces/shivaraj07/chitti-ai` runs on free `zero-a10g` ZeroGPU hardware (`Gradio 6.33.0`, `Transformers`, `PyTorch`, `Qwen/Qwen3-1.7B`):

- **`/health`:** Zero-GPU readiness check reporting model ID and limits.
- **`/demo_chat`:** Interactive Gradio UI gated by Hugging Face OAuth sign-in.
- **`/generate`:** Authenticated API endpoint reserved for signed Next.js gateway envelopes (`CHITTI_CLOUD_SECRET`).

### Free-tier trade-offs

- **Shared anonymous quota & HF GPU quota:** Space policy caps each hashed identity at `4/minute` and `20/day`, with an `80/day` global cap, `1` active inference slot, and queue size `4`. Unauthenticated website/mobile users share a single `anonymous` identity bucket. Hugging Face enforces a separate daily ZeroGPU allocation limit.
- **Cold starts & latency:** ZeroGPU allocates GPUs per request (`40s` reservation in `app.py`) when waking from idle. Vercel chat routes configure `maxDuration = 180` and Flutter sets `receiveTimeout = 180s`.
- **Ephemeral ledger:** The Space tracks nonces and quota counts in local SQLite that resets on Space restart.
- **No document uploads on Space:** Private uploads, `all-minilm` embeddings, pgvector storage, and chunk citations are hosted only by `Chitti-AI`, so `/api/chitti/documents/*` returns `503 backend_unavailable` on Vercel unless `CHITTI_BACKEND_URL` points to an online FastAPI host.

---

## Android release build & verification

Release builds must inject production compile-time variables explicitly (`APP_ENV=production` rejects missing Supabase settings, cleartext HTTP, loopback, emulator `10.0.2.2`, `.local`, and private LAN hosts at startup).

```sh
cd Digital-Library-Mobile
./tool/build_android_release.sh
```

Output: `Digital-Library-Mobile/build/app/outputs/flutter-apk/app-release.apk` (`79.7 MB` locally built on 8 December 2026).

Verify manifest and v2 release certificate before distributing any APK:

```sh
SDK="$HOME/Library/Android/sdk/build-tools/36.1.0"
"$SDK/aapt2" dump badging build/app/outputs/flutter-apk/app-release.apk | head -n 15
JAVA_HOME="/Applications/Android Studio.app/Contents/jbr/Contents/Home" \
  "$SDK/apksigner" verify --verbose --print-certs build/app/outputs/flutter-apk/app-release.apk
```

### Physical phone installation (manual)

```sh
adb install -r Digital-Library-Mobile/build/app/outputs/flutter-apk/app-release.apk
```

Because `android/key.properties` and `android/upload-keystore.jks` are kept gitignored, always inspect the certificate DN via `apksigner` to confirm a build did not fall back to Android debug signing.
