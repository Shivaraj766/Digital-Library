import asyncio
import json
import math
import re
import sqlite3
import threading
from array import array
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Protocol

import httpx

from chitti_ai.core.config import Settings
from chitti_ai.core.errors import APIError, not_found
from chitti_ai.documents.models import (
    ChunkDraft,
    DocumentRecord,
    DocumentStatus,
    RetrievedChunk,
)

_STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "has",
        "have",
        "how",
        "in",
        "is",
        "it",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "will",
        "with",
    }
)
_WORD_RE = re.compile(r"[a-z0-9]{2,}")


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _extract_query_terms(query: str) -> list[str]:
    raw_terms = _WORD_RE.findall(query.lower())
    filtered = [term for term in raw_terms if term not in _STOPWORDS]
    deduped = list(dict.fromkeys(filtered or raw_terms))
    return deduped


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    dot = 0.0
    norm_a = 0.0
    norm_b = 0.0
    for x, y in zip(a, b, strict=True):
        dot += x * y
        norm_a += x * x
        norm_b += y * y
    if norm_a <= 0.0 or norm_b <= 0.0:
        return 0.0
    return max(0.0, min(1.0, dot / (math.sqrt(norm_a) * math.sqrt(norm_b))))


def _keyword_score(content: str, query: str, terms: list[str]) -> float:
    if not terms:
        return 0.0
    lowered = content.lower()
    content_words = set(_WORD_RE.findall(lowered))
    hits = sum(1 for term in terms if term in content_words or term in lowered)
    coverage = hits / len(terms)
    phrase = " ".join(_WORD_RE.findall(query.lower()))
    phrase_bonus = 0.2 if len(phrase) >= 5 and phrase in lowered else 0.0
    return min(1.0, coverage * 0.8 + phrase_bonus)


class DocumentStore(Protocol):
    async def init(self) -> None: ...
    async def close(self) -> None: ...
    async def recover_interrupted(self) -> int: ...
    async def save_raw_file(
        self, storage_path: str, data: bytes, mime_type: str
    ) -> None: ...
    async def delete_raw_file(self, storage_path: str) -> None: ...
    async def find_by_hash(
        self, user_id: str, document_sha256: str
    ) -> DocumentRecord | None: ...
    async def create_document(self, record: DocumentRecord) -> DocumentRecord: ...
    async def update_document_progress(
        self,
        user_id: str,
        document_id: str,
        *,
        status: DocumentStatus,
        progress_percent: int,
        stage: str,
        page_count: int | None = None,
        chunk_count: int | None = None,
        embed_model: str | None = None,
        embed_dimension: int | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        indexed_at: str | None = None,
    ) -> DocumentRecord: ...
    async def get_document(
        self, user_id: str, document_id: str
    ) -> DocumentRecord | None: ...
    async def list_documents(
        self, user_id: str, *, conversation_id: str | None = None
    ) -> list[DocumentRecord]: ...
    async def save_chunks(
        self,
        user_id: str,
        document_id: str,
        chunks: list[ChunkDraft],
        embeddings: list[list[float]],
        *,
        embed_model: str,
        embed_dimension: int,
    ) -> None: ...
    async def delete_document(self, user_id: str, document_id: str) -> str | None: ...
    async def sync_conversation_documents(
        self, user_id: str, conversation_id: str, document_ids: list[str]
    ) -> None: ...
    async def get_conversation_documents(
        self, user_id: str, conversation_id: str
    ) -> list[str]: ...
    async def get_existing_embed_dimension(
        self, user_id: str, embed_model: str
    ) -> int | None: ...
    async def search_chunks(
        self,
        user_id: str,
        document_ids: list[str],
        query_embedding: list[float],
        query_text: str,
        *,
        limit: int = 8,
    ) -> list[RetrievedChunk]: ...
    async def get_document_chunks(
        self, user_id: str, document_ids: list[str], *, limit: int = 200
    ) -> list[RetrievedChunk]: ...


class SQLiteDocumentStore:
    """Thread-safe local SQLite + filesystem fallback for metadata and vectors."""

    def __init__(self, data_dir: Path, db_path: Path) -> None:
        self.data_dir = data_dir.resolve()
        self.files_root = (self.data_dir / "files").resolve()
        self.db_path = db_path.resolve()
        self._lock = threading.Lock()
        self._conn: sqlite3.Connection | None = None

    def _connection(self) -> sqlite3.Connection:
        if self._conn is None:
            raise RuntimeError("SQLiteDocumentStore has not been initialized")
        return self._conn

    def _safe_file_path(self, storage_path: str) -> Path:
        candidate = (self.files_root / storage_path).resolve()
        if not candidate.is_relative_to(self.files_root):
            raise ValueError("Unsafe storage path outside document root")
        return candidate

    def _init_sync(self) -> None:
        self.files_root.mkdir(parents=True, exist_ok=True)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        with self._lock:
            conn = sqlite3.connect(self.db_path, check_same_thread=False)
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS ai_user_documents (
                    id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    storage_path TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    mime_type TEXT NOT NULL,
                    file_size_bytes INTEGER NOT NULL,
                    document_sha256 TEXT NOT NULL,
                    duplicate_of TEXT,
                    status TEXT NOT NULL,
                    progress_percent INTEGER NOT NULL DEFAULT 0,
                    stage TEXT NOT NULL DEFAULT 'uploaded',
                    page_count INTEGER NOT NULL DEFAULT 0,
                    chunk_count INTEGER NOT NULL DEFAULT 0,
                    embed_model TEXT,
                    embed_dimension INTEGER,
                    error_code TEXT,
                    error_message TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    indexed_at TEXT
                );
                CREATE INDEX IF NOT EXISTS idx_ai_user_documents_user
                    ON ai_user_documents(user_id, created_at DESC);
                CREATE INDEX IF NOT EXISTS idx_ai_user_documents_hash
                    ON ai_user_documents(user_id, document_sha256);

                CREATE TABLE IF NOT EXISTS ai_user_document_chunks (
                    id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    locator_type TEXT NOT NULL,
                    page_number INTEGER,
                    slide_number INTEGER,
                    section_id TEXT,
                    locator_label TEXT NOT NULL,
                    content TEXT NOT NULL,
                    content_sha256 TEXT NOT NULL,
                    token_count INTEGER NOT NULL,
                    embed_model TEXT NOT NULL,
                    embed_dimension INTEGER NOT NULL,
                    embedding BLOB NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (document_id) REFERENCES ai_user_documents(id)
                        ON DELETE CASCADE
                );
                CREATE INDEX IF NOT EXISTS idx_ai_user_document_chunks_lookup
                    ON ai_user_document_chunks(user_id, document_id, chunk_index);

                CREATE TABLE IF NOT EXISTS ai_conversation_documents (
                    conversation_id TEXT NOT NULL,
                    user_id TEXT NOT NULL,
                    document_id TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (conversation_id, user_id, document_id),
                    FOREIGN KEY (document_id) REFERENCES ai_user_documents(id)
                        ON DELETE CASCADE
                );
                """
            )
            conn.commit()
            self._conn = conn

    async def init(self) -> None:
        await asyncio.to_thread(self._init_sync)

    def _close_sync(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    async def close(self) -> None:
        await asyncio.to_thread(self._close_sync)

    def _recover_sync(self) -> int:
        with self._lock:
            conn = self._connection()
            cur = conn.execute(
                """
                UPDATE ai_user_documents
                SET status = 'failed',
                    stage = 'failed',
                    error_code = 'processing_interrupted',
                    error_message = 'Indexing was interrupted. Please re-upload.',
                    updated_at = ?
                WHERE status IN (
                    'uploaded', 'extracting', 'chunking', 'embedding', 'indexing'
                )
                """,
                (utc_now_iso(),),
            )
            conn.commit()
            return cur.rowcount

    async def recover_interrupted(self) -> int:
        return await asyncio.to_thread(self._recover_sync)

    def _save_file_sync(self, storage_path: str, data: bytes) -> None:
        target = self._safe_file_path(storage_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    async def save_raw_file(
        self, storage_path: str, data: bytes, mime_type: str
    ) -> None:
        await asyncio.to_thread(self._save_file_sync, storage_path, data)

    def _delete_file_sync(self, storage_path: str) -> None:
        target = self._safe_file_path(storage_path)
        target.unlink(missing_ok=True)
        # Clean empty doc directory if safe
        parent = target.parent
        if parent != self.files_root and parent.is_relative_to(self.files_root):
            try:
                parent.rmdir()
            except OSError:
                pass

    async def delete_raw_file(self, storage_path: str) -> None:
        await asyncio.to_thread(self._delete_file_sync, storage_path)

    @staticmethod
    def _row_to_doc(row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            id=row["id"],
            user_id=row["user_id"],
            filename=row["filename"],
            storage_path=row["storage_path"],
            file_type=row["file_type"],
            mime_type=row["mime_type"],
            file_size_bytes=row["file_size_bytes"],
            document_sha256=row["document_sha256"],
            duplicate_of=row["duplicate_of"],
            status=row["status"],
            progress_percent=row["progress_percent"],
            stage=row["stage"],
            page_count=row["page_count"],
            chunk_count=row["chunk_count"],
            embed_model=row["embed_model"],
            embed_dimension=row["embed_dimension"],
            error_code=row["error_code"],
            error_message=row["error_message"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            indexed_at=row["indexed_at"],
        )

    def _find_by_hash_sync(
        self, user_id: str, document_sha256: str
    ) -> DocumentRecord | None:
        with self._lock:
            row = (
                self._connection()
                .execute(
                    """
                    SELECT * FROM ai_user_documents
                    WHERE user_id = ? AND document_sha256 = ? AND status != 'failed'
                    ORDER BY created_at DESC LIMIT 1
                    """,
                    (user_id, document_sha256),
                )
                .fetchone()
            )
            return self._row_to_doc(row) if row else None

    async def find_by_hash(
        self, user_id: str, document_sha256: str
    ) -> DocumentRecord | None:
        return await asyncio.to_thread(
            self._find_by_hash_sync, user_id, document_sha256
        )

    def _create_document_sync(self, record: DocumentRecord) -> DocumentRecord:
        with self._lock:
            conn = self._connection()
            conn.execute(
                """
                INSERT INTO ai_user_documents (
                    id, user_id, filename, storage_path, file_type, mime_type,
                    file_size_bytes, document_sha256, duplicate_of, status,
                    progress_percent, stage, page_count, chunk_count,
                    embed_model, embed_dimension, error_code, error_message,
                    created_at, updated_at, indexed_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.id,
                    record.user_id,
                    record.filename,
                    record.storage_path,
                    record.file_type,
                    record.mime_type,
                    record.file_size_bytes,
                    record.document_sha256,
                    record.duplicate_of,
                    record.status,
                    record.progress_percent,
                    record.stage,
                    record.page_count,
                    record.chunk_count,
                    record.embed_model,
                    record.embed_dimension,
                    record.error_code,
                    record.error_message,
                    record.created_at,
                    record.updated_at,
                    record.indexed_at,
                ),
            )
            conn.commit()
        return record

    async def create_document(self, record: DocumentRecord) -> DocumentRecord:
        return await asyncio.to_thread(self._create_document_sync, record)

    def _update_progress_sync(
        self,
        user_id: str,
        document_id: str,
        *,
        status: DocumentStatus,
        progress_percent: int,
        stage: str,
        page_count: int | None,
        chunk_count: int | None,
        embed_model: str | None,
        embed_dimension: int | None,
        error_code: str | None,
        error_message: str | None,
        indexed_at: str | None,
    ) -> DocumentRecord:
        with self._lock:
            conn = self._connection()
            row = conn.execute(
                "SELECT * FROM ai_user_documents WHERE id = ? AND user_id = ?",
                (document_id, user_id),
            ).fetchone()
            if row is None:
                raise not_found()
            now = utc_now_iso()
            conn.execute(
                """
                UPDATE ai_user_documents
                SET status = ?,
                    progress_percent = ?,
                    stage = ?,
                    page_count = COALESCE(?, page_count),
                    chunk_count = COALESCE(?, chunk_count),
                    embed_model = COALESCE(?, embed_model),
                    embed_dimension = COALESCE(?, embed_dimension),
                    error_code = ?,
                    error_message = ?,
                    updated_at = ?,
                    indexed_at = COALESCE(?, indexed_at)
                WHERE id = ? AND user_id = ?
                """,
                (
                    status,
                    progress_percent,
                    stage,
                    page_count,
                    chunk_count,
                    embed_model,
                    embed_dimension,
                    error_code,
                    error_message,
                    now,
                    indexed_at,
                    document_id,
                    user_id,
                ),
            )
            conn.commit()
            updated = conn.execute(
                "SELECT * FROM ai_user_documents WHERE id = ? AND user_id = ?",
                (document_id, user_id),
            ).fetchone()
            assert updated is not None
            return self._row_to_doc(updated)

    async def update_document_progress(
        self,
        user_id: str,
        document_id: str,
        *,
        status: DocumentStatus,
        progress_percent: int,
        stage: str,
        page_count: int | None = None,
        chunk_count: int | None = None,
        embed_model: str | None = None,
        embed_dimension: int | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        indexed_at: str | None = None,
    ) -> DocumentRecord:
        return await asyncio.to_thread(
            self._update_progress_sync,
            user_id,
            document_id,
            status=status,
            progress_percent=progress_percent,
            stage=stage,
            page_count=page_count,
            chunk_count=chunk_count,
            embed_model=embed_model,
            embed_dimension=embed_dimension,
            error_code=error_code,
            error_message=error_message,
            indexed_at=indexed_at,
        )

    def _get_document_sync(
        self, user_id: str, document_id: str
    ) -> DocumentRecord | None:
        with self._lock:
            row = (
                self._connection()
                .execute(
                    "SELECT * FROM ai_user_documents WHERE id = ? AND user_id = ?",
                    (document_id, user_id),
                )
                .fetchone()
            )
            return self._row_to_doc(row) if row else None

    async def get_document(
        self, user_id: str, document_id: str
    ) -> DocumentRecord | None:
        return await asyncio.to_thread(self._get_document_sync, user_id, document_id)

    def _list_documents_sync(
        self, user_id: str, conversation_id: str | None
    ) -> list[DocumentRecord]:
        with self._lock:
            conn = self._connection()
            if conversation_id:
                rows = conn.execute(
                    """
                    SELECT d.* FROM ai_user_documents d
                    INNER JOIN ai_conversation_documents cd
                        ON cd.document_id = d.id AND cd.user_id = d.user_id
                    WHERE d.user_id = ? AND cd.conversation_id = ?
                    ORDER BY d.created_at DESC
                    """,
                    (user_id, conversation_id),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM ai_user_documents
                    WHERE user_id = ?
                    ORDER BY created_at DESC
                    """,
                    (user_id,),
                ).fetchall()
            return [self._row_to_doc(row) for row in rows]

    async def list_documents(
        self, user_id: str, *, conversation_id: str | None = None
    ) -> list[DocumentRecord]:
        return await asyncio.to_thread(
            self._list_documents_sync, user_id, conversation_id
        )

    def _save_chunks_sync(
        self,
        user_id: str,
        document_id: str,
        chunks: list[ChunkDraft],
        embeddings: list[list[float]],
        embed_model: str,
        embed_dimension: int,
    ) -> None:
        now = utc_now_iso()
        with self._lock:
            conn = self._connection()
            owner = conn.execute(
                "SELECT 1 FROM ai_user_documents WHERE id = ? AND user_id = ?",
                (document_id, user_id),
            ).fetchone()
            if owner is None:
                raise not_found()
            conn.execute(
                "DELETE FROM ai_user_document_chunks "
                "WHERE document_id = ? AND user_id = ?",
                (document_id, user_id),
            )
            rows = []
            for chunk, vector in zip(chunks, embeddings, strict=True):
                if len(vector) != embed_dimension:
                    raise APIError(
                        "embedding_dimension_mismatch",
                        "Embedding vector dimension does not match document metadata.",
                        502,
                    )
                chunk_id = f"{document_id}:{chunk.chunk_index}"
                blob = array("f", vector).tobytes()
                rows.append(
                    (
                        chunk_id,
                        document_id,
                        user_id,
                        chunk.chunk_index,
                        chunk.locator_type,
                        chunk.page_number,
                        chunk.slide_number,
                        chunk.section_id,
                        chunk.locator_label,
                        chunk.content,
                        chunk.content_sha256,
                        chunk.token_count,
                        embed_model,
                        embed_dimension,
                        blob,
                        now,
                    )
                )
            conn.executemany(
                """
                INSERT INTO ai_user_document_chunks (
                    id, document_id, user_id, chunk_index, locator_type,
                    page_number, slide_number, section_id, locator_label,
                    content, content_sha256, token_count, embed_model,
                    embed_dimension, embedding, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                rows,
            )
            conn.commit()

    async def save_chunks(
        self,
        user_id: str,
        document_id: str,
        chunks: list[ChunkDraft],
        embeddings: list[list[float]],
        *,
        embed_model: str,
        embed_dimension: int,
    ) -> None:
        await asyncio.to_thread(
            self._save_chunks_sync,
            user_id,
            document_id,
            chunks,
            embeddings,
            embed_model,
            embed_dimension,
        )

    def _delete_document_sync(self, user_id: str, document_id: str) -> str | None:
        with self._lock:
            conn = self._connection()
            row = conn.execute(
                "SELECT storage_path FROM ai_user_documents "
                "WHERE id = ? AND user_id = ?",
                (document_id, user_id),
            ).fetchone()
            if row is None:
                return None
            storage_path = row["storage_path"]
            conn.execute(
                "DELETE FROM ai_conversation_documents "
                "WHERE document_id = ? AND user_id = ?",
                (document_id, user_id),
            )
            conn.execute(
                "DELETE FROM ai_user_document_chunks "
                "WHERE document_id = ? AND user_id = ?",
                (document_id, user_id),
            )
            conn.execute(
                "DELETE FROM ai_user_documents WHERE id = ? AND user_id = ?",
                (document_id, user_id),
            )
            conn.commit()
            return storage_path

    async def delete_document(self, user_id: str, document_id: str) -> str | None:
        storage_path = await asyncio.to_thread(
            self._delete_document_sync, user_id, document_id
        )
        if storage_path is not None:
            await self.delete_raw_file(storage_path)
        return storage_path

    def _sync_conv_sync(
        self, user_id: str, conversation_id: str, document_ids: list[str]
    ) -> None:
        now = utc_now_iso()
        with self._lock:
            conn = self._connection()
            conn.execute(
                "DELETE FROM ai_conversation_documents "
                "WHERE conversation_id = ? AND user_id = ?",
                (conversation_id, user_id),
            )
            if document_ids:
                conn.executemany(
                    """
                    INSERT OR IGNORE INTO ai_conversation_documents (
                        conversation_id, user_id, document_id, created_at
                    ) VALUES (?, ?, ?, ?)
                    """,
                    [
                        (conversation_id, user_id, doc_id, now)
                        for doc_id in document_ids
                    ],
                )
            conn.commit()

    async def sync_conversation_documents(
        self, user_id: str, conversation_id: str, document_ids: list[str]
    ) -> None:
        await asyncio.to_thread(
            self._sync_conv_sync, user_id, conversation_id, document_ids
        )

    def _get_conv_sync(self, user_id: str, conversation_id: str) -> list[str]:
        with self._lock:
            rows = (
                self._connection()
                .execute(
                    """
                    SELECT cd.document_id FROM ai_conversation_documents cd
                    INNER JOIN ai_user_documents d
                        ON d.id = cd.document_id AND d.user_id = cd.user_id
                    WHERE cd.conversation_id = ? AND cd.user_id = ?
                    ORDER BY cd.created_at ASC
                    """,
                    (conversation_id, user_id),
                )
                .fetchall()
            )
            return [row["document_id"] for row in rows]

    async def get_conversation_documents(
        self, user_id: str, conversation_id: str
    ) -> list[str]:
        return await asyncio.to_thread(self._get_conv_sync, user_id, conversation_id)

    def _existing_dim_sync(self, user_id: str, embed_model: str) -> int | None:
        with self._lock:
            row = (
                self._connection()
                .execute(
                    """
                    SELECT embed_dimension FROM ai_user_documents
                    WHERE user_id = ? AND embed_model = ?
                        AND embed_dimension IS NOT NULL
                    LIMIT 1
                    """,
                    (user_id, embed_model),
                )
                .fetchone()
            )
            return int(row["embed_dimension"]) if row else None

    async def get_existing_embed_dimension(
        self, user_id: str, embed_model: str
    ) -> int | None:
        return await asyncio.to_thread(self._existing_dim_sync, user_id, embed_model)

    def _search_chunks_sync(
        self,
        user_id: str,
        document_ids: list[str],
        query_embedding: list[float],
        query_text: str,
        limit: int,
    ) -> list[RetrievedChunk]:
        if not document_ids:
            return []
        placeholders = ",".join("?" for _ in document_ids)
        terms = _extract_query_terms(query_text)
        query_dim = len(query_embedding)
        with self._lock:
            rows = (
                self._connection()
                .execute(
                    f"""
                    SELECT c.*, d.filename AS document_name
                    FROM ai_user_document_chunks c
                    INNER JOIN ai_user_documents d
                        ON d.id = c.document_id AND d.user_id = c.user_id
                    WHERE c.user_id = ?
                      AND d.status = 'ready'
                      AND c.document_id IN ({placeholders})
                    """,
                    (user_id, *document_ids),
                )
                .fetchall()
            )

        scored: list[RetrievedChunk] = []
        for row in rows:
            if row["embed_dimension"] != query_dim:
                raise APIError(
                    "embedding_dimension_mismatch",
                    "Query embedding dimension does not match stored document vectors.",
                    502,
                )
            vec = array("f")
            vec.frombytes(row["embedding"])
            sem = _cosine_similarity(query_embedding, vec)
            kw = _keyword_score(row["content"], query_text, terms)
            combined = (0.72 * sem + 0.28 * kw) if terms else sem
            scored.append(
                RetrievedChunk(
                    chunk_id=row["id"],
                    document_id=row["document_id"],
                    document_name=row["document_name"],
                    chunk_index=row["chunk_index"],
                    locator_type=row["locator_type"],
                    locator_label=row["locator_label"],
                    page_number=row["page_number"],
                    slide_number=row["slide_number"],
                    section_id=row["section_id"],
                    content=row["content"],
                    token_count=row["token_count"],
                    semantic_score=round(sem, 4),
                    keyword_score=round(kw, 4),
                    score=round(combined, 4),
                )
            )
        scored.sort(key=lambda item: (-item.score, item.chunk_index))
        return scored[:limit]

    async def search_chunks(
        self,
        user_id: str,
        document_ids: list[str],
        query_embedding: list[float],
        query_text: str,
        *,
        limit: int = 8,
    ) -> list[RetrievedChunk]:
        return await asyncio.to_thread(
            self._search_chunks_sync,
            user_id,
            document_ids,
            query_embedding,
            query_text,
            limit,
        )

    def _get_doc_chunks_sync(
        self, user_id: str, document_ids: list[str], limit: int
    ) -> list[RetrievedChunk]:
        if not document_ids:
            return []
        placeholders = ",".join("?" for _ in document_ids)
        with self._lock:
            rows = (
                self._connection()
                .execute(
                    f"""
                    SELECT c.*, d.filename AS document_name
                    FROM ai_user_document_chunks c
                    INNER JOIN ai_user_documents d
                        ON d.id = c.document_id AND d.user_id = c.user_id
                    WHERE c.user_id = ?
                      AND d.status = 'ready'
                      AND c.document_id IN ({placeholders})
                    ORDER BY c.document_id ASC, c.chunk_index ASC
                    LIMIT ?
                    """,
                    (user_id, *document_ids, limit),
                )
                .fetchall()
            )
        return [
            RetrievedChunk(
                chunk_id=row["id"],
                document_id=row["document_id"],
                document_name=row["document_name"],
                chunk_index=row["chunk_index"],
                locator_type=row["locator_type"],
                locator_label=row["locator_label"],
                page_number=row["page_number"],
                slide_number=row["slide_number"],
                section_id=row["section_id"],
                content=row["content"],
                token_count=row["token_count"],
                score=1.0,
            )
            for row in rows
        ]

    async def get_document_chunks(
        self, user_id: str, document_ids: list[str], *, limit: int = 200
    ) -> list[RetrievedChunk]:
        return await asyncio.to_thread(
            self._get_doc_chunks_sync, user_id, document_ids, limit
        )


class SupabaseDocumentStore:
    """Supabase Storage + PostgREST + pgvector backend with strict user scoping."""

    def __init__(self, settings: Settings, http: httpx.AsyncClient) -> None:
        if not settings.supabase_url or not settings.supabase_service_role_key:
            raise ValueError(
                "SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY are required "
                "for Supabase storage"
            )
        self.base_url = str(settings.supabase_url).rstrip("/")
        self.service_key = settings.supabase_service_role_key
        self.bucket = settings.supabase_storage_bucket
        self.http = http

    def _headers(
        self, *, content_type: str | None = "application/json"
    ) -> dict[str, str]:
        headers = {
            "apikey": self.service_key,
            "Authorization": f"Bearer {self.service_key}",
        }
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    async def init(self) -> None:
        return None

    async def close(self) -> None:
        return None

    async def recover_interrupted(self) -> int:
        return 0

    async def save_raw_file(
        self, storage_path: str, data: bytes, mime_type: str
    ) -> None:
        url = f"{self.base_url}/storage/v1/object/{self.bucket}/{storage_path}"
        headers = {
            **self._headers(content_type=mime_type),
            "x-upsert": "true",
        }
        response = await self.http.post(
            url, headers=headers, content=data, timeout=30.0
        )
        if not response.is_success:
            raise APIError(
                "storage_error", "Failed to store document in private bucket.", 502
            )

    async def delete_raw_file(self, storage_path: str) -> None:
        url = f"{self.base_url}/storage/v1/object/{self.bucket}/{storage_path}"
        await self.http.delete(
            url, headers=self._headers(content_type=None), timeout=15.0
        )

    @staticmethod
    def _dict_to_doc(row: dict) -> DocumentRecord:
        return DocumentRecord(
            id=row["id"],
            user_id=row["user_id"],
            filename=row["filename"],
            storage_path=row["storage_path"],
            file_type=row["file_type"],
            mime_type=row["mime_type"],
            file_size_bytes=row["file_size_bytes"],
            document_sha256=row["document_sha256"],
            duplicate_of=row.get("duplicate_of"),
            status=row["status"],
            progress_percent=row.get("progress_percent", 0),
            stage=row.get("stage", row["status"]),
            page_count=row.get("page_count", 0),
            chunk_count=row.get("chunk_count", 0),
            embed_model=row.get("embed_model"),
            embed_dimension=row.get("embed_dimension"),
            error_code=row.get("error_code"),
            error_message=row.get("error_message"),
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            indexed_at=row.get("indexed_at"),
        )

    async def find_by_hash(
        self, user_id: str, document_sha256: str
    ) -> DocumentRecord | None:
        response = await self.http.get(
            f"{self.base_url}/rest/v1/ai_user_documents",
            headers=self._headers(),
            params={
                "user_id": f"eq.{user_id}",
                "document_sha256": f"eq.{document_sha256}",
                "status": "neq.failed",
                "order": "created_at.desc",
                "limit": "1",
            },
            timeout=10.0,
        )
        if not response.is_success:
            raise APIError("storage_error", "Failed to query document store.", 502)
        rows = response.json()
        return self._dict_to_doc(rows[0]) if rows else None

    async def create_document(self, record: DocumentRecord) -> DocumentRecord:
        payload = {
            "id": record.id,
            "user_id": record.user_id,
            "filename": record.filename,
            "storage_path": record.storage_path,
            "file_type": record.file_type,
            "mime_type": record.mime_type,
            "file_size_bytes": record.file_size_bytes,
            "document_sha256": record.document_sha256,
            "duplicate_of": record.duplicate_of,
            "status": record.status,
            "progress_percent": record.progress_percent,
            "stage": record.stage,
            "page_count": record.page_count,
            "chunk_count": record.chunk_count,
            "embed_model": record.embed_model,
            "embed_dimension": record.embed_dimension,
            "error_code": record.error_code,
            "error_message": record.error_message,
            "created_at": record.created_at,
            "updated_at": record.updated_at,
            "indexed_at": record.indexed_at,
        }
        response = await self.http.post(
            f"{self.base_url}/rest/v1/ai_user_documents",
            headers={**self._headers(), "Prefer": "return=representation"},
            json=payload,
            timeout=10.0,
        )
        if not response.is_success:
            raise APIError("storage_error", "Failed to save document metadata.", 502)
        rows = response.json()
        return self._dict_to_doc(rows[0]) if rows else record

    async def update_document_progress(
        self,
        user_id: str,
        document_id: str,
        *,
        status: DocumentStatus,
        progress_percent: int,
        stage: str,
        page_count: int | None = None,
        chunk_count: int | None = None,
        embed_model: str | None = None,
        embed_dimension: int | None = None,
        error_code: str | None = None,
        error_message: str | None = None,
        indexed_at: str | None = None,
    ) -> DocumentRecord:
        patch: dict = {
            "status": status,
            "progress_percent": progress_percent,
            "stage": stage,
            "error_code": error_code,
            "error_message": error_message,
            "updated_at": utc_now_iso(),
        }
        if page_count is not None:
            patch["page_count"] = page_count
        if chunk_count is not None:
            patch["chunk_count"] = chunk_count
        if embed_model is not None:
            patch["embed_model"] = embed_model
        if embed_dimension is not None:
            patch["embed_dimension"] = embed_dimension
        if indexed_at is not None:
            patch["indexed_at"] = indexed_at
        response = await self.http.patch(
            f"{self.base_url}/rest/v1/ai_user_documents",
            headers={**self._headers(), "Prefer": "return=representation"},
            params={"id": f"eq.{document_id}", "user_id": f"eq.{user_id}"},
            json=patch,
            timeout=10.0,
        )
        if not response.is_success:
            raise APIError("storage_error", "Failed to update document status.", 502)
        rows = response.json()
        if not rows:
            raise not_found()
        return self._dict_to_doc(rows[0])

    async def get_document(
        self, user_id: str, document_id: str
    ) -> DocumentRecord | None:
        response = await self.http.get(
            f"{self.base_url}/rest/v1/ai_user_documents",
            headers=self._headers(),
            params={
                "id": f"eq.{document_id}",
                "user_id": f"eq.{user_id}",
                "limit": "1",
            },
            timeout=10.0,
        )
        if not response.is_success:
            raise APIError("storage_error", "Failed to read document metadata.", 502)
        rows = response.json()
        return self._dict_to_doc(rows[0]) if rows else None

    async def list_documents(
        self, user_id: str, *, conversation_id: str | None = None
    ) -> list[DocumentRecord]:
        if conversation_id:
            doc_ids = await self.get_conversation_documents(user_id, conversation_id)
            if not doc_ids:
                return []
            in_filter = ",".join(doc_ids)
            params = {
                "user_id": f"eq.{user_id}",
                "id": f"in.({in_filter})",
                "order": "created_at.desc",
            }
        else:
            params = {"user_id": f"eq.{user_id}", "order": "created_at.desc"}
        response = await self.http.get(
            f"{self.base_url}/rest/v1/ai_user_documents",
            headers=self._headers(),
            params=params,
            timeout=10.0,
        )
        if not response.is_success:
            raise APIError("storage_error", "Failed to list documents.", 502)
        return [self._dict_to_doc(row) for row in response.json()]

    async def save_chunks(
        self,
        user_id: str,
        document_id: str,
        chunks: list[ChunkDraft],
        embeddings: list[list[float]],
        *,
        embed_model: str,
        embed_dimension: int,
    ) -> None:
        await self.http.delete(
            f"{self.base_url}/rest/v1/ai_user_document_chunks",
            headers=self._headers(),
            params={"document_id": f"eq.{document_id}", "user_id": f"eq.{user_id}"},
            timeout=10.0,
        )
        now = utc_now_iso()
        rows = []
        for chunk, vec in zip(chunks, embeddings, strict=True):
            if len(vec) != embed_dimension:
                raise APIError(
                    "embedding_dimension_mismatch",
                    "Embedding vector dimension does not match document metadata.",
                    502,
                )
            rows.append(
                {
                    "document_id": document_id,
                    "user_id": user_id,
                    "chunk_index": chunk.chunk_index,
                    "locator_type": chunk.locator_type,
                    "page_number": chunk.page_number,
                    "slide_number": chunk.slide_number,
                    "section_id": chunk.section_id,
                    "locator_label": chunk.locator_label,
                    "content": chunk.content,
                    "content_sha256": chunk.content_sha256,
                    "token_count": chunk.token_count,
                    "embed_model": embed_model,
                    "embed_dimension": embed_dimension,
                    "embedding": json.dumps(vec),
                    "created_at": now,
                }
            )
        for i in range(0, len(rows), 50):
            batch = rows[i : i + 50]
            response = await self.http.post(
                f"{self.base_url}/rest/v1/ai_user_document_chunks",
                headers=self._headers(),
                json=batch,
                timeout=20.0,
            )
            if not response.is_success:
                raise APIError("storage_error", "Failed to index document chunks.", 502)

    async def delete_document(self, user_id: str, document_id: str) -> str | None:
        doc = await self.get_document(user_id, document_id)
        if doc is None:
            return None
        await self.http.delete(
            f"{self.base_url}/rest/v1/ai_user_documents",
            headers=self._headers(),
            params={"id": f"eq.{document_id}", "user_id": f"eq.{user_id}"},
            timeout=10.0,
        )
        await self.delete_raw_file(doc.storage_path)
        return doc.storage_path

    async def sync_conversation_documents(
        self, user_id: str, conversation_id: str, document_ids: list[str]
    ) -> None:
        await self.http.delete(
            f"{self.base_url}/rest/v1/ai_conversation_documents",
            headers=self._headers(),
            params={
                "conversation_id": f"eq.{conversation_id}",
                "user_id": f"eq.{user_id}",
            },
            timeout=10.0,
        )
        if document_ids:
            now = utc_now_iso()
            rows = [
                {
                    "conversation_id": conversation_id,
                    "user_id": user_id,
                    "document_id": doc_id,
                    "created_at": now,
                }
                for doc_id in document_ids
            ]
            await self.http.post(
                f"{self.base_url}/rest/v1/ai_conversation_documents",
                headers=self._headers(),
                json=rows,
                timeout=10.0,
            )

    async def get_conversation_documents(
        self, user_id: str, conversation_id: str
    ) -> list[str]:
        response = await self.http.get(
            f"{self.base_url}/rest/v1/ai_conversation_documents",
            headers=self._headers(),
            params={
                "conversation_id": f"eq.{conversation_id}",
                "user_id": f"eq.{user_id}",
                "select": "document_id",
                "order": "created_at.asc",
            },
            timeout=10.0,
        )
        if not response.is_success:
            return []
        return [row["document_id"] for row in response.json()]

    async def get_existing_embed_dimension(
        self, user_id: str, embed_model: str
    ) -> int | None:
        response = await self.http.get(
            f"{self.base_url}/rest/v1/ai_user_documents",
            headers=self._headers(),
            params={
                "user_id": f"eq.{user_id}",
                "embed_model": f"eq.{embed_model}",
                "embed_dimension": "not.is.null",
                "select": "embed_dimension",
                "limit": "1",
            },
            timeout=10.0,
        )
        if not response.is_success:
            return None
        rows = response.json()
        return int(rows[0]["embed_dimension"]) if rows else None

    async def search_chunks(
        self,
        user_id: str,
        document_ids: list[str],
        query_embedding: list[float],
        query_text: str,
        *,
        limit: int = 8,
    ) -> list[RetrievedChunk]:
        if not document_ids:
            return []
        response = await self.http.post(
            f"{self.base_url}/rest/v1/rpc/match_user_document_chunks",
            headers=self._headers(),
            json={
                "p_user_id": user_id,
                "p_document_ids": document_ids,
                "p_query_embedding": json.dumps(query_embedding),
                "p_query_text": query_text,
                "p_match_count": limit,
            },
            timeout=15.0,
        )
        if not response.is_success:
            raise APIError("storage_error", "Failed to search indexed documents.", 502)
        results: list[RetrievedChunk] = []
        for row in response.json():
            results.append(
                RetrievedChunk(
                    chunk_id=str(row["chunk_id"]),
                    document_id=str(row["document_id"]),
                    document_name=row["document_name"],
                    chunk_index=int(row["chunk_index"]),
                    locator_type=row["locator_type"],
                    locator_label=row["locator_label"],
                    page_number=row.get("page_number"),
                    slide_number=row.get("slide_number"),
                    section_id=row.get("section_id"),
                    content=row["content"],
                    token_count=int(row["token_count"]),
                    semantic_score=round(float(row.get("semantic_score", 0.0)), 4),
                    keyword_score=round(float(row.get("keyword_score", 0.0)), 4),
                    score=round(float(row.get("score", 0.0)), 4),
                )
            )
        return results

    async def get_document_chunks(
        self, user_id: str, document_ids: list[str], *, limit: int = 200
    ) -> list[RetrievedChunk]:
        if not document_ids:
            return []
        in_filter = ",".join(document_ids)
        response = await self.http.get(
            f"{self.base_url}/rest/v1/ai_user_document_chunks",
            headers=self._headers(),
            params={
                "user_id": f"eq.{user_id}",
                "document_id": f"in.({in_filter})",
                "select": (
                    "id,document_id,chunk_index,locator_type,page_number,"
                    "slide_number,section_id,locator_label,content,token_count,"
                    "ai_user_documents(filename)"
                ),
                "order": "document_id.asc,chunk_index.asc",
                "limit": str(limit),
            },
            timeout=15.0,
        )
        if not response.is_success:
            return []
        out: list[RetrievedChunk] = []
        for row in response.json():
            doc_info = row.get("ai_user_documents") or {}
            out.append(
                RetrievedChunk(
                    chunk_id=str(row["id"]),
                    document_id=str(row["document_id"]),
                    document_name=doc_info.get("filename", "Document"),
                    chunk_index=int(row["chunk_index"]),
                    locator_type=row["locator_type"],
                    locator_label=row["locator_label"],
                    page_number=row.get("page_number"),
                    slide_number=row.get("slide_number"),
                    section_id=row.get("section_id"),
                    content=row["content"],
                    token_count=int(row["token_count"]),
                    score=1.0,
                )
            )
        return out
