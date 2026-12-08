# Chitti AI engineering instructions

- Work inside `Chitti-AI`. Do not modify the sibling `Digital-Library` repository.
- Preserve the `chitti_ai` src package, existing model configuration, Python 3.11
  compatibility, and `uv.lock`. Use uv and existing dependencies.
- Keep API routes, settings, schemas, model integration, chat orchestration, and
  dataset processing separate. Prefer small concrete modules over frameworks.
- Default to the installed `chitti:v0.1` model through local Ollama. Do not
  download models, call paid AI APIs, or add CUDA/heavy training dependencies.
- Keep API binding on loopback, thinking disabled, and one active inference by
  default. Admission must reject excess requests immediately. Use one worker.
- Close upstream HTTP responses and release admission slots on errors, timeouts,
  cancellations, and client disconnects. Streaming must finish with `done` or a
  safe `error` event; never treat premature EOF as success.
- Keep exceptions, prompts, credentials, and internal settings out of public error
  responses. Do not enable wildcard CORS or public hosting for this phase.
- Preserve unknown academic/source/license metadata as unknown. Never invent
  academic content or infer a license from a file name. Keep page provenance,
  document hashes, duplicate information, empty pages, and OCR flags.
- Synthetic document content is allowed only in clearly labeled test fixtures.
  Keep raw documents, generated datasets, local settings, weights, and checkpoints
  out of Git. Review `.gitignore` before adding new artifact paths.
- Use mocked upstream responses for deterministic automated tests. The `live`
  marker is opt-in and requires the actual installed model; do not silently skip
  failures or claim checks that were not executed.
- Run the checks below after relevant changes. Update API/dataset documentation
  when contracts change. Do not start training, add Supabase RAG, or introduce
  Docker for local Mac GPU inference as part of Phase 1.

```sh
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run pytest -m live tests/integration/test_live.py -v -s
```
