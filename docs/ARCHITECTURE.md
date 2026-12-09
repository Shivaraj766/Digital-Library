# Architecture

[Portfolio](../README.md) · [API](API.md) · [Security](SECURITY.md)

This document describes source inspected on **9 December 2026**. “Implemented” does not mean “deployed”: the cloud text-generation path is live, while the document service needs separate hosting. See [verification](VERIFICATION.md) for the evidence boundary.

## Responsibilities and data ownership

| Component | Owns | Does not own |
|---|---|---|
| Next.js App Router | Web pages, Supabase cookie sessions, academic projections, identity verification, provider routing, SSE relay | Mobile UI or model weights |
| Flutter application | Native screens, route guards, secure session storage, scoped repositories, downloads and stream presentation | A duplicate backend or academic database |
| Local FastAPI service | Authenticated document lifecycle, inference admission, retrieval, citations, local model transport | Public website hosting |
| Hugging Face Space | Signed text-generation requests, OAuth demo, bounded GPU execution and ephemeral quota ledger | Document uploads, embeddings or persistent private storage |
| Supabase | Shared user identity; optional document PostgreSQL/pgvector and private Storage integration | The current academic catalogue, which is JSON-backed |

The root Git repository tracks the first three projects. The cloud clone is ignored locally and maintained in its [own Hugging Face repository](https://huggingface.co/spaces/shivaraj07/chitti-ai/tree/main). It is not a Git submodule.

## Chitti request flow

```mermaid
flowchart TD
    Request[Web or mobile chat request] --> Verify[Gateway verifies cookie or bearer credentials]
    Verify --> Mode{Requested mode and document IDs}
    Mode -->|General or Library with cloud provider| Context[Gateway builds bounded catalogue context for Library]
    Context --> Sign[HMAC envelope: body, verified identity, timestamp, nonce]
    Sign --> Admit[Space verifies signature, expiry, replay and quota]
    Admit --> GPU[ZeroGPU: Qwen3 via Transformers and PyTorch]
    GPU --> Adapter[Gradio cumulative text becomes SSE deltas]
    Mode -->|Documents, or local provider| Local[FastAPI auth and ownership checks]
    Local --> Retrieve[Retrieve eligible context and budget prompt]
    Retrieve --> Ollama[Local Ollama generation]
    Ollama --> Citations[Validate citations against retrieved chunks]
    Citations --> Events[Token, citation, done or error events]
    Adapter --> Events
    Events --> Client[Client renders text and completion state]
    Client -.->|Stop or disconnect| Cleanup[Cancel upstream work and release resources]
```

General chat can be anonymous. If credentials are explicitly supplied and invalid, the gateway rejects them instead of downgrading to anonymous access. Document requests require a verified identity. User IDs and privileged headers from the request body are not trusted.

`CHITTI_PROVIDER=huggingface` selects the cloud path for General/Library only. Document mode and document IDs continue through `CHITTI_BACKEND_URL`. The default/local configuration retains FastAPI/Ollama. The implementation is a small routing branch and adapter, not a generic model-orchestration framework.

### Model and context

[Chitti’s Modelfile](../Chitti-AI/Modelfile) uses `qwen3:1.7b` with educational system instructions. The cloud uses the upstream `Qwen/Qwen3-1.7B` weights, bf16, SDPA and module-scope CUDA placement intercepted by `spaces`.

Both paths retain temperature 0.3, context 2048 and a 512-token output limit, with thinking disabled. The cloud removes oldest history turns until the prompt fits; an oversized current prompt fails rather than silently becoming a successful answer. It bounds generation time and uses a stop signal for the token worker. No training or fine-tuning pipeline is represented by these settings.

Cloud Library mode ranks existing syllabus records by keyword match, includes at most three records within a bounded text budget, and instructs the model to acknowledge missing evidence. It does not perform uploaded-document vector search or return document citations. Local Library mode uses `LibraryKnowledgeService` when its syllabus data path is configured.

### Document intelligence pipeline

```mermaid
flowchart LR
    Upload[Authenticated upload] --> Validate[Size, filename, format and content checks]
    Validate --> Extract[PDF, DOCX, TXT or PPTX extraction]
    Extract --> Chunk[Chunks with source and page metadata]
    Chunk --> Embed[Ollama all-minilm embeddings]
    Embed --> Store{Configured store}
    Store --> SQLite[SQLite vectors and local files]
    Store --> Supabase[PostgreSQL pgvector and private Storage]
    Query[Authenticated question] --> Scope[Authorize selected document IDs]
    Scope --> Search[Semantic and keyword retrieval]
    SQLite --> Search
    Supabase --> Search
    Search --> Budget[Diverse chunks within context budget]
    Budget --> Generate[Grounded generation and validated citations]
```

The backend limits uploads to 10 MiB and selected documents to five by default. It tracks extraction, chunking, embedding and indexing progress, detects duplicate uploads per owner, and can prepare hierarchical summaries for larger documents. Missing evidence can produce an explicit abstention. A conversation identifier associates selected documents; it is not a persistent chat-history browsing feature.

SQLite and Supabase are alternative stores. SQL defines tables, vector search, ownership policies and a private bucket; the presence of this migration is **not proof that it is applied in production**. Supabase service-role access is server-side and requires explicit ownership filters in addition to policies. Live two-user production verification remains outstanding.

## Engineering decisions

| Problem | Decision and implementation | Observed result / trade-off |
|---|---|---|
| Browser cookies do not authenticate a native client | Verify the exact Supabase bearer token or cookie session in the shared gateway | Covered by gateway tests; one identity system, two transport mechanisms |
| Free GPU capacity is intermittent | Keep local Ollama and add an optional signed ZeroGPU provider | Production cloud responses previously recorded; quotas and queue delays remain |
| Chunk boundaries are not event boundaries | Flutter decodes UTF-8 and lines incrementally; cloud adapter checks terminal completion | Fragmentation, EOF and cancellation tests pass; network loss can still interrupt a response |
| Concurrent mobile requests can trigger repeated token refresh | Share an in-flight refresh future; retry authenticated 401 once, excluding multipart replay | Deterministic refresh/retry tests pass; real email/recovery flows still need device checks |
| Local URLs can accidentally reach release builds | Validate public HTTPS origins and public Supabase settings; show non-secret startup diagnostics | Configuration tests pass; Android signing fallback still needs release-time inspection |
| Native UI differs from browser rendering | Recreate widgets using extracted tokens and compare references/goldens | Repeatable visual regression evidence; no claim of complete parity or device profiling |
| Small development machine and limited hosting budget | One local worker, bounded inference, scoped catalogue requests, explicit opt-in live tests | Resource-conscious design; no measured throughput or memory-improvement claim |

## Source map

- [Provider selection and streaming routes](../Digital-Library/src/app/api/chitti/chat/stream/route.js)
- [Cloud context retrieval](../Digital-Library/src/lib/chitti/cloud.js) and [Gradio transport](../Digital-Library/src/lib/chitti/huggingface.js)
- [Academic data store](../Digital-Library/src/lib/syllabus-store.js)
- [Native API client](../Digital-Library-Mobile/lib/src/core/network/api_client.dart) and [chat state](../Digital-Library-Mobile/lib/src/features/chitti/application/chat_controller.dart)
- [RAG orchestration](../Chitti-AI/src/chitti_ai/services/rag.py), [document service](../Chitti-AI/src/chitti_ai/services/documents.py), [store implementations](../Chitti-AI/src/chitti_ai/documents/store.py)
- [Cloud authentication/admission source](https://huggingface.co/spaces/shivaraj07/chitti-ai/blob/main/policy.py)
