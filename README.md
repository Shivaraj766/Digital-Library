![Digital Library — academic discovery, native mobile and intelligent assistance](docs/assets/banner.svg)

# Digital Library

**An academic resource platform with a native Flutter app and an educational AI assistant—connected through one Next.js backend.**

Browse university curricula from regulation to unit, find study-resource folders, and ask **Chitti AI** for help understanding academic concepts. Browser and mobile clients share Supabase identity and the same API contracts. Cloud chat runs on free Hugging Face ZeroGPU; document intelligence remains a separately hosted service.

[**Explore the website ↗**](https://digital-library-x8wa.vercel.app) · [**Try Chitti AI ↗**](https://huggingface.co/spaces/shivaraj07/chitti-ai) · [Architecture](docs/ARCHITECTURE.md) · [Developer setup](docs/DEVELOPMENT.md)

![Live Digital Library homepage showing regulation and university selection](docs/assets/web-home.jpg)

*Captured from the public website on 9 December 2026. No account data or generated mock interface.*

## Engineering at a glance

| Capability | What the implementation demonstrates |
|---|---|
| **One gateway, two clients** | Next.js Route Handlers accept verified browser cookie sessions and native bearer tokens; clients share academic data and Chitti endpoints. |
| **Native mobile architecture** | Flutter widgets, Riverpod, GoRouter and Dio; secure session persistence, single-flight token refresh and one bounded 401 retry. No WebView wrapper. |
| **Two inference providers** | Retained local Ollama service plus an opt-in Transformers/PyTorch ZeroGPU adapter; both feed the existing JSON/SSE client interface. |
| **Authenticated cloud inference** | HMAC-SHA256 signs short-lived requests. Transactional nonce checks and per-identity limits reject replay and bound abuse before GPU allocation. |
| **Document intelligence** | FastAPI validates and processes PDF, DOCX, TXT and PPTX; retrieval combines embeddings and keyword relevance with source-backed citations. Implemented locally, not hosted by the Space. |
| **Evidence-driven verification** | **39 gateway, 159 backend and 40 Flutter tests passed on 9 December 2026.** Native goldens, API failure tests and build checks are documented with their limits. |

[Review the verification ledger →](docs/VERIFICATION.md)

## The product

Academic material is often spread across curriculum documents and shared folders. Digital Library organizes discovery into a consistent path:

**Regulation → University → Branch → Year → Semester → Subject → Unit**

The website supports the configured JNTU university/regulation combinations, subject-folder search and syllabus links. The native app uses those same sources on demand, adds native PDF handling for direct PDF URLs, and preserves account and chat state boundaries. Some academic PDF links are not deployed; the platform does not promise that every listed resource is available.

<table>
<tr><th>Academic discovery</th><th>Syllabus detail</th></tr>
<tr><td><img src="docs/assets/web-subjects.jpg" alt="Live website listing first-year CSE subjects" width="540"/></td><td><img src="docs/assets/web-units.jpg" alt="Live website showing Linear Algebra and Calculus units" width="540"/></td></tr>
<tr><th>Native home</th><th>Native Chitti interface</th></tr>
<tr><td align="center"><img src="Digital-Library-Mobile/test/golden/baselines/home-390.png" alt="Flutter golden-test render of the native home screen at 390 logical pixels" width="270"/></td><td align="center"><img src="Digital-Library-Mobile/test/golden/baselines/chitti-390.png" alt="Flutter golden-test render of the native Chitti screen at 390 logical pixels" width="270"/></td></tr>
</table>

**Mobile images are Flutter golden-test renders, not phone screenshots.** No physical device was attached for this documentation run. A signed Android APK exists locally, but no public GitHub release was found; there is intentionally no download button.

[View the full gallery and image provenance →](docs/SHOWCASE.md)

## Architecture

```mermaid
flowchart LR
    Web[Next.js web client] -->|Cookie session| Gateway[Shared Next.js gateway on Vercel]
    Mobile[Native Flutter client] -->|Bearer token| Gateway
    Web --> Auth[Supabase Auth]
    Mobile --> Auth
    Gateway -->|Verify identity| Auth
    Gateway --> Catalog[Versioned academic JSON sources]
    Gateway -->|Signed General and Library requests| Cloud[Hugging Face ZeroGPU: Qwen3]
    Cloud -->|Stream deltas| Gateway
    Gateway -.->|Document requests: separate hosting required| Local[FastAPI and local Ollama]
    Local --> Retrieval[Extraction, embeddings and retrieval]
    Retrieval --> SQLite[Local SQLite and files]
    Retrieval -.->|Configured alternative| Supabase[Supabase PostgreSQL, pgvector and private Storage]
    Gateway -->|JSON or SSE| Web
    Gateway -->|JSON or SSE| Mobile
```

**Solid cloud path:** the deployed website, shared authentication and ZeroGPU text inference. **Dashed paths:** implemented integrations requiring a reachable document service and verified storage configuration. Academic catalogue data is served from the website’s JSON sources—not from invented Supabase academic tables.

[Architecture and trade-offs](docs/ARCHITECTURE.md) · [API contracts](docs/API.md) · [Security boundaries](docs/SECURITY.md)

## Chitti AI

Chitti customizes and deploys **Qwen3 1.7B** as an educational assistant. Its system instructions prioritize clear explanations, practical examples and acknowledging uncertainty. This is **prompt customization and inference engineering**, not a claim to have trained or fine-tuned the base model.

The local `chitti:v0.1` Ollama model is defined in [Modelfile](Chitti-AI/Modelfile). The independently maintained [cloud Space source](https://huggingface.co/spaces/shivaraj07/chitti-ai/tree/main) loads `Qwen/Qwen3-1.7B` with Transformers and PyTorch under `spaces.GPU`. Both retain a 2,048-token context, a 512-token output budget, temperature 0.3 and disabled thinking.

| Feature | Deployed ZeroGPU path | Local FastAPI / Ollama path |
|---|---|---|
| General chat | Implemented; production response recorded 8 Dec | Implemented |
| Digital Library mode | Bounded keyword retrieval from the gateway’s academic catalogue | Local syllabus lookup when configured |
| My Documents | **Requires a separate reachable document service** | Owner-scoped document retrieval |
| PDF / DOCX / TXT / PPTX uploads | Not processed by the Space | Validation, extraction, chunking and indexing |
| Embeddings / vector retrieval | Not part of cloud text inference | Ollama embeddings; SQLite or Supabase/pgvector store |
| Source citations | Empty for cloud General/Library; not fabricated | Validated against retrieved document chunks |
| Streaming / stop | Gradio output adapted to SSE; cancellation forwarded | Ollama NDJSON adapted to SSE; disconnect cleanup |

Cloud readiness was rechecked on **9 December 2026**. Generation and cancellation results from **8 December** are historical live evidence; today’s documentation checks did not consume GPU inference quota. Free quota exhaustion is a real, previously observed limitation.

[AI request flow and retrieval design →](docs/ARCHITECTURE.md#chitti-request-flow)

## Decisions worth inspecting

- **Reuse identity, not client assertions.** The gateway verifies the exact Supabase token before forwarding identity. Malformed credentials never fall back to anonymous access. See [gateway authentication](Digital-Library/src/lib/chitti/server.js).
- **Keep cloud inference optional.** Provider selection changes General/Library inference while document operations retain the existing authenticated FastAPI contract. See [cloud adapter](Digital-Library/src/lib/chitti/cloud.js).
- **Treat incomplete streams as failure.** Native SSE parsing handles fragmented UTF-8 and multiline data; the cloud adapter requires a terminal completion event. See [SSE decoder](Digital-Library-Mobile/lib/src/core/network/sse.dart) and [transport tests](Digital-Library/tests/chitti-cloud.test.mjs).
- **Bound session recovery.** Concurrent refreshes share one future; an authenticated 401 can retry once, with multipart uploads excluded from automatic replay. See [native API client](Digital-Library-Mobile/lib/src/core/network/api_client.dart).
- **Measure visual work without overstating parity.** Website reference captures and Flutter goldens support comparison; platform fonts, native navigation and the lightweight Chitti launcher remain documented differences. See [parity tracker](Digital-Library-Mobile/docs/PARITY_TRACKER.md).

## Stack by responsibility

| Layer | Technologies in use |
|---|---|
| Web and shared API | Next.js 16, React 19, JavaScript, CSS, Route Handlers, Supabase SSR, Gradio JS client |
| Native app | Flutter / Dart, Riverpod, GoRouter, Dio, Supabase Flutter, secure storage, pdfrx |
| Local AI service | Python 3.11+, FastAPI, HTTPX, Pydantic, Ollama, PyMuPDF, python-docx, python-pptx |
| Data and identity | Supabase Auth; SQLite; optional Supabase PostgreSQL, pgvector and private Storage |
| Cloud model serving | Qwen3 1.7B, Transformers, PyTorch, Gradio, Hugging Face ZeroGPU |
| Quality and delivery | Node test runner, pytest, Ruff, Flutter tests/goldens, Vercel, Android signing configuration |

Exact dependency constraints live in [package.json](Digital-Library/package.json), [pubspec.yaml](Digital-Library-Mobile/pubspec.yaml), [pyproject.toml](Chitti-AI/pyproject.toml) and the [Space requirements](https://huggingface.co/spaces/shivaraj07/chitti-ai/blob/main/requirements.txt).

## Repository and local development

```text
Digital-Library/                 Next.js website + shared API gateway
Digital-Library-Mobile/          Native Android/iOS Flutter client
Chitti-AI/                       Local inference + document RAG service
  supabase/migrations/          Reviewed SQL source; deployment not assumed
docs/                           Architecture, setup, API, security and evidence
```

`Chitti-AI-Cloud/` may exist beside these folders in a local checkout, but it is **an ignored, independent Hugging Face repository**, not a tracked monorepo package or submodule.

```sh
git clone https://github.com/Shivaraj766/Digital-Library.git
cd Digital-Library/Digital-Library
npm ci
cp .env.example .env.local  # Populate your public Supabase settings; keep secrets local.
npm run dev
```

[Full development guide](docs/DEVELOPMENT.md) · [Web setup](Digital-Library/README.md) · [Mobile setup](Digital-Library-Mobile/README.md) · [Local AI setup](Chitti-AI/README.md) · [Deployment guide](docs/DEPLOYMENT.md)

## Current boundaries and next work

- Free ZeroGPU has shared quotas, cold starts and queue limits. Application quota/replay records are ephemeral; persistent admission control is follow-up work.
- Cloud document intelligence needs a separately reachable FastAPI, embedding and storage service. Two-user production Supabase/RLS verification is still pending.
- Some relative syllabus PDF paths have no corresponding deployed files. Resource hosting and link auditing remain necessary.
- Native email/recovery deep links need dashboard configuration and live account checks. Physical-device profiling and iOS release distribution are not certified.
- Android signing configuration exists, but the Gradle fallback can use a debug key when release properties are missing. Verify the certificate before distributing any artifact.
- Public APK distribution, CI/CD, monitoring and a broader accessibility review remain follow-up work—not implemented guarantees.

## Author

**G Shivaraj Singh** — Full-Stack Developer with interests in AI engineering, mobile development, backend systems and cloud architecture.

This project brings together product implementation, shared API design, native mobile work and model-serving operations. [GitHub](https://github.com/Shivaraj766) · [LinkedIn](https://www.linkedin.com/in/shivaraj-singh)

Author display name follows the supplied professional profile. GitHub identity was checked; LinkedIn blocked automated inspection. See the [link verification record](docs/VERIFICATION.md#public-links).

No new license is granted by this README. Existing third-party notices and asset terms remain in effect; see [asset provenance](docs/SHOWCASE.md#asset-provenance).
