import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from chitti_ai.schemas.documents import Citation

Message = Annotated[
    str,
    StringConstraints(
        strict=True, strip_whitespace=True, min_length=1, max_length=4000
    ),
]
HistoryContent = Annotated[
    str,
    StringConstraints(
        strict=True, strip_whitespace=True, min_length=1, max_length=2000
    ),
]
Count = Annotated[int, Field(strict=True, ge=0)]
_SAFE_ID = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


class HistoryTurn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Literal["user", "assistant"]
    content: HistoryContent


class LibraryContext(BaseModel):
    model_config = ConfigDict(extra="forbid")
    regulation: str | None = Field(default=None, max_length=64)
    university: str | None = Field(default=None, max_length=128)
    branch: str | None = Field(default=None, max_length=128)
    year: str | None = Field(default=None, max_length=64)
    semester: str | None = Field(default=None, max_length=64)
    subject: str | None = Field(default=None, max_length=200)
    unit: str | None = Field(default=None, max_length=200)


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: Message
    mode: Literal["general", "documents", "library"] | None = None
    document_ids: list[str] = Field(default_factory=list, max_length=5)
    conversation_id: str | None = Field(default=None, max_length=128)
    history: list[HistoryTurn] = Field(default_factory=list, max_length=12)
    library_context: LibraryContext | None = None

    @field_validator("document_ids")
    @classmethod
    def validate_document_ids(cls, value: list[str]) -> list[str]:
        unique: list[str] = []
        seen: set[str] = set()
        for raw in value:
            if not isinstance(raw, str) or not _SAFE_ID.match(raw):
                raise ValueError("Invalid document identifier")
            if raw not in seen:
                seen.add(raw)
                unique.append(raw)
        return unique

    @field_validator("conversation_id")
    @classmethod
    def validate_conversation_id(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned or not _SAFE_ID.match(cleaned):
            raise ValueError("Invalid conversation identifier")
        return cleaned

    def resolved_mode(self) -> Literal["general", "documents", "library"]:
        if self.mode is not None:
            return self.mode
        if self.document_ids:
            return "documents"
        return "general"


class TokenStatistics(BaseModel):
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None
    total_duration_ns: int | None = None
    load_duration_ns: int | None = None
    prompt_eval_duration_ns: int | None = None
    eval_duration_ns: int | None = None


class ChatResponse(BaseModel):
    answer: str
    model: str
    statistics: TokenStatistics
    duration_ms: float
    done_reason: str | None = None
    mode: Literal["general", "documents", "library"] = "general"
    citations: list[Citation] = Field(default_factory=list)


class OllamaMessage(BaseModel):
    model_config = ConfigDict(strict=True)
    role: Literal["assistant"]
    content: str


class OllamaFrame(BaseModel):
    """Ignore compatible future upstream fields, but validate what we return."""

    model_config = ConfigDict(strict=True)
    model: str = Field(min_length=1)
    message: OllamaMessage
    done: bool
    done_reason: str | None = None
    prompt_eval_count: Count | None = None
    eval_count: Count | None = None
    total_duration: Count | None = None
    load_duration: Count | None = None
    prompt_eval_duration: Count | None = None
    eval_duration: Count | None = None

    def statistics(self) -> TokenStatistics:
        total = None
        if self.prompt_eval_count is not None and self.eval_count is not None:
            total = self.prompt_eval_count + self.eval_count
        return TokenStatistics(
            prompt_tokens=self.prompt_eval_count,
            completion_tokens=self.eval_count,
            total_tokens=total,
            total_duration_ns=self.total_duration,
            load_duration_ns=self.load_duration,
            prompt_eval_duration_ns=self.prompt_eval_duration,
            eval_duration_ns=self.eval_duration,
        )
