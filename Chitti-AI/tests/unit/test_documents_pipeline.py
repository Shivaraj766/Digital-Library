import io
import zipfile

import docx
import pptx
import pymupdf
import pytest

from chitti_ai.core.errors import APIError
from chitti_ai.documents.chunker import chunk_segments, estimate_tokens
from chitti_ai.documents.extractor import extract_document
from chitti_ai.documents.validation import sanitize_filename, validate_upload


def make_pdf_bytes(pages: list[str], *, password: str | None = None) -> bytes:
    doc = pymupdf.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_textbox(pymupdf.Rect(50, 50, 540, 780), text)
    buf = io.BytesIO()
    if password:
        doc.save(
            buf,
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            user_pw=password,
            owner_pw=password,
        )
    else:
        doc.save(buf)
    doc.close()
    return buf.getvalue()


def make_scanned_pdf_bytes() -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    # Vector drawing with zero text simulates a scanned/outlined page needing OCR.
    page.draw_rect(pymupdf.Rect(50, 50, 200, 200), color=(0, 0, 0))
    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()


def make_docx_bytes(sections: list[tuple[str, str]]) -> bytes:
    document = docx.Document()
    for heading, body in sections:
        document.add_heading(heading, level=1)
        document.add_paragraph(body)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


def make_pptx_bytes(slides: list[tuple[str, str]]) -> bytes:
    prs = pptx.Presentation()
    layout = prs.slide_layouts[1]
    for title, body in slides:
        slide = prs.slides.add_slide(layout)
        slide.shapes.title.text = title
        slide.placeholders[1].text = body
    buf = io.BytesIO()
    prs.save(buf)
    return buf.getvalue()


def test_sanitize_filename_strips_paths_and_control_chars():
    assert sanitize_filename("../../etc/passwd.pdf") == "passwd.pdf"
    assert sanitize_filename("C:\\Users\\test\\notes\x00.docx") == "notes.docx"
    assert sanitize_filename("...", ".txt") == "document.txt"


def test_validate_upload_rejects_oversized_empty_and_unsupported():
    with pytest.raises(APIError) as empty_err:
        validate_upload(b"", "notes.txt", max_bytes=1024)
    assert empty_err.value.code == "empty_file"

    with pytest.raises(APIError) as big_err:
        validate_upload(b"a" * 2000, "notes.txt", max_bytes=1024)
    assert big_err.value.status_code == 413
    assert big_err.value.code == "file_too_large"

    with pytest.raises(APIError) as ext_err:
        validate_upload(b"#!/bin/sh", "script.sh", max_bytes=1024)
    assert ext_err.value.status_code == 415
    assert ext_err.value.code == "unsupported_file_type"


def test_validate_upload_flags_corrupted_and_encrypted_files():
    with pytest.raises(APIError) as bad_pdf:
        validate_upload(b"NOT A PDF", "bad.pdf", max_bytes=1024)
    assert bad_pdf.value.code == "corrupted_document"

    # Spoofed extension on a plain zip without word/document.xml
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w") as zf:
        zf.writestr("hello.txt", "world")
    with pytest.raises(APIError) as bad_docx:
        validate_upload(zip_buf.getvalue(), "fake.docx", max_bytes=1024 * 1024)
    assert bad_docx.value.code == "corrupted_document"

    # Encrypted OOXML container magic header
    with pytest.raises(APIError) as enc_docx:
        validate_upload(
            b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 64,
            "locked.docx",
            max_bytes=1024 * 1024,
        )
    assert enc_docx.value.code == "encrypted_document"


def test_extract_pdf_pages_encrypted_and_scanned():
    pdf_bytes = make_pdf_bytes(["Page one discusses arrays.", "Page two covers trees."])
    ftype, mime, _ = validate_upload(pdf_bytes, "ds.pdf", max_bytes=1024 * 1024)
    extracted = extract_document(pdf_bytes, ftype, mime)
    assert extracted.page_count == 2
    assert [seg.page_number for seg in extracted.segments] == [1, 2]
    assert [seg.locator_label for seg in extracted.segments] == ["Page 1", "Page 2"]

    enc_bytes = make_pdf_bytes(["Secret"], password="123")
    with pytest.raises(APIError) as enc_err:
        extract_document(enc_bytes, "pdf", "application/pdf")
    assert enc_err.value.code == "encrypted_document"

    scanned_bytes = make_scanned_pdf_bytes()
    with pytest.raises(APIError) as scan_err:
        extract_document(scanned_bytes, "pdf", "application/pdf")
    assert scan_err.value.code == "scanned_document"


def test_extract_docx_pptx_and_txt_provenance():
    docx_bytes = make_docx_bytes(
        [
            ("Introduction", "Operating systems manage hardware resources."),
            ("Scheduling", "Round-robin scheduling uses a fixed time quantum."),
        ]
    )
    ftype, mime, _ = validate_upload(docx_bytes, "os.docx", max_bytes=1024 * 1024)
    doc_out = extract_document(docx_bytes, ftype, mime)
    assert len(doc_out.segments) == 2
    assert doc_out.segments[0].locator_type == "section"
    assert "Introduction" in (doc_out.segments[0].section_id or "")

    pptx_bytes = make_pptx_bytes(
        [
            ("Binary Search", "Binary search runs in O(log n) time."),
            ("Merge Sort", "Merge sort divides arrays recursively."),
        ]
    )
    ftype, mime, _ = validate_upload(pptx_bytes, "algo.pptx", max_bytes=1024 * 1024)
    ppt_out = extract_document(pptx_bytes, ftype, mime)
    assert ppt_out.page_count == 2
    assert [seg.slide_number for seg in ppt_out.segments] == [1, 2]
    assert ppt_out.segments[1].locator_label == "Slide 2"

    txt_bytes = b"First paragraph about graphs.\n\nSecond paragraph about Dijkstra."
    ftype, mime, _ = validate_upload(txt_bytes, "graphs.txt", max_bytes=1024 * 1024)
    txt_out = extract_document(txt_bytes, ftype, mime)
    assert txt_out.segments[0].locator_type == "section"
    assert txt_out.segments[0].section_id == "Section 1"


def test_chunker_bounds_tokens_and_preserves_overlap():
    long_sentence = (
        "Binary search halves the sorted search interval at every comparison step. "
    )
    pdf_bytes = make_pdf_bytes([long_sentence * 45])
    extracted = extract_document(pdf_bytes, "pdf", "application/pdf")
    chunks = chunk_segments(
        extracted.segments, min_tokens=180, max_tokens=220, overlap_tokens=30
    )
    assert len(chunks) >= 2
    for chunk in chunks:
        assert 1 <= chunk.token_count <= 220
        assert chunk.page_number == 1
        assert chunk.locator_label == "Page 1"
        assert estimate_tokens(chunk.content) <= 220
