# Academic PDF datasets

## Inputs and provenance

Use `data/raw/pdfs/` for PDFs and `data/raw/syllabus/` for syllabus PDFs. The chosen
input directory is searched recursively, including uppercase `.PDF` extensions.
File symlinks are ignored and directory symlinks are not traversed. Do not put
outputs inside the raw input root.

Optional metadata is a UTF-8 JSON manifest with a `files` mapping. Keys are exact,
case-sensitive POSIX paths relative to the input directory, without `..`, leading
slashes, or `./`. The following is a **format template**, not real academic data;
replace its path and fill only values supported by your source:

```json
{
  "files": {
    "relative/path/document.pdf": {
      "title": null,
      "subject": null,
      "branch": null,
      "regulation": null,
      "academic_year": null,
      "semester": null,
      "unit": null,
      "source": null,
      "source_url": null,
      "license": null,
      "license_url": null,
      "permission_notes": null
    }
  }
}
```

All metadata values are strings or `null`; use strings for semester/year/unit.
Fields can be omitted. Unknown keys fail validation so misspellings are not lost.
Explicit nonempty title/subject values override embedded PDF metadata; otherwise
embedded title/subject are preserved. Other fields come only from the manifest.
Document-level values apply to each page; split or enrich multi-unit documents
later when page-specific academic labels have been verified. Unknown fields stay
`null`; filenames/directories are never treated as academic evidence. An absent
license is not an assertion that reuse is permitted.

```sh
uv run chitti-process-pdfs data/raw/pdfs \
  --metadata data/manifests/sources.json \
  --output data/processed/pages.jsonl \
  --report data/manifests/processing-report.json
```

The Python API is `chitti_ai.datasets.pipeline.process_pdfs(input_dir, output_file,
report_file, metadata_file=None, overwrite=False)` with `pathlib.Path` arguments
and keyword-only metadata/overwrite options. The CLI is also available through
`uv run python -m chitti_ai.datasets.cli`.

## JSONL schema version 1

One JSON object is emitted for every accessible page, including empty pages,
likely scans, duplicates, and pages whose extraction failed.

| Field | Meaning |
| --- | --- |
| `schema_version` | `1` |
| `id` | SHA-256 of relative source path, document hash, and one-based page number |
| `document_sha256` | SHA-256 of original PDF bytes, computed in chunks |
| `source_file` | Path relative to input root |
| `page_number` | One-based page number |
| `metadata` | Academic/source/license fields listed above |
| `text` | Normalized extracted text; may be empty |
| `text_sha256` | Exact normalized-text hash; `null` for empty text |
| `status` | `ok`, `empty`, `needs_ocr`, or `extraction_failed` |
| `is_empty` | Whether extracted normalized text is empty |
| `needs_ocr` | No extractable text, but images or vector paths are present |
| `duplicate_document_of` | First identical PDF's relative path, or `null` |
| `duplicate_page_of` | First identical normalized nonempty page's record ID, or `null` |

IDs are repeatable for unchanged input roots, relative paths, and document bytes.
Renaming a source changes its page record IDs while retaining document identity
through `document_sha256`. Duplicate detection is deterministic, exact, and
case-sensitive; it does not delete rows or equate near-duplicate academic content.
Empty pages are not considered duplicates.

Text cleaning uses Unicode NFC, line-ending normalization, control-character
removal, horizontal whitespace collapsing, and repeated blank-line reduction.
It preserves case, mathematical superscripts/subscripts, and line-end hyphens.
It does not infer reading order beyond PyMuPDF's sorted text extraction, repair
equations, reconstruct tables, remove headers, or invent missing content.

## Report and review

The report includes `schema_version`, `statistics`, per-document records, structured
`issues`, and `unused_metadata` paths. It records document hashes and known metadata
even for duplicates. Corrupt/unreadable and password-protected PDFs are reported
and skipped without stopping other documents. Individual page failures produce
an `extraction_failed` record and a partial-document report. No password guessing
or automatic OCR is attempted.

Statistics distinguish files discovered, documents processed/failed, duplicate
documents, pages total/written/with text, empty pages, OCR pages, failed pages,
duplicate pages, and extracted characters. `documents_processed` includes partial
documents. `empty_pages` counts genuinely blank detections; `ocr_pages` and
`failed_pages` are separate counts. `pages_with_text` includes retained duplicates.

The OCR check is conservative: image/vector-only pages are flagged, including some
diagrams. Pages with partial text plus scanned content may still need manual OCR
review. OCR flags and extraction success do not establish dataset quality.

Useful downstream filters are `status == "ok"`, nonempty `text`, and, when wanted,
`duplicate_page_of == null`. Review source/license metadata before ingestion or
training. Keep the original page records and report for provenance.

Existing outputs are rejected by default. `--overwrite` explicitly replaces them.
Invalid metadata is rejected before writing outputs. Zero PDFs produces an empty
JSONL with a zero-count report; it never generates substitute academic content.
Exit code 2 signals document/page failures, while OCR flags alone leave exit code
0 and print a review notice. Output publication details are in
[ARCHITECTURE.md](ARCHITECTURE.md).
