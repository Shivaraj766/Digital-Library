# Architecture

Chitti AI is a single local ASGI process with an independent, synchronous dataset
CLI. The inference server is Ollama; this project does not load model weights into
Python. That keeps the backend modest on an M1 Mac with 8 GB unified memory.

```mermaid
flowchart LR
    Client --> Routes[FastAPI routes and schemas]
    Routes --> Service[Chat service and admission gate]
    Service --> Adapter[Reusable async HTTPX client]
    Adapter --> Ollama[Local Ollama: chitti:v0.1]
    PDFs[PDFs and metadata manifest] --> Pipeline[PyMuPDF page extraction]
    Pipeline --> JSONL[Versioned page JSONL]
    Pipeline --> Report[Statistics and provenance report]
```

## Backend responsibilities

`app.create_app` validates settings, installs safe exception handlers, and creates
the HTTPX client, Ollama adapter, and chat service in lifespan. Shutdown closes the
client. There is no network call at import time or app startup. `/health` confirms
the process is serving; `/ready` independently checks `/api/tags` for the exact
configured model without triggering generation or downloading it.

`schemas.chat` validates a single user message and the upstream fields consumed
by the API. Messages are stripped, strictly strings, limited to 4000 characters,
and reject extra fields. The response reports the actual upstream model identifier
and only statistics Ollama supplied; missing values remain `null`. Character
validation is not token counting: the configured Ollama context window remains
the inference limit, and long prompts may be truncated by Ollama.

`integrations.ollama` sends `think: false` and bounded generation options. It
validates responses, translates transport/protocol failures into safe errors,
and parses incremental NDJSON. Both buffered and streaming generation have an
absolute timeout; occasional tokens cannot keep an inference alive indefinitely.
HTTPX additionally has a five-second connection timeout and a one-second pool
timeout. Environment proxy configuration is disabled for the local client.

`services.chat` owns inference admission and timing. Admission checks/increments
the active counter without an intervening await, making it atomic within the
single event loop. Excess requests immediately receive 429: there is no inference
wait queue. The slot spans the entire streaming response and is released in a
`finally` path. One extra HTTP connection lets readiness run during inference.

`api.transport` listens for ASGI disconnect messages concurrently with inference,
including before the first token. It cancels and awaits the operation on disconnect
or task cancellation. For streaming, one context owns the admission slot and
upstream generator through preparation, response transmission, and cleanup.
The first valid frame is fetched before HTTP headers; failures after headers use
an SSE `error` event and never emit a success `done` event. Network disconnects
cannot receive a terminal event.

The API is stateless and accepts one message per request. Model system instructions
come from the existing `Modelfile`. No conversation persistence or RAG is implied.

## Dataset boundaries

The PDF CLI runs separately so extraction cannot block the API event loop. It
reads one document/page at a time and streams JSONL to a temporary file, holding
only hash indexes and per-document reports across the run. PDF discovery sorts
paths for deterministic canonical duplicates. Fingerprint memory therefore grows
with distinct pages/documents, not with the corpus's full extracted text.

The byte hash identifies document content, while each record ID includes source
path, document hash, and one-based page number. Text hashes identify exact duplicate
normalized pages. Duplicate rows remain present so distinct provenance and
academic context survive. Paths are relative to the explicitly selected input
root; unknown metadata is never inferred from directory names.

Temporary outputs protect previous files from extraction/write failures. Each
output file is published atomically on the same filesystem. The JSONL and report
are two separate files, **not a transactional pair**: a publication failure can
leave one newly published file. The CLI reports failure; inspect both outputs and
rerun with deliberate overwrite if necessary.

## Future extension points

- Supabase pgvector/RAG can ingest the page schema, retain source/page citations,
  and add chunk/embedding tables without changing extraction. Retrieval belongs
  between request validation and model invocation in the chat service.
- Apple MLX fine-tuning should use a reviewed derivative dataset and separate
  offline tools. The serving adapter can later target a verified exported model.
- From-scratch PyTorch research belongs in an isolated optional environment;
  serving does not depend on it.
- Next.js can use a server-side proxy for the stable JSON and SSE contracts. Add
  authentication, cancellation propagation, and an explicit origin policy before
  any wider exposure.

Multiple API workers or processes need shared admission control; the current gate
does not coordinate across processes. OCR, layout/table reconstruction, semantic
deduplication, retrieval, and model quality evaluation are outside this phase.
