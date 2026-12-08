import hashlib
import json
import os
import tempfile
from pathlib import Path, PurePosixPath
from typing import TextIO

import pymupdf

from chitti_ai.datasets.models import (
    AcademicMetadata,
    DocumentReport,
    MetadataManifest,
    PageRecord,
    ProcessingIssue,
    ProcessingReport,
)
from chitti_ai.datasets.text import DuplicateIndex, clean_text, text_hash


def discover_pdfs(root: Path) -> list[Path]:
    if not root.is_dir():
        raise ValueError("The PDF input must be an existing directory")
    return sorted(
        (
            path
            for path in root.rglob("*")
            if path.suffix.lower() == ".pdf"
            and path.is_file()
            and not path.is_symlink()
        ),
        key=lambda path: path.relative_to(root).as_posix(),
    )


def document_hash(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_metadata(path: Path | None) -> MetadataManifest:
    if path is None:
        return MetadataManifest()
    manifest = MetadataManifest.model_validate_json(path.read_text(encoding="utf-8"))
    for name in manifest.files:
        relative = PurePosixPath(name)
        if (
            relative.is_absolute()
            or ".." in relative.parts
            or "\\" in name
            or relative.as_posix() != name
            or relative.suffix.lower() != ".pdf"
        ):
            raise ValueError("Metadata keys must be normalized relative PDF paths")
    return manifest


def write_record(target: TextIO, record: PageRecord) -> None:
    target.write(record.model_dump_json() + "\n")


def _extract_document(
    path: Path,
    source_file: str,
    metadata: AcademicMetadata,
    target: TextIO,
    report: ProcessingReport,
    documents: DuplicateIndex,
    pages: DuplicateIndex,
) -> None:
    stats = report.statistics
    document = DocumentReport(source_file=source_file, metadata=metadata)
    report.documents.append(document)
    try:
        digest = document_hash(path)
        document.document_sha256 = digest
        document.duplicate_of = documents.register(digest, source_file)
        if document.duplicate_of is not None:
            stats.duplicate_documents += 1
        pdf = pymupdf.open(path)
    except Exception:
        stats.documents_failed += 1
        report.issues.append(
            ProcessingIssue(source_file=source_file, code="unreadable_pdf")
        )
        return

    with pdf:
        try:
            encrypted = pdf.needs_pass
            embedded = {} if encrypted else pdf.metadata or {}
            page_count = 0 if encrypted else len(pdf)
        except Exception:
            stats.documents_failed += 1
            report.issues.append(
                ProcessingIssue(source_file=source_file, code="unreadable_pdf")
            )
            return
        if encrypted:
            stats.documents_failed += 1
            report.issues.append(
                ProcessingIssue(source_file=source_file, code="encrypted_pdf")
            )
            return
        # Explicit manifest fields take precedence; never infer fields from filenames.
        metadata = metadata.model_copy(
            update={
                key: getattr(metadata, key)
                or clean_text(embedded.get(key, "") or "")
                or None
                for key in ("title", "subject")
            }
        )
        document.metadata = metadata
        document.page_count = page_count
        document.status = "processed"
        stats.documents_processed += 1
        stats.pages_total += page_count

        for page_index in range(page_count):
            number = page_index + 1
            identifier = hashlib.sha256(
                f"{source_file}\0{digest}\0{number}".encode()
            ).hexdigest()
            text = ""
            needs_ocr = False
            status = "ok"
            try:
                page = pdf.load_page(page_index)
                text = clean_text(page.get_text("text", sort=True))
                if not text:
                    # Raster scans and outlined text require OCR. A truly blank page
                    # has neither extractable text nor visible images/vector paths.
                    needs_ocr = bool(page.get_images() or page.get_drawings())
                    status = "needs_ocr" if needs_ocr else "empty"
            except Exception:
                status = "extraction_failed"
                document.status = "partial"
                stats.failed_pages += 1
                report.issues.append(
                    ProcessingIssue(
                        source_file=source_file,
                        page_number=number,
                        code="page_extraction_failed",
                    )
                )

            fingerprint = text_hash(text)
            duplicate = pages.register(fingerprint, identifier)
            record = PageRecord(
                id=identifier,
                document_sha256=digest,
                source_file=source_file,
                page_number=number,
                metadata=metadata,
                text=text,
                text_sha256=fingerprint,
                status=status,
                is_empty=not text,
                needs_ocr=needs_ocr,
                duplicate_document_of=document.duplicate_of,
                duplicate_page_of=duplicate,
            )
            # Output I/O errors must fail the run, not masquerade as corrupt input.
            write_record(target, record)
            stats.pages_written += 1
            stats.pages_with_text += bool(text)
            stats.empty_pages += status == "empty"
            stats.ocr_pages += needs_ocr
            stats.duplicate_pages += duplicate is not None
            stats.characters += len(text)
            document.needs_ocr |= needs_ocr


def _publish(temporary: Path, destination: Path, *, overwrite: bool) -> None:
    if overwrite:
        os.replace(temporary, destination)
    else:
        # A same-directory hard link atomically refuses an existing destination.
        os.link(temporary, destination)
        temporary.unlink()


def process_pdfs(
    input_dir: Path,
    output_file: Path,
    report_file: Path,
    *,
    metadata_file: Path | None = None,
    overwrite: bool = False,
) -> ProcessingReport:
    """Extract one page at a time; retain duplicates, empty pages, and OCR flags."""
    root = input_dir.resolve()
    output = output_file.resolve()
    report_path = report_file.resolve()
    if (
        output == report_path
        or output.suffix != ".jsonl"
        or report_path.suffix != ".json"
    ):
        raise ValueError("Use distinct .jsonl output and .json report paths")
    for destination in (output, report_path):
        if destination.is_relative_to(root):
            raise ValueError("Outputs must be outside the raw PDF input directory")
        if metadata_file is not None and destination == metadata_file.resolve():
            raise ValueError("Output paths must not overwrite the metadata manifest")
        if destination.exists() and not overwrite:
            raise FileExistsError(
                "Output exists; choose a new path or pass --overwrite"
            )
    files = discover_pdfs(root)
    manifest = load_metadata(metadata_file)
    names = {path.relative_to(root).as_posix() for path in files}
    report = ProcessingReport(unused_metadata=sorted(manifest.files.keys() - names))
    report.statistics.files_discovered = len(files)
    document_index, page_index = DuplicateIndex(), DuplicateIndex()
    temporary_paths: list[Path] = []
    try:
        output.parent.mkdir(parents=True, exist_ok=True)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=output.parent, suffix=".tmp", delete=False
        ) as target:
            temporary_output = Path(target.name)
            temporary_paths.append(temporary_output)
            for path in files:
                name = path.relative_to(root).as_posix()
                _extract_document(
                    path,
                    name,
                    manifest.files.get(name, AcademicMetadata()),
                    target,
                    report,
                    document_index,
                    page_index,
                )
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=report_path.parent,
            suffix=".tmp",
            delete=False,
        ) as target:
            temporary_report = Path(target.name)
            temporary_paths.append(temporary_report)
            json.dump(report.model_dump(), target, ensure_ascii=False, indent=2)
            target.write("\n")
        _publish(temporary_output, output, overwrite=overwrite)
        _publish(temporary_report, report_path, overwrite=overwrite)
    finally:
        for temporary in temporary_paths:
            temporary.unlink(missing_ok=True)
    return report
