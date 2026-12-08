import io

import docx
import pptx
import pymupdf
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph

from chitti_ai.core.errors import APIError, unprocessable
from chitti_ai.datasets.text import clean_text
from chitti_ai.documents.models import ExtractedDocument, ExtractedSegment, FileType
from chitti_ai.documents.validation import decode_text_bytes


def _extract_pdf(raw_bytes: bytes, mime_type: str) -> ExtractedDocument:
    try:
        pdf = pymupdf.open(stream=raw_bytes, filetype="pdf")
    except Exception:
        raise unprocessable(
            "corrupted_document",
            "The uploaded PDF appears corrupted or could not be opened.",
        ) from None

    with pdf:
        try:
            if pdf.needs_pass:
                raise unprocessable(
                    "encrypted_document",
                    "Encrypted or password-protected PDF documents are not supported.",
                )
            page_count = len(pdf)
            embedded = pdf.metadata or {}
        except APIError:
            raise
        except Exception:
            raise unprocessable(
                "corrupted_document",
                "The uploaded PDF metadata could not be read.",
            ) from None

        segments: list[ExtractedSegment] = []
        ocr_pages = 0
        for idx in range(page_count):
            page_num = idx + 1
            try:
                page = pdf.load_page(idx)
                text = clean_text(page.get_text("text", sort=True))
                if not text:
                    needs_ocr = bool(page.get_images() or page.get_drawings())
                    if needs_ocr:
                        ocr_pages += 1
                    continue
                segments.append(
                    ExtractedSegment(
                        locator_type="page",
                        locator_label=f"Page {page_num}",
                        page_number=page_num,
                        text=text,
                        needs_ocr=False,
                    )
                )
            except Exception:
                continue

        if not segments:
            if ocr_pages > 0:
                raise unprocessable(
                    "scanned_document",
                    "This PDF appears to be scanned or image-only without selectable "
                    "text. OCR is not enabled in this phase.",
                )
            raise unprocessable(
                "empty_document",
                "No extractable text was found in the uploaded PDF.",
            )

        title = clean_text(embedded.get("title", "") or "") or None
        return ExtractedDocument(
            file_type="pdf",
            mime_type=mime_type,
            page_count=page_count,
            segments=segments,
            title=title,
            ocr_pages=ocr_pages,
        )


def _table_to_text(table: Table) -> str:
    rows: list[str] = []
    for row in table.rows:
        cells = [clean_text(cell.text) for cell in row.cells]
        if any(cells):
            rows.append(" | ".join(cells))
    return "\n".join(rows)


def _extract_docx(raw_bytes: bytes, mime_type: str) -> ExtractedDocument:
    try:
        document = docx.Document(io.BytesIO(raw_bytes))
    except Exception:
        raise unprocessable(
            "corrupted_document",
            "The uploaded DOCX file appears corrupted or unreadable.",
        ) from None

    sections: list[tuple[str, list[str]]] = []
    current_label = "Section 1"
    current_lines: list[str] = []
    section_index = 1

    def flush_section() -> None:
        nonlocal current_lines
        joined = clean_text("\n\n".join(current_lines))
        if joined:
            sections.append((current_label, [joined]))
        current_lines = []

    for child in document.element.body.iterchildren():
        if isinstance(child, CT_P):
            para = Paragraph(child, document)
            text = clean_text(para.text)
            if not text:
                continue
            style_name = (para.style.name if para.style else "") or ""
            if style_name.lower().startswith("heading"):
                flush_section()
                section_index = len(sections) + 1
                heading_preview = text[:60].strip()
                current_label = (
                    f"Section {section_index}: {heading_preview}"
                    if heading_preview
                    else f"Section {section_index}"
                )
            else:
                # Split very long un-headed documents into logical sections
                if sum(len(line) for line in current_lines) >= 2400:
                    flush_section()
                    section_index = len(sections) + 1
                    current_label = f"Section {section_index}"
            current_lines.append(text)
        elif isinstance(child, CT_Tbl):
            table = Table(child, document)
            table_text = _table_to_text(table)
            if table_text:
                current_lines.append(table_text)

    flush_section()

    if not sections:
        raise unprocessable(
            "empty_document",
            "No extractable text was found in the uploaded DOCX document.",
        )

    segments = [
        ExtractedSegment(
            locator_type="section",
            locator_label=label,
            section_id=label,
            text=body[0],
        )
        for label, body in sections
    ]
    title = clean_text(document.core_properties.title or "") or None
    return ExtractedDocument(
        file_type="docx",
        mime_type=mime_type,
        page_count=len(segments),
        segments=segments,
        title=title,
    )


def _extract_pptx(raw_bytes: bytes, mime_type: str) -> ExtractedDocument:
    try:
        presentation = pptx.Presentation(io.BytesIO(raw_bytes))
    except Exception:
        raise unprocessable(
            "corrupted_document",
            "The uploaded PPTX presentation appears corrupted or unreadable.",
        ) from None

    slides = list(presentation.slides)
    segments: list[ExtractedSegment] = []

    for idx, slide in enumerate(slides, start=1):
        parts: list[str] = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                shape_text = clean_text(shape.text_frame.text)
                if shape_text:
                    parts.append(shape_text)
            if shape.has_table:
                rows: list[str] = []
                for row in shape.table.rows:
                    cells = [clean_text(cell.text) for cell in row.cells]
                    if any(cells):
                        rows.append(" | ".join(cells))
                if rows:
                    parts.append("\n".join(rows))

        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = clean_text(slide.notes_slide.notes_text_frame.text)
            if notes:
                parts.append(f"Speaker Notes: {notes}")

        combined = clean_text("\n\n".join(parts))
        if combined:
            segments.append(
                ExtractedSegment(
                    locator_type="slide",
                    locator_label=f"Slide {idx}",
                    slide_number=idx,
                    text=combined,
                )
            )

    if not segments:
        raise unprocessable(
            "empty_document",
            "No extractable text was found in the uploaded PPTX presentation.",
        )

    title = clean_text(presentation.core_properties.title or "") or None
    return ExtractedDocument(
        file_type="pptx",
        mime_type=mime_type,
        page_count=len(slides),
        segments=segments,
        title=title,
    )


def _extract_txt(raw_bytes: bytes, mime_type: str) -> ExtractedDocument:
    raw_text = decode_text_bytes(raw_bytes)
    normalized = clean_text(raw_text)
    if not normalized:
        raise unprocessable(
            "empty_document",
            "The uploaded text file is empty or contains only whitespace.",
        )

    paragraphs = [p.strip() for p in normalized.split("\n\n") if p.strip()]
    segments: list[ExtractedSegment] = []
    bucket: list[str] = []
    bucket_len = 0

    def flush() -> None:
        nonlocal bucket, bucket_len
        if not bucket:
            return
        sec_num = len(segments) + 1
        label = f"Section {sec_num}"
        segments.append(
            ExtractedSegment(
                locator_type="section",
                locator_label=label,
                section_id=label,
                text="\n\n".join(bucket),
            )
        )
        bucket = []
        bucket_len = 0

    for para in paragraphs:
        if bucket and bucket_len + len(para) > 2000:
            flush()
        bucket.append(para)
        bucket_len += len(para)
    flush()

    return ExtractedDocument(
        file_type="txt",
        mime_type=mime_type,
        page_count=len(segments),
        segments=segments,
    )


def extract_document(
    raw_bytes: bytes, file_type: FileType, mime_type: str
) -> ExtractedDocument:
    if file_type == "pdf":
        return _extract_pdf(raw_bytes, mime_type)
    if file_type == "docx":
        return _extract_docx(raw_bytes, mime_type)
    if file_type == "pptx":
        return _extract_pptx(raw_bytes, mime_type)
    if file_type == "txt":
        return _extract_txt(raw_bytes, mime_type)
    raise unprocessable("unsupported_file_type", "Unsupported document format.")
