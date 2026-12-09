# Shared API

[Portfolio](../README.md) · [Architecture](ARCHITECTURE.md)

Public base: `https://digital-library-x8wa.vercel.app`. Local development: `http://localhost:3000`. These are Next.js endpoints used by both clients; the browser does not call Ollama directly.

## Authentication

Browser requests use Supabase session cookies. Native requests send `Authorization: Bearer <SUPABASE_ACCESS_TOKEN>`. The server verifies the exact token with Supabase before forwarding identity. Malformed, expired or unverified supplied credentials fail closed.

General and Library chat support anonymous requests. Document endpoints and document-mode chat require authentication. Authentication unavailable/misconfigured can return 503 rather than pretending the user is anonymous.

Web login, signup, reset and logout are **Server Actions**, not invented `/api/login` endpoints. `/auth/confirm` exchanges the web email token or prepares password recovery. Flutter uses the Supabase SDK and `digitallibrary://auth/callback`; live native email-link verification remains pending.

## Academic and health routes

| Method and route | Query / response | Access |
|---|---|---|
| `GET /api/health` | Academic store summary, status and source metadata | Public |
| `GET /api/syllabus` | No filters: complete catalogue; prefer scoped queries below | Public |
| `GET /api/syllabus?regulation=R23&university=JNTUGV&branch=CSE&year=1` | Year projection with semesters, syllabus links and subject counts | Public |
| Same route plus `semester=1` | Semester syllabus and subjects | Public |
| Same route plus `semester=1&subject=Linear%20Algebra%20and%20Calculus` | Subject syllabus and unit names/links | Public |
| `GET /api/subjects?university=JNTUGV` | `{ university, subjects }` from existing subject-folder JSON | Public |
| `GET /api/chitti/health` | Authentication status, backend health/readiness and model | Optional session |

Partial academic filters require regulation, university, branch and year; a subject also requires semester. Invalid combinations return 400. Unknown scoped content can produce empty projections rather than 404. Academic responses support five-minute caching; local syllabus responses provide ETag/Last-Modified. The remote syllabus override falls back to local data on upstream failure. No pagination contract exists for these lists.

```sh
curl --fail 'https://digital-library-x8wa.vercel.app/api/syllabus?regulation=R23&university=JNTUGV&branch=CSE&year=1&semester=1'
```

## Chat

`POST /api/chitti/chat` returns JSON. `POST /api/chitti/chat/stream` returns `text/event-stream`.

```json
{
  "message": "Explain binary search briefly.",
  "mode": "general",
  "history": []
}
```

Optional fields: `document_ids`, `conversation_id`, `history` (`user`/`assistant` turns), and `library_context` (regulation, university, branch, year, semester, subject, unit). The local schema accepts at most 4,000 message characters, 12 history turns of at most 2,000 characters each, and five document IDs. The cloud path also enforces bounded history/context. Client-supplied context prose or identity cannot become trusted cloud instructions.

JSON responses contain `answer`, `model`, `statistics`, `duration_ms`, `done_reason`, `mode`, and `citations`. Statistics depend on the provider; do not assume every timing field is populated. Cloud General/Library responses have no document citations.

```sh
curl --no-buffer 'https://digital-library-x8wa.vercel.app/api/chitti/chat/stream' \
  -H 'Content-Type: application/json' \
  -d '{"message":"Explain binary search briefly.","mode":"general"}'
```

This command consumes shared inference quota. It is not part of the documentation validation script.

### SSE contract

| Event | Data | Meaning |
|---|---|---|
| `token` | `{ "text": "…", "model": "…" }` | Append this delta; it is not a cumulative replacement |
| `citation` | `{ "citations": [...] }` | Retrieved-document references, when available on the local RAG path |
| `done` | Model, statistics, duration and completion reason | Successful terminal response |
| `error` | `{ "error": { "code": "…", "message": "…" } }` | Terminal failure after streaming has begun |

Before streaming headers, failures use HTTP status and JSON. After headers, a failure uses `error`, not a false `done`. Premature EOF without completion is a failure. A disconnected client cannot receive a terminal event. Stop/abort propagates to the upstream request; work and quota already spent are not refunded by implication.

![SSE streaming and cancellation flow](assets/architecture/sse-streaming.svg)

*Editable Mermaid source: [`sse-streaming.mmd`](assets/architecture/sse-streaming.mmd).*

## Documents: separate backend required

All these endpoints require a verified user and a reachable `CHITTI_BACKEND_URL`. They do not become available merely because the ZeroGPU Space is ready.

| Method and route | Contract |
|---|---|
| `GET /api/chitti/documents` | Owner-scoped document listing; gateway forwards supported query parameters |
| `POST /api/chitti/documents/upload` | Multipart `file`, optional `conversation_id`, optional `wait`; preserves filename |
| `GET /api/chitti/documents/:id` | Document metadata and processing status |
| `DELETE /api/chitti/documents/:id` | Delete an owned document |
| `POST /api/chitti/documents/search` | Authenticated retrieval request forwarded to FastAPI |

Uploads support PDF, DOCX, TXT and PPTX. Default limits are 10 MiB per file and five documents per conversation. The authoritative schemas and detailed responses are in [local API contracts](../Chitti-AI/docs/API.md), [document schemas](../Chitti-AI/src/chitti_ai/schemas/documents.py) and [phase-two RAG documentation](../Chitti-AI/docs/PHASE2_RAG.md).

## Error conventions

Chitti errors use `{ "error": { "code", "message" } }`. Common statuses: 401 authentication, 422 invalid input, 429 overload/quota, 503 unavailable provider. The local document service also uses 404, 409, 413 and 415 for missing resources, conflicts, oversized uploads and unsupported types. Academic routes use their existing simpler error strings; there is no universal error envelope across all endpoints.

Gateway relays preserve upstream status and `Retry-After`. Cloud quota messages are sanitized; raw upstream diagnostics and secret configuration are not sent to clients. Read [security](SECURITY.md) for identity and storage boundaries.
