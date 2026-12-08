import argparse
import json
import sys
from pathlib import Path

from chitti_ai.datasets.pipeline import process_pdfs


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract academic PDFs into page JSONL"
    )
    parser.add_argument(
        "input_dir", type=Path, help="Root directory to search recursively"
    )
    parser.add_argument(
        "--output", type=Path, default=Path("data/processed/pages.jsonl")
    )
    parser.add_argument(
        "--report", type=Path, default=Path("data/manifests/processing-report.json")
    )
    parser.add_argument(
        "--metadata", type=Path, help="JSON manifest keyed by relative PDF paths"
    )
    parser.add_argument(
        "--overwrite", action="store_true", help="Explicitly replace prior outputs"
    )
    args = parser.parse_args()
    try:
        report = process_pdfs(
            args.input_dir,
            args.output,
            args.report,
            metadata_file=args.metadata,
            overwrite=args.overwrite,
        )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Processing failed: {exc}\n")
    print(json.dumps(report.statistics.model_dump(), indent=2))
    if report.statistics.ocr_pages:
        print(
            "Some pages require OCR; inspect the report before using this dataset.",
            file=sys.stderr,
        )
    if report.unused_metadata:
        print(
            "Some metadata paths did not match a PDF; "
            "inspect unused_metadata in the report.",
            file=sys.stderr,
        )
    if report.statistics.documents_failed or report.statistics.failed_pages:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
