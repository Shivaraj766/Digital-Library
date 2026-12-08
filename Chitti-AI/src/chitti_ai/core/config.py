from ipaddress import ip_address
from pathlib import Path
from typing import Literal

from pydantic import AliasChoices, AnyHttpUrl, Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        frozen=True,
        populate_by_name=True,
        hide_input_in_errors=True,
    )

    app_env: Literal["development", "test", "production"] = "development"
    app_host: str = "127.0.0.1"
    app_port: int = Field(default=8000, ge=1, le=65535)
    ollama_base_url: AnyHttpUrl = AnyHttpUrl("http://127.0.0.1:11434")
    ollama_model: str = Field(default="chitti:v0.1", min_length=1, max_length=200)
    ollama_timeout: float = Field(default=120, gt=0, le=600, allow_inf_nan=False)
    max_concurrent_requests: int = Field(default=1, ge=1, le=4)
    max_new_tokens: int = Field(default=512, ge=1, le=8192)
    context_length: int = Field(default=2048, ge=256, le=32768)
    temperature: float = Field(default=0.3, ge=0, le=2, allow_inf_nan=False)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # Phase 2: Document Intelligence & RAG
    embed_model: str = Field(default="all-minilm:22m", min_length=1, max_length=200)
    embed_timeout: float = Field(default=60, gt=0, le=300, allow_inf_nan=False)
    embed_batch_size: int = Field(default=8, ge=1, le=64)
    embed_max_tokens: int = Field(default=256, ge=64, le=8192)
    expected_embed_dimension: int | None = Field(default=None, ge=1, le=4096)

    max_upload_bytes: int = Field(
        default=10 * 1024 * 1024, ge=1024, le=50 * 1024 * 1024
    )
    max_documents_per_conversation: int = Field(default=5, ge=1, le=20)
    chunk_min_tokens: int = Field(default=180, ge=30, le=512)
    chunk_max_tokens: int = Field(default=220, ge=50, le=512)
    chunk_overlap_tokens: int = Field(default=30, ge=0, le=128)

    data_dir: Path = Field(default=Path("data/user_documents"))
    database_path: Path | None = None
    storage_backend: Literal["auto", "sqlite", "supabase"] = "auto"

    supabase_url: AnyHttpUrl | None = Field(
        default=None,
        validation_alias=AliasChoices("SUPABASE_URL", "NEXT_PUBLIC_SUPABASE_URL"),
    )
    supabase_publishable_key: str | None = Field(
        default=None,
        repr=False,
        validation_alias=AliasChoices(
            "SUPABASE_PUBLISHABLE_KEY", "NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY"
        ),
    )
    supabase_service_role_key: str | None = Field(default=None, repr=False)
    supabase_jwt_secret: str | None = Field(default=None, repr=False)
    supabase_storage_bucket: str = Field(
        default="user-documents", min_length=1, max_length=128
    )

    backend_shared_secret: str | None = Field(default=None, repr=False)
    local_auth_secret: str | None = Field(default=None, repr=False)
    syllabus_data_path: Path | None = None

    @field_validator("data_dir", "database_path", "syllabus_data_path")
    @classmethod
    def project_relative_path(cls, value: Path | None) -> Path | None:
        if value is not None and not value.is_absolute():
            return (PROJECT_ROOT / value).resolve()
        return value

    @field_validator(
        "backend_shared_secret",
        "local_auth_secret",
        "supabase_jwt_secret",
        mode="before",
    )
    @classmethod
    def validate_auth_secret(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        if (
            not isinstance(value, str)
            or len(value) < 32
            or any(not 33 <= ord(char) <= 126 for char in value)
        ):
            raise ValueError(
                "Authentication secrets must have at least 32 printable ASCII "
                "characters without whitespace"
            )
        return value

    @field_validator(
        "supabase_url",
        "supabase_publishable_key",
        "supabase_service_role_key",
        mode="before",
    )
    @classmethod
    def optional_supabase_value(cls, value):
        return value.strip() or None if isinstance(value, str) else value

    @field_validator("app_host")
    @classmethod
    def loopback_bind(cls, value: str) -> str:
        if value == "localhost":
            return value
        if not ip_address(value).is_loopback:
            raise ValueError("APP_HOST must be a loopback address")
        return value

    @field_validator("ollama_base_url")
    @classmethod
    def local_ollama(cls, value: AnyHttpUrl) -> AnyHttpUrl:
        host = (value.host or "").strip("[]")
        if host != "localhost" and not ip_address(host).is_loopback:
            raise ValueError("Phase 1 requires a local Ollama server")
        if (
            value.username
            or value.password
            or value.query
            or value.fragment
            or value.path not in (None, "", "/")
        ):
            raise ValueError("OLLAMA_BASE_URL must be an origin without credentials")
        return value

    @field_validator("supabase_url")
    @classmethod
    def clean_supabase_url(cls, value: AnyHttpUrl | None) -> AnyHttpUrl | None:
        if value is None:
            return None
        if (
            value.username
            or value.password
            or value.query
            or value.fragment
            or value.path not in (None, "", "/")
        ):
            raise ValueError("SUPABASE_URL must be an origin without credentials")
        return value

    @field_validator("ollama_model", "embed_model")
    @classmethod
    def model_identifier(cls, value: str) -> str:
        if value != value.strip() or any(char.isspace() for char in value):
            raise ValueError("Model identifiers must be nonblank without whitespace")
        return value

    @model_validator(mode="after")
    def validate_budgets(self) -> "Settings":
        if self.supabase_publishable_key and not self.supabase_url:
            raise ValueError("SUPABASE_URL is required for Supabase authentication")
        if self.supabase_jwt_secret and not self.supabase_url:
            raise ValueError("SUPABASE_URL is required to validate the JWT issuer")
        if self.local_auth_secret and self.app_env == "production":
            raise ValueError("LOCAL_AUTH_SECRET is restricted to development and tests")
        if self.max_new_tokens >= self.context_length:
            raise ValueError("MAX_NEW_TOKENS must be smaller than CONTEXT_LENGTH")
        if self.chunk_max_tokens < self.chunk_min_tokens:
            raise ValueError("CHUNK_MAX_TOKENS must be >= CHUNK_MIN_TOKENS")
        if self.chunk_overlap_tokens >= self.chunk_min_tokens:
            raise ValueError("CHUNK_OVERLAP_TOKENS must be < CHUNK_MIN_TOKENS")
        if self.chunk_max_tokens > self.embed_max_tokens:
            raise ValueError("CHUNK_MAX_TOKENS must fit within EMBED_MAX_TOKENS")
        return self

    def resolved_database_path(self) -> Path:
        return self.database_path or (self.data_dir / "chitti_rag.sqlite3")

    def uses_supabase_storage(self) -> bool:
        if self.storage_backend == "sqlite":
            return False
        if self.storage_backend == "supabase":
            return bool(self.supabase_url and self.supabase_service_role_key)
        return bool(self.supabase_url and self.supabase_service_role_key)
