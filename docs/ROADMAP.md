# Roadmap

## Phase 1 — local backend and dataset foundation

- Local FastAPI health, readiness, chat, and SSE endpoints.
- Reusable async Ollama client; explicit generation limits and disabled thinking.
- Single-worker inference admission with immediate overload rejection.
- Timeout, cancellation, disconnect, and stream-protocol handling.
- PDF extraction, provenance, metadata, SHA-256 hashes, exact duplicate flags,
  OCR/empty-page detection, JSONL serialization, and processing reports.
- Deterministic tests, opt-in live-model verification, and local operating docs.

The initial corpus is not bundled. Supply authorized source PDFs and known
metadata, inspect OCR flags, and review extraction quality before the next phase.

## Later — retrieval and Next.js integration

Define reviewed chunks and citation rules from page records. Add a separate
embedding workflow and Supabase pgvector schema with document/page provenance.
Evaluate retrieval on a real, reviewed academic question set. Then add retrieval
to the chat service, evidence-aware answer behavior, and a Next.js server proxy
that preserves SSE/cancellation. Define authentication and deployment boundaries
before enabling access beyond this machine.

No database, Supabase credentials, embedding model downloads, or RAG code is
included in Phase 1.

## Later — Apple MLX adaptation

Build a source-reviewed instruction dataset with licensing and train/validation
splits that avoid duplicate leakage. Establish a reproducible baseline first.
Evaluate a small MLX adapter within measured M1 memory limits, then compare
quality and speed before exporting a serving model. Keep training dependencies
and checkpoints separate from the backend.

No fine-tuning or training framework installation is included in Phase 1.

## Separate research track — from-scratch PyTorch

Develop tokenization, a small transformer, training/evaluation loops, and explicit
compute budgets in an isolated research environment. Keep this educational
research independent of the working Ollama service and reviewed RAG corpus.
Do not add CUDA dependencies to the local serving environment.
