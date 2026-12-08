# Chitti ZeroGPU deployment handoff

Updated: 2026-12-08. Cloud inference, Vercel production configuration, deployment, and production verification completed.

## Completed

- Verified Hugging Face Space `shivaraj07/chitti-ai` (`Chitti-AI-Cloud`, `zero-a10g`, sha `209c1b5`) is `RUNNING` with clean startup logs (`Qwen/Qwen3-1.7B; bf16; SDPA; thinking disabled`, ZeroGPU packing 3.44G, MCP server active).
- Verified signed live inference from `Digital-Library/src/lib/chitti/huggingface.js` (`cloudEvents` with `(...args) => Client.connect(...args)`):
  - Returned `"4"` (`eventTypes: ["token", "done"]`, `model: "Qwen/Qwen3-1.7B"`, `duration_ms: 722.749`, `prompt_tokens: 120`, `completion_tokens: 2`, `total_tokens: 122`, `done_reason: "stop"`).
- Verified Space admission & cancellation controls against `shivaraj07/chitti-ai`:
  - Invalid HMAC signature rejected before GPU allocation (`unauthRejected: true`).
  - Expired timestamp rejected (`expiredRejected: true`).
  - Replayed nonce rejected after an interrupted generation (`replayRejected: true`).
  - `AbortController` cancellation on `cloudEvents` cleanly aborts mid-stream (`abortSawToken: true`, `aborted: true`).
- Ran full website checks in `Digital-Library`:
  - `npm run lint`: passed (0 errors).
  - `node --experimental-vm-modules --test tests/chitti-auth.test.mjs tests/chitti-cloud.test.mjs`: 39 passed, 0 failed (33 auth + 6 cloud transport).
  - `npm run build`: passed (Next.js 16.4.6, 23 routes).
- Configured Vercel project `digital-library-x8wa` (`prj_fAlxIFSrXhtmZeBdQcSDyjhcPuBj`, team `team_eCL45qv4JTrmh1QZZiVT969X`, `rootDirectory: Digital-Library`, `nodeVersion: 26.x`):
  - Added `CHITTI_PROVIDER=huggingface`, `CHITTI_HF_SPACE=shivaraj07/chitti-ai`, and `CHITTI_CLOUD_SECRET` (`sensitive`, `production` + `preview`) while preserving existing `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, `CHITTI_BACKEND_SHARED_SECRET`, and `CHITTI_BACKEND_URL`. `CHITTI_HF_TOKEN` intentionally not set.
- Deployed a sanitized copy of `Digital-Library` (source, `public/` assets, `package.json`, `package-lock.json`, `eslint.config.js`, `jsconfig.json`, `.nvmrc`; excluding `.env*`, `node_modules`, `.next`, `tests/`, sibling directories) to Vercel production:
  - Production URL: `https://digital-library-x8wa.vercel.app` (deployment `https://digital-library-x8wa-247ptqj9s-shivaraj766s-projects.vercel.app`).
- Verified live production endpoints on `https://digital-library-x8wa.vercel.app`:
  - `GET /api/chitti/health`: HTTP 200 `{"authenticated":false,"authConfigured":true,"user":null,"backendHealthy":true,"backendReady":true,"model":"Qwen/Qwen3-1.7B"}`.
  - `POST /api/chitti/chat` (`mode: "general"`): HTTP 200 JSON `"3 + 5 = 8"`, `model: "Qwen/Qwen3-1.7B"`, `citations: []`, `duration_ms: 812.213`.
  - `POST /api/chitti/chat/stream` (`mode: "library"` with JNTUGV R23 CSE context): HTTP 200 SSE (`29` `token` events + `done`, grounded syllabus answer).
  - `POST /api/chitti/chat/stream` cancellation: HTTP 200, client aborted cleanly after first chunk.
  - Safe failure checks: `POST /api/chitti/chat` (`mode: "documents"`, unauthenticated) → `401`; `GET /api/chitti/documents` (unauthenticated) → `401`; `POST /api/chitti/chat` (blank message) → `422`.

## Remaining limitations / honest notes

- Cloud policy counters (`4/minute`, `20/day` per identity, `80/day` global, queue `4`, concurrency `1`) use ephemeral SQLite on the HF Space (reset on Space restart), alongside HF's durable free ZeroGPU quota. Anonymous website requests share one `anonymous` bucket. Not an unlimited production service.
- Uploaded documents, embeddings, indexing, Supabase Storage/pgvector, and per-user document RAG remain served by `Chitti-AI` (`CHITTI_BACKEND_URL`) and are **not** hosted on the Hugging Face Space; `My Documents` endpoints require a separately reachable authenticated FastAPI/Ollama service (`CHITTI_BACKEND_URL`).
- `library` mode uses bounded keyword selection over `Digital-Library/public/syllabus_final.json` (plus `syllabus.json`), returning `citations: []` rather than fabricated document citations.
- Local `Chitti-AI` source tree was left untouched by this cloud deployment work.
- `Digital-Library-Mobile` was subsequently connected to `https://digital-library-x8wa.vercel.app` via gitignored `config/production.local.json`, hardened for production config/startup diagnostics, single-retry 401 refresh, Android `<queries>` HTTPS intent handling, release keystore signing (`android/key.properties` + `upload-keystore.jks`, gitignored), and built into `Digital-Library-Mobile/build/app/outputs/flutter-apk/app-release.apk` (`79.7 MB`, verified via `apksigner verify` and `aapt2`).
- Retained `Chitti-AI-Cloud/` as an independent HF clone ignored by the root `.gitignore`.
