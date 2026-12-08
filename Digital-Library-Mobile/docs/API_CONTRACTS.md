# API contracts — audited existing behavior

All URLs below use the existing Next.js origin. Native app must never call Ollama or hold an internal/service-role secret. No API changes implemented at this checkpoint.

## Authentication
Current gateway `Digital-Library/src/lib/chitti/server.js`: cookie session → getSession → getUser(exact access token). Proposed extension: explicit Authorization Bearer token validated via Supabase getUser; supplied invalid credentials fail closed, never fall back to cookies/anonymous. Cookie flow must retain existing behavior. Resource user IDs are derived from verified auth, never request bodies. Health currently reports cookie identity only.

## Academic API
Source: `src/app/api/syllabus/route.js`, `src/lib/syllabus-store.js`.
`GET /api/syllabus`: public. No filters returns full normalized regulation→university→branch→year→semester tree (avoid on mobile startup).
Filters: `regulation, university, branch, year` all required when any filter present; optional `semester`; `subject` requires semester. Strings trimmed. Unknown combination returns empty data, not 404.
- Year response: `{regulation,university,branch,year,semesters:{"1":{semesterSyllabus:string|null,subjectCount:number},...}}`.
- Semester: `{regulation,university,branch,year,semester,semesterSyllabus,subjects:[{name,subjectName,subjectSyllabus:string|null,unitNames:[{name,title,unitPdf:string|null}]}]}`.
- Subject: `{regulation,university,branch,year,semester,semesterSyllabus,subject,subjectSyllabus,unitNames}`. Exact then case-insensitive trimmed match.
- 400 `{error:string}` missing filter; 500 `{error:"Syllabus data not available",message:string}`.
- Cache-Control public max-age=300/stale-while-revalidate=600; local ETag, Last-Modified; If-None-Match→304. Remote proxy forwards queries, uses 5s timeout, falls back locally, may return legacy full-tree format. No pagination.
`GET /api/health`: 200 `{ok,status,timestamp,service,source,regulations,totalSubjects,cacheLoadedAt}`; 503 unhealthy subset. No-store.

## Chitti endpoints
Source prefix `Digital-Library/src/app/api/chitti/`; Python schema source `Chitti-AI/src/chitti_ai/schemas/`.

| Method/path | Authentication | Request | Response |
|---|---|---|---|
| GET /api/chitti/health | Optional | none | 200 `{authenticated,authConfigured,user:{id,email}|null,backendHealthy,backendReady,model}` |
| POST /api/chitti/chat | Optional except document mode/IDs | ChatRequest | 200 ChatResponse |
| POST /api/chitti/chat/stream | Same | ChatRequest | 200 SSE stream; non-2xx JSON |
| GET /api/chitti/documents | Required | optional conversation_id query | `{documents:Document[],max_upload_bytes,max_documents_per_conversation}` |
| POST /api/chitti/documents/upload | Required | multipart file, optional conversation_id, wait=true/false | 201 Document |
| GET /api/chitti/documents/{id} | Required | ID `[A-Za-z0-9._:-]{1,128}` | 200 Document |
| DELETE /api/chitti/documents/{id} | Required | same ID | 200 `{deleted:boolean,id:string}` |
| POST /api/chitti/documents/search | Required | `{query,document_ids:[],limit:6}` | `{query,results:SearchResult[]}` |

ChatRequest: nonblank message 1..4000 chars; mode general/documents/library; up to 5 unique safe document IDs; conversation_id <=128 safe chars; history <=12 turns `{role:user|assistant,content:1..2000 chars}`. library_context fields regulation<=64, university/branch<=128, year/semester<=64, subject/unit<=200. Next gateway allowlists fields. FastAPI rejects extras. Website sends last eight history turns truncated to 1800 characters. No persistent conversation messages endpoint.
ChatResponse: answer, model, statistics (nullable token/duration counters), duration_ms, done_reason nullable, mode, citations.
Document: id, filename, file_type, mime_type, file_size_bytes, document_sha256, duplicate_of nullable, is_duplicate, status, progress_percent, stage, page_count, chunk_count, embed_model/dimension nullable, error_code/message nullable, created_at, updated_at, indexed_at nullable. Status uploaded/extracting/chunking/embedding/indexing/ready/failed. Default 10 MiB, five docs; consume advertised limits. Metadata listing has no cursor/page contract. No original-private-file download endpoint exposed by Next.
Search: query 1..1000 chars; <=20 IDs; limit 1..20. Results include chunk_id/document_id/document_name/chunk_index, locator_type, page_number/slide_number/section_id, locator_label, excerpt, token_count, semantic_score/keyword_score/score.
Citation: chunk_id/document_id/document_name, locator_type page|slide|section, optional page_number/slide_number/section_id, locator_label, excerpt, nullable score.

## Streaming
POST response is UTF-8 text/event-stream. Blank line separates events; data lines combine with newline.
- token `{text,model}`
- citation `{citations:[Citation]}`
- done `{model,statistics,duration_ms,done_reason}`
- error `{error:{code,message}}`
Parser must handle split UTF-8, CR/LF/CRLF across chunks, comments, multiple events, multiline data and truncated EOF. EOF without done/error is failure. Mobile cancellation closes Dio stream; existing Next forwards request.signal and upstream response body. Verify actual end-to-end disconnect releases inference admission; source inspection is not proof.

## Errors and retries
Chitti JSON errors `{error:{code,message}}`, no-store; relay preserves Retry-After. 401 unauthorized; 404 document_not_found (also other owners); 409 document_not_ready; 413 file_too_large; 415 unsupported_file_type; 422 invalid_request/corrupted_document/encrypted_document/scanned_document/empty_document/too_many_documents/no_documents_selected; 429 inference_busy; 502 invalid_upstream_response/upstream_error/embedding_dimension_mismatch/storage_error; 503 auth_unavailable/backend_unavailable/ollama_unavailable/model_unavailable/embedding_model_unavailable; 504 inference_timeout. Stream pre-response abort may return 499. Never automatically replay uploads, deletes or chat generation; user retries explicitly. Bounded retry can apply to idempotent reads.

## Auth actions and gaps
`src/app/auth/actions.js` login/signup/forgotPassword/resetPassword and `auth/signout/actions.js` are browser Server Actions, not mobile REST contracts. Use existing Supabase SDK directly with equivalent validation and configured native redirect allowlist. `/auth/confirm` accepts token_hash and email/recovery type; invalid links redirect, recovery cookie lasts 15 min at /reset-password, confirmation redirects only to sanitized local next. Native link design must preserve recovery proof and avoid secrets in logs/screenshots.
Missing shared all-subject catalog endpoint is needed for the separate Drive-folder dataset. No invented profile/settings API, no duplicate database, no new Drive repository. Live Supabase RLS deployment and two-user isolation are unverified.


## Implemented gateway changes (2026-12-07)

The shared Chitti auth helper now accepts the route Request and validates explicit Bearer credentials with getUser. All Chitti routes pass their Request; absent headers retain the existing cookie path. Malformed/expired supplied tokens do not downgrade to cookie/anonymous. 27 deterministic gateway tests passed after the change; live two-user validation remains pending.

Added public `GET /api/subjects?university=JNTUGV`: trimmed/uppercased university, required and <=32 characters; 400 `{error:string}` otherwise. Response `{university,subjects:[original catalog entries]}`; unknown university returns an empty list. Cache-Control public,max-age=300. Uses the exact existing website JSON, no copied source or new database.
