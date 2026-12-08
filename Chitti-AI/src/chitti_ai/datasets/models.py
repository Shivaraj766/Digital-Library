from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AcademicMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)

    title: str | None = None
    subject: str | None = None
    branch: str | None = None
    regulation: str | None = None
    academic_year: str | None = None
    semester: str | None = None
    unit: str | None = None
    source: str | None = None
    source_url: str | None = None
    license: str | None = None
    license_url: str | None = None
    permission_notes: str | None = None


class MetadataManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    files: dict[str, AcademicMetadata] = Field(default_factory=dict)


class PageRecord(BaseModel):
    schema_version: Literal[1] = 1
    id: str
    document_sha256: str
    source_file: str
    page_number: int = Field(ge=1)
    metadata: AcademicMetadata
    text: str
    text_sha256: str | None
    status: Literal["ok", "empty", "needs_ocr", "extraction_failed"]
    is_empty: bool
    needs_ocr: bool
    duplicate_document_of: str | None = None
    duplicate_page_of: str | None = None


class ProcessingIssue(BaseModel):
    source_file: str
    code: str
    page_number: int | None = None


class DocumentReport(BaseModel):
    source_file: str
    document_sha256: str | None = None
    page_count: int = 0
    status: Literal["processed", "partial", "error"] = "error"
    needs_ocr: bool = False
    duplicate_of: str | None = None
    metadata: AcademicMetadata


class DatasetStatistics(BaseModel):
    files_discovered: int = 0
    documents_processed: int = 0
    documents_failed: int = 0
    duplicate_documents: int = 0
    pages_total: int = 0
    pages_written: int = 0
    pages_with_text: int = 0
    empty_pages: int = 0
    ocr_pages: int = 0
    failed_pages: int = 0
    duplicate_pages: int = 0
    characters: int = 0


class ProcessingReport(BaseModel):
    schema_version: Literal[1] = 1
    statistics: DatasetStatistics = Field(default_factory=DatasetStatistics)
    documents: list[DocumentReport] = Field(default_factory=list)
    issues: list[ProcessingIssue] = Field(default_factory=list)
    unused_metadata: list[str] = Field(default_factory=list)
