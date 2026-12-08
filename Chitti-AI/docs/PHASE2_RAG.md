# Phase 2 — Document Intelligence and RAG Architecture

## Overview

Phase 2 extends Chitti AI and Digital Library with private per-user document uploads,
local embedding indexing via Ollama, hybrid semantic + keyword retrieval, grounded
question answering with validated citations, hierarchical summarization, and Next.js
BFF integration.

## Architectural Decisions

1. **Same-origin Next.js BFF + Loopback FastAPI**
   - Browser clients communicate exclusively with Next.js route handlers under
     `/api/chitti/*` (`Digital-Library/src/app/api/chitti/`).
   - Server routes validate the user session via Supabase (`supabase.auth.getUser()`)
     and forward verified identities to FastAPI (`127.0.0.1:8000`).
   - Browser code never receives `CHITTI_BACKEND_URL`, `CHITTI_BACKEND_SHARED_SECRET`,
     or `SUPABASE_SERVICE_ROLE_KEY`.

2. **Pluggable Storage (`SQLiteDocumentStore` + `SupabaseDocumentStore`)**
   - **Local fallback (`STORAGE_BACKEND=sqlite` or `auto` without service role key):**
     Stores raw files in `DATA_DIR/files/<user_id>/<document_id>/<sha256>.<ext>` and
     metadata + packed `float32` embeddings in `DATA_DIR/chitti_rag.sqlite3`.
   - **Supabase production (`STORAGE_BACKEND=supabase` or `auto` with service role key):**
     Uses private Storage bucket `user-documents`, tables `ai_user_documents`,
     `ai_user_document_chunks` (`vector(384)` + `tsvector`), `ai_conversation_documents`,
     Row Level Security, and RPC `match_user_document_chunks`.
   - Migration file: `supabase/migrations/20261206_document_rag.sql`.

3. **Hardware-Conscious Processing (M1 8 GB Unified Memory)**
   - LLM inference concurrency remains capped at `MAX_CONCURRENT_REQUESTS=1` via
     `InferenceGate` (single ASGI worker).
   - Embedding jobs run sequentially under `asyncio.Semaphore(1)` in bounded batches
     (`EMBED_BATCH_SIZE=8`) using Ollama `/api/embed` with `all-minilm:22m`.
   - Chunks target `180–220` tokens with `30`-token overlap and are capped within
     `EMBED_MAX_TOKENS=256`. Embedding vector dimensions are validated before DB writes.
   - No large models are downloaded automatically; no CUDA dependencies are used.

4. **Grounding, Hierarchical Summarization, and Security**
   - Document text is wrapped in `<untrusted_document_context>` delimiters with boundary
     tag neutralization so uploaded instructions cannot override system policies.
   - Summarization queries on documents exceeding the 2048-token prompt budget use
     sequential batch summarization followed by synthesis.
   - Citations are constructed strictly from server-side retrieved chunk metadata and
     suppressed on missing-information refusals.
   - Every table, storage path, retrieval query, and delete operation enforces strict
     `user_id` ownership checks.

## Commands

### Chitti-AI Backend

```sh
cd Chitti-AI
uv sync
uv run pytest
uv run ruff check .
uv run ruff format --check .

# Optional: pull the small local embedding model (46 MB) for live Ollama RAG
ollama pull all-minilm:22m

# Start FastAPI backend (single worker on loopback)
uv run chitti-ai serve
```

### Digital-Library Frontend

```sh
cd Digital-Library
npm run lint
npm run build
npm run dev
```

## Remaining Manual Setup for Live Full-Stack Use

1. Pull `all-minilm:22m` in Ollama (`ollama pull all-minilm:22m`) so local `/api/embed`
   works with real embeddings.
2. Add `SUPABASE_URL` and `SUPABASE_PUBLISHABLE_KEY` (matching `Digital-Library/.env.local`)
   to `Chitti-AI/.env` (or configure `CHITTI_BACKEND_SHARED_SECRET` / `BACKEND_SHARED_SECRET`
   in both `.env.local` and `Chitti-AI/.env`) so FastAPI verifies logged-in Digital Library users.
3. Optional: Apply `Chitti-AI/supabase/migrations/20261206_document_rag.sql` in Supabase
   SQL Editor and set `SUPABASE_SERVICE_ROLE_KEY` in `Chitti-AI/.env` to switch from
   local SQLite fallback to persistent Supabase Storage + pgvector.
