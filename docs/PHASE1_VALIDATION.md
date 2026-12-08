# Phase 1 implementation and verification

Verified on 6 December 2026 using the existing Python 3.11.18 uv environment and
the installed local `chitti:v0.1` model. Work was confined to `Chitti-AI`.

## Automated tests

`uv run pytest` completed with **105 passed, 1 deselected** in 1.35 seconds on the
final run. The deselected test is the explicitly opt-in live-model test.

Coverage includes settings and message validation; model payloads and real model
identifiers; optional token statistics; malformed upstream responses; missing
models; connection/read failures; deadlines; capacity rejection; cancellation and
disconnect cleanup before/after the first token; SSE completion/error behavior;
OpenAPI contracts; PDF extraction; metadata; text normalization; hashes; duplicate
tracking; blank and scanned pages; encrypted/corrupt PDFs; page failures;
serialization; overwrite protection; and the PDF CLI's exit codes.

Five import-time PyMuPDF/SWIG deprecation warnings were reported. They are warnings
from the installed dependency bindings, not test failures; no dependency upgrade
or warning suppression was introduced.

## Ruff lint

`uv run ruff check .` completed successfully: **All checks passed**.

## Ruff formatting

`uv run ruff format --check .` completed successfully: **38 files already formatted**.

## Live Ollama integration

`uv run pytest -m live tests/integration/test_live.py -v -s` completed with
**1 passed** in 1.47 seconds on the final run. The test checked application health,
readiness, nonstreaming chat, and SSE against the actual installed model.

The chat reply to the arithmetic smoke prompt was `4`, returned as
`model: chitti:v0.1`, with 124 prompt tokens, 2 generated tokens, and 139.563 ms
backend duration in that run. The live test deliberately caps output at 32 tokens;
its stream completed with `done_reason: length` and a valid terminal event.
These are individual observations, not a performance or academic-quality benchmark.

## Running server and real HTTP streaming

Started the actual Uvicorn server with `uv run chitti-ai serve`. Startup completed
on `127.0.0.1:8000`. Real HTTP checks confirmed:

- `/health`, `/ready`, and `/openapi.json` returned 200.
- `/v1/chat` returned a nonempty answer, the actual model, token statistics, and
  backend timing.
- `/v1/chat/stream` delivered 20 incremental text events for the counting smoke
  prompt, followed by `done`. The first text event arrived at 91.279 ms and the
  terminal event at 686.890 ms in this individual run.
- A chat request submitted while another response was streaming returned 429.
- Closing the streaming client released inference capacity; the next chat
  returned 200.
- The server was stopped after verification; lifespan shutdown completed cleanly.

## Dataset conversion

PDF conversion and CLI operation were executed using clearly labeled synthetic
test fixtures created in temporary directories. Tests verified valid JSONL and
report output, metadata/provenance preservation, OCR and duplicate flags,
corrupt/encrypted input handling, and exits 0/1/2. No real academic corpus was
provided, and no substitute academic material was generated. The four requested
data directories contain only `.gitkeep` markers.

## Files and architecture

| Area | Created or updated |
| --- | --- |
| Application | `src/chitti_ai/app.py`, `cli.py`, `__main__.py`, preserved package entry point |
| Backend modules | `api/`, `core/`, `schemas/`, `integrations/`, `services/` |
| Dataset modules | `datasets/models.py`, `text.py`, `pipeline.py`, `cli.py` |
| Tests | `tests/unit/`, `tests/integration/`, shared fixtures/helpers |
| Configuration | `.env.example`, `.gitignore`, scripts/tool settings in `pyproject.toml` |
| Data structure | `data/raw/pdfs/`, `data/raw/syllabus/`, `data/processed/`, `data/manifests/` |
| Documentation | `README.md`, `AGENTS.md`, architecture, API, dataset, roadmap, and this report |

The main decisions are a single-worker local service, lifespan-managed HTTPX,
immediate inference admission/rejection, explicit disconnect cleanup, and
versioned page records that retain provenance and unknown metadata. Future RAG,
pgvector, MLX, PyTorch research, and Next.js work remain separate extension points.

The original `Modelfile`, `.python-version`, third-party dependency declarations,
and `uv.lock` were retained. uv rebuilt only the local editable package for the
new entry points; no additional model or third-party dependency was installed.

## Git hygiene and remaining limits

Git ignore checks confirmed that local environment files, virtual environments,
raw PDFs, generated datasets, provenance manifests, model weights, and checkpoints
are excluded. `.env.example`, directory markers, and `uv.lock` are not ignored.
The repository's initial files were already untracked; work is left uncommitted
and unstaged. Include `uv.lock` when committing the project.

`Digital-Library` had existing local changes before this task. Its final Git status
matched the initial status, and none of its files were edited.

There are no unresolved Phase 1 implementation blockers. Supply and review the
real PDF corpus before dataset use. OCR is detection only, duplicate detection is
exact, and the JSONL/report pair is not a two-file transaction. Inference admission
requires one worker/process. These limits and future work are documented in
`ARCHITECTURE.md`, `DATASETS.md`, and `ROADMAP.md`.
