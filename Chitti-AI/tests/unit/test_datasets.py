import hashlib
import io
import json
import shutil

import pymupdf
import pytest

from chitti_ai.datasets import pipeline
from chitti_ai.datasets.models import AcademicMetadata, PageRecord
from chitti_ai.datasets.pipeline import (
    discover_pdfs,
    document_hash,
    load_metadata,
    process_pdfs,
    write_record,
)
from chitti_ai.datasets.text import DuplicateIndex, clean_text, text_hash

SYNTHETIC = "SYNTHETIC TEST FIXTURE - sample text, not academic material."


@pytest.fixture
def pdf_factory(tmp_path):
    root = tmp_path / "raw"
    root.mkdir()

    def create(name, texts=(SYNTHETIC,), metadata=None):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with pymupdf.open() as doc:
            for text in texts:
                page = doc.new_page()
                if text:
                    page.insert_text((72, 72), text)
            if metadata:
                doc.set_metadata(metadata)
            doc.save(path)
        return path

    return root, create


def run_pipeline(tmp_path, root, **kwargs):
    output = tmp_path / "processed" / "pages.jsonl"
    report_path = tmp_path / "manifests" / "report.json"
    report = process_pdfs(root, output, report_path, **kwargs)
    records = [
        PageRecord.model_validate_json(line) for line in output.read_text().splitlines()
    ]
    assert json.loads(report_path.read_text()) == report.model_dump()
    return report, records


def test_clean_text_preserves_academic_symbols():
    assert (
        clean_text("  cafe\u0301  x²\t +  y₂\r\n\x00\r\n\r\n a-b  ")
        == "café x² + y₂\n\na-b"
    )
    assert clean_text("multi-\nline") == "multi-\nline"
    assert clean_text(" \t\n\x00") == ""


def test_duplicate_detection_is_normalized_exact_and_ignores_empty():
    index = DuplicateIndex()
    assert index.register(text_hash(clean_text("A  B")), "first") is None
    assert index.register(text_hash(clean_text(" A\tB ")), "second") == "first"
    assert index.register(text_hash("a B"), "case") is None
    assert index.register(text_hash(""), "blank-one") is None
    assert index.register(text_hash(""), "blank-two") is None


def test_discovery_hash_extraction_and_metadata(tmp_path, pdf_factory):
    root, create = pdf_factory
    pdf = create(
        "nested/sample.PDF",
        (SYNTHETIC, ""),
        {"title": "SYNTHETIC title", "subject": "SYNTHETIC subject"},
    )
    (root / "ignored.txt").write_text("not a PDF")
    (root / "link.pdf").symlink_to(pdf)
    assert discover_pdfs(root) == [pdf]
    assert document_hash(pdf) == hashlib.sha256(pdf.read_bytes()).hexdigest()
    report, records = run_pipeline(tmp_path, root)
    assert report.statistics.files_discovered == 1
    assert report.statistics.pages_written == 2
    assert report.statistics.pages_with_text == 1
    assert report.statistics.empty_pages == 1
    assert records[0].text == SYNTHETIC
    assert records[0].source_file == "nested/sample.PDF"
    assert records[0].page_number == 1
    assert records[0].metadata.title == "SYNTHETIC title"
    assert records[0].metadata.subject == "SYNTHETIC subject"
    assert records[0].metadata.branch is None
    assert records[0].metadata.license is None
    assert records[1].status == "empty"
    assert records[1].needs_ocr is False
    assert records[1].text_sha256 is None


def test_explicit_metadata_overrides_embedded_and_reports_unused(tmp_path, pdf_factory):
    root, create = pdf_factory
    create("test.pdf", metadata={"title": "SYNTHETIC embedded title"})
    manifest = tmp_path / "metadata.json"
    metadata = {
        "title": "SYNTHETIC manifest title",
        "subject": "SYNTHETIC subject",
        "branch": "SYNTHETIC branch",
        "regulation": "SYNTHETIC regulation",
        "academic_year": "SYNTHETIC year",
        "semester": "SYNTHETIC semester",
        "unit": "SYNTHETIC unit",
        "source": "Generated test fixture",
        "source_url": "https://example.invalid/synthetic",
        "license": "Synthetic test fixture only",
        "license_url": None,
        "permission_notes": "Generated only for automated tests",
    }
    manifest.write_text(
        json.dumps({"files": {"test.pdf": metadata, "missing.pdf": {}}})
    )
    report, records = run_pipeline(tmp_path, root, metadata_file=manifest)
    assert records[0].metadata.model_dump() == metadata
    assert report.unused_metadata == ["missing.pdf"]


def test_duplicate_documents_and_pages_preserve_provenance(tmp_path, pdf_factory):
    root, create = pdf_factory
    first = create("a.pdf", (SYNTHETIC, SYNTHETIC))
    shutil.copyfile(first, root / "b.pdf")
    report, records = run_pipeline(tmp_path, root)
    assert len(records) == 4
    assert len({record.id for record in records}) == 4
    assert report.statistics.duplicate_documents == 1
    assert report.statistics.duplicate_pages == 3
    assert records[2].duplicate_document_of == "a.pdf"
    assert all(record.duplicate_page_of == records[0].id for record in records[1:])


def test_scanned_and_vector_only_pages_are_flagged(tmp_path, pdf_factory):
    root, _ = pdf_factory
    with pymupdf.open() as doc:
        doc.set_metadata({"title": "SYNTHETIC OCR detection fixture"})
        page = doc.new_page()
        pixmap = pymupdf.Pixmap(pymupdf.csRGB, (0, 0, 20, 20), 0)
        pixmap.clear_with(0)
        page.insert_image(pymupdf.Rect(72, 72, 200, 200), pixmap=pixmap)
        doc.new_page().draw_rect(pymupdf.Rect(72, 72, 200, 200))
        doc.save(root / "scan.pdf")
    report, records = run_pipeline(tmp_path, root)
    assert report.statistics.ocr_pages == 2
    assert report.statistics.empty_pages == 0
    assert report.documents[0].needs_ocr
    assert all(record.status == "needs_ocr" for record in records)


def test_corrupt_and_encrypted_files_do_not_stop_valid_documents(tmp_path, pdf_factory):
    root, create = pdf_factory
    create("good.pdf")
    (root / "corrupt.pdf").write_bytes(b"SYNTHETIC corrupt PDF fixture")
    with pymupdf.open() as doc:
        doc.new_page().insert_text((72, 72), SYNTHETIC)
        doc.save(
            root / "encrypted.pdf",
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw="synthetic-owner",
            user_pw="synthetic-user",
        )
    report, records = run_pipeline(tmp_path, root)
    assert report.statistics.documents_processed == 1
    assert report.statistics.documents_failed == 2
    assert {issue.code for issue in report.issues} == {
        "encrypted_pdf",
        "unreadable_pdf",
    }
    assert len(records) == 1


def test_page_failure_retains_record_and_continues(tmp_path, pdf_factory, monkeypatch):
    root, create = pdf_factory
    create("partial.pdf", (SYNTHETIC, SYNTHETIC))
    original = pymupdf.Page.get_text

    def extract(page, *args, **kwargs):
        if page.number == 0:
            raise RuntimeError("SYNTHETIC extraction failure")
        return original(page, *args, **kwargs)

    monkeypatch.setattr(pymupdf.Page, "get_text", extract)
    report, records = run_pipeline(tmp_path, root)
    assert report.statistics.failed_pages == 1
    assert report.documents[0].status == "partial"
    assert records[0].status == "extraction_failed"
    assert records[1].text == SYNTHETIC


def test_serialization_roundtrips_unicode_and_newlines():
    record = PageRecord(
        id="synthetic-id",
        document_sha256="synthetic-hash",
        source_file="fixture.pdf",
        page_number=1,
        metadata=AcademicMetadata(),
        text="SYNTHETIC café\nx²",
        text_sha256=None,
        status="ok",
        is_empty=False,
        needs_ocr=False,
    )
    output = io.StringIO()
    write_record(output, record)
    assert len(output.getvalue().splitlines()) == 1
    assert PageRecord.model_validate_json(output.getvalue()) == record


def test_empty_corpus_produces_empty_dataset_and_report(tmp_path, pdf_factory):
    root, _ = pdf_factory
    report, records = run_pipeline(tmp_path, root)
    assert records == []
    assert report.statistics.files_discovered == 0


def test_existing_outputs_require_explicit_overwrite(tmp_path, pdf_factory):
    root, create = pdf_factory
    create("test.pdf")
    run_pipeline(tmp_path, root)
    with pytest.raises(FileExistsError):
        run_pipeline(tmp_path, root)
    report, records = run_pipeline(tmp_path, root, overwrite=True)
    assert len(records) == report.statistics.pages_written == 1


def test_output_failure_preserves_existing_files(tmp_path, pdf_factory, monkeypatch):
    root, create = pdf_factory
    create("test.pdf")
    output, report = tmp_path / "pages.jsonl", tmp_path / "report.json"
    output.write_text("original dataset")
    report.write_text("original report")

    def fail(*args):
        raise OSError("SYNTHETIC disk write failure")

    monkeypatch.setattr(pipeline, "write_record", fail)
    with pytest.raises(OSError):
        process_pdfs(root, output, report, overwrite=True)
    assert output.read_text() == "original dataset"
    assert report.read_text() == "original report"
    assert not list(tmp_path.glob("*.tmp"))


@pytest.mark.parametrize(
    "key", ["../outside.pdf", "/absolute.pdf", "folder\\a.pdf", "./a.pdf", "a.txt"]
)
def test_invalid_manifest_paths(tmp_path, key):
    path = tmp_path / "metadata.json"
    path.write_text(json.dumps({"files": {key: {}}}))
    with pytest.raises(ValueError):
        load_metadata(path)


def test_rejects_output_in_raw_or_metadata_collision(tmp_path, pdf_factory):
    root, _ = pdf_factory
    with pytest.raises(ValueError, match="outside"):
        process_pdfs(root, root / "pages.jsonl", tmp_path / "report.json")
    manifest = tmp_path / "metadata.json"
    manifest.write_text('{"files": {}}')
    with pytest.raises(ValueError, match="metadata"):
        process_pdfs(
            root,
            tmp_path / "pages.jsonl",
            manifest,
            metadata_file=manifest,
            overwrite=True,
        )
