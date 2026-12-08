# HTTP API

Base URL: `http://127.0.0.1:8000`. Start with `uv run chitti-ai serve`.
Keep the backend bound to loopback; Next.js server routes in `Digital-Library`
proxy requests and enforce browser session cookies.

| Method and path | Auth | Success | Purpose |
| --- | --- | --- | --- |
| `GET /health` | Public | 200, `{"status":"ok"}` | Application liveness; no Ollama dependency |
| `GET /ready` | Public | 200, `{"status":"ready","model":"chitti:v0.1"}` | Ollama reachable and exact model listed |
| `POST /v1/chat` | Required for `documents` mode | 200, JSON | Generate one answer (with optional RAG citations) |
| `POST /v1/chat/stream` | Required for `documents` mode | 200, SSE | Stream incremental answer text and validated citations |
| `POST /v1/documents/upload` | Required | 201, JSON | Multipart upload, validation, extraction, and indexing |
| `GET /v1/documents` | Required | 200, JSON | List authenticated user's documents |
| `GET /v1/documents/{id}` | Required | 200, JSON | Get document metadata and processing progress |
| `DELETE /v1/documents/{id}` | Required | 200, JSON | Delete document file, metadata, links, and embeddings |
| `POST /v1/documents/search` | Required | 200, JSON | Hybrid semantic + keyword retrieval across user docs |

## Chat requests and responses

`POST /v1/chat` and `POST /v1/chat/stream` accept:

- `message` (required): nonblank string (1..4000 chars)
- `mode` (optional): `"general"` (default unless `document_ids` provided), `"documents"`, or `"library"`
- `document_ids` (optional): up to 5 document IDs owned by the authenticated user
- `conversation_id` (optional): conversation identifier for binding selected documents
- `history` (optional): up to 12 recent `{role, content}` turns for follow-up context
- `library_context` (optional): `{regulation, university, branch, year, semester, subject, unit}`

Extra fields (including client-supplied `user_id` or model overrides) are rejected with `422 invalid_request`.

```sh
curl --fail-with-body http://127.0.0.1:8000/v1/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"Explain what an array is."}'
```

### Chat JSON fields

| Response field | Meaning |
| --- | --- |
| `answer` | Generated answer string |
| `model` | Actual model identifier returned by Ollama |
| `duration_ms` | Backend elapsed inference/processing time in milliseconds |
| `done_reason` | Upstream completion reason, or `null` |
| `mode` | Effective mode (`general`, `documents`, or `library`) |
| `citations` | List of validated citations (`chunk_id`, `document_id`, `document_name`, `locator_type`, `page_number`, `slide_number`, `section_id`, `locator_label`, `excerpt`, `score`) |
| `statistics.*` | Token and duration counters supplied by Ollama (`null` when absent) |

## Server-Sent Events (`/v1/chat/stream`)

Each UTF-8 event has `event: <name>`, one JSON `data: <object>` line, and a blank line.

| Event | JSON data |
| --- | --- |
| `token` | `text` delta and actual `model` |
| `citation` | `{"citations": [...]}` emitted before `done` when validated document citations exist |
| `done` | `model`, `statistics`, `duration_ms`, and `done_reason` |
| `error` | `{"error":{"code":"...","message":"..."}}` |

General chat without documents emits only `token` and `done` (preserving Phase 1 compatibility).
Use `fetch` with a streaming reader and `AbortController` to cancel; disconnects release the
single inference admission slot immediately.

## Document endpoints

All `/v1/documents*` endpoints require an authenticated user (`Authorization: Bearer <token>`
or verified internal service headers from Next.js).

- `POST /v1/documents/upload`: multipart `file` (PDF, DOCX, TXT, PPTX; default 10 MB max), optional `conversation_id`, optional `wait=true|false`. Computes SHA-256 hash, detects per-user duplicates, validates magic headers, and immediately rejects unsupported (`415`), oversized (`413`), corrupted/encrypted/scanned/empty (`422`) files.
- `GET /v1/documents/{id}`: returns `status` (`uploaded`, `extracting`, `chunking`, `embedding`, `indexing`, `ready`, `failed`), `progress_percent` (0..100), `stage`, `page_count`, `chunk_count`, and `embed_dimension`.
- `DELETE /v1/documents/{id}`: removes the original file (local disk or private Supabase bucket), chunk embeddings, conversation links, and metadata row.
- `POST /v1/documents/search`: embeds query with `all-minilm:22m` via `/api/embed` and performs metadata-filtered hybrid semantic + keyword search strictly within the authenticated user's ready documents.

## Errors

Errors use `{"error":{"code":"...","message":"..."}}` without raw exception strings or secrets.

| HTTP status | Error code | Meaning |
| --- | --- | --- |
| 401 | `unauthorized` | Missing or invalid authentication |
| 404 | `document_not_found` | Document missing or owned by another user |
| 409 | `document_not_ready` | Document is still indexing |
| 413 | `file_too_large` | Upload exceeds `MAX_UPLOAD_BYTES` |
| 415 | `unsupported_file_type` | Extension or binary content is not PDF/DOCX/TXT/PPTX |
| 422 | `invalid_request`, `corrupted_document`, `encrypted_document`, `scanned_document`, `empty_document`, `too_many_documents`, `no_documents_selected` | Validation or document extraction failure |
| 429 | `inference_busy` | Active inference capacity full (`Retry-After: 1`) |
| 503 | `ollama_unavailable`, `model_unavailable`, `embedding_model_unavailable` | Local Ollama or required model unavailable |
| 504 | `inference_timeout` | Inference exceeded time limit |
| 502 | `invalid_upstream_response`, `upstream_error`, `embedding_dimension_mismatch`, `storage_error` | Upstream or storage failure |
