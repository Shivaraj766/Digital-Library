from dataclasses import dataclass, field
from typing import Literal

LocatorType = Literal["page", "slide", "section"]
FileType = Literal["pdf", "docx", "txt", "pptx"]
DocumentStatus = Literal[
    "uploaded",
    "extracting",
    "chunking",
    "embedding",
    "indexing",
    "ready",
    "failed",
]


@dataclass(frozen=True, slots=True)
class ExtractedSegment:
    locator_type: LocatorType
    locator_label: str
    text: str
    page_number: int | None = None
    slide_number: int | None = None
    section_id: str | None = None
    needs_ocr: bool = False


@dataclass(frozen=True, slots=True)
class ExtractedDocument:
    file_type: FileType
    mime_type: str
    page_count: int
    segments: list[ExtractedSegment]
    title: str | None = None
    ocr_pages: int = 0


@dataclass(frozen=True, slots=True)
class ChunkDraft:
    chunk_index: int
    locator_type: LocatorType
    locator_label: str
    content: str
    content_sha256: str
    token_count: int
    page_number: int | None = None
    slide_number: int | None = None
    section_id: str | None = None


@dataclass(slots=True)
class DocumentRecord:
    id: str
    user_id: str
    filename: str
    storage_path: str
    file_type: FileType
    mime_type: str
    file_size_bytes: int
    document_sha256: str
    status: DocumentStatus
    progress_percent: int
    stage: str
    page_count: int
    chunk_count: int
    created_at: str
    updated_at: str
    duplicate_of: str | None = None
    embed_model: str | None = None
    embed_dimension: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    indexed_at: str | None = None
    is_duplicate: bool = False


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    chunk_id: str
    document_id: str
    document_name: str
    chunk_index: int
    locator_type: LocatorType
    locator_label: str
    content: str
    token_count: int
    page_number: int | None = None
    slide_number: int | None = None
    section_id: str | None = None
    semantic_score: float = 0.0
    keyword_score: float = 0.0
    score: float = 0.0
    metadata: dict[str, str | int | None] = field(default_factory=dict)
