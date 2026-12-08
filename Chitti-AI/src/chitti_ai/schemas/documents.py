from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from chitti_ai.documents.models import (
    DocumentRecord,
    DocumentStatus,
    FileType,
    LocatorType,
)

SearchQuery = Annotated[
    str,
    StringConstraints(
        strict=True, strip_whitespace=True, min_length=1, max_length=1000
    ),
]


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: FileType
    mime_type: str
    file_size_bytes: int
    document_sha256: str
    duplicate_of: str | None = None
    is_duplicate: bool = False
    status: DocumentStatus
    progress_percent: int
    stage: str
    page_count: int
    chunk_count: int
    embed_model: str | None = None
    embed_dimension: int | None = None
    error_code: str | None = None
    error_message: str | None = None
    created_at: str
    updated_at: str
    indexed_at: str | None = None

    @classmethod
    def from_record(cls, record: DocumentRecord) -> "DocumentResponse":
        return cls(
            id=record.id,
            filename=record.filename,
            file_type=record.file_type,
            mime_type=record.mime_type,
            file_size_bytes=record.file_size_bytes,
            document_sha256=record.document_sha256,
            duplicate_of=record.duplicate_of,
            is_duplicate=record.is_duplicate,
            status=record.status,
            progress_percent=record.progress_percent,
            stage=record.stage,
            page_count=record.page_count,
            chunk_count=record.chunk_count,
            embed_model=record.embed_model,
            embed_dimension=record.embed_dimension,
            error_code=record.error_code,
            error_message=record.error_message,
            created_at=record.created_at,
            updated_at=record.updated_at,
            indexed_at=record.indexed_at,
        )


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]
    max_upload_bytes: int
    max_documents_per_conversation: int


class DocumentDeleteResponse(BaseModel):
    deleted: bool
    id: str


class DocumentSearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query: SearchQuery
    document_ids: list[str] = Field(default_factory=list, max_length=20)
    limit: int = Field(default=6, ge=1, le=20)


class DocumentSearchResult(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    chunk_index: int
    locator_type: LocatorType
    page_number: int | None = None
    slide_number: int | None = None
    section_id: str | None = None
    locator_label: str
    excerpt: str
    token_count: int
    semantic_score: float
    keyword_score: float
    score: float


class DocumentSearchResponse(BaseModel):
    query: str
    results: list[DocumentSearchResult]


class Citation(BaseModel):
    chunk_id: str
    document_id: str
    document_name: str
    locator_type: Literal["page", "slide", "section"]
    page_number: int | None = None
    slide_number: int | None = None
    section_id: str | None = None
    locator_label: str
    excerpt: str
    score: float | None = None
