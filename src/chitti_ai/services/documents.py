import asyncio
import hashlib
import logging
import uuid
from dataclasses import replace

from chitti_ai.core.config import Settings
from chitti_ai.core.errors import APIError, conflict, not_found, unprocessable
from chitti_ai.documents.chunker import chunk_segments
from chitti_ai.documents.extractor import extract_document
from chitti_ai.documents.models import (
    ChunkDraft,
    DocumentRecord,
    ExtractedDocument,
    RetrievedChunk,
)
from chitti_ai.documents.store import DocumentStore, utc_now_iso
from chitti_ai.documents.validation import validate_upload
from chitti_ai.integrations.ollama import OllamaClient

logger = logging.getLogger(__name__)


class DocumentService:
    """Manages user document upload, processing pipeline, search, and deletion."""

    def __init__(
        self,
        settings: Settings,
        store: DocumentStore,
        ollama: OllamaClient,
    ) -> None:
        self.settings = settings
        self.store = store
        self.ollama = ollama
        self._embed_sem = asyncio.Semaphore(1)
        self._tasks: set[asyncio.Task] = set()

    async def startup(self) -> None:
        await self.store.init()
        recovered = await self.store.recover_interrupted()
        if recovered:
            logger.warning("Marked %d interrupted document jobs as failed", recovered)

    async def shutdown(self) -> None:
        for task in list(self._tasks):
            task.cancel()
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)
        await self.store.close()

    async def upload_and_index(
        self,
        *,
        user_id: str,
        filename: str | None,
        raw_bytes: bytes,
        conversation_id: str | None = None,
        wait: bool = False,
    ) -> DocumentRecord:
        file_type, mime_type, safe_name = validate_upload(
            raw_bytes, filename, max_bytes=self.settings.max_upload_bytes
        )
        digest = hashlib.sha256(raw_bytes).hexdigest()

        existing = await self.store.find_by_hash(user_id, digest)
        if existing is not None:
            if conversation_id:
                await self._attach_to_conversation(
                    user_id, conversation_id, existing.id
                )
            return replace(existing, is_duplicate=True, duplicate_of=existing.id)

        # Extract and chunk synchronously so corrupted, encrypted, or scanned
        # documents are rejected immediately with clear HTTP 422 errors.
        extracted: ExtractedDocument = await asyncio.to_thread(
            extract_document, raw_bytes, file_type, mime_type
        )
        chunks = chunk_segments(
            extracted.segments,
            min_tokens=self.settings.chunk_min_tokens,
            max_tokens=self.settings.chunk_max_tokens,
            overlap_tokens=self.settings.chunk_overlap_tokens,
        )
        if not chunks:
            raise unprocessable(
                "empty_document",
                "No indexable text chunks could be created from this document.",
            )

        doc_id = str(uuid.uuid4())
        storage_path = f"{user_id}/{doc_id}/{digest}.{file_type}"
        now = utc_now_iso()
        record = DocumentRecord(
            id=doc_id,
            user_id=user_id,
            filename=safe_name,
            storage_path=storage_path,
            file_type=file_type,
            mime_type=mime_type,
            file_size_bytes=len(raw_bytes),
            document_sha256=digest,
            status="chunking",
            progress_percent=20,
            stage="chunking",
            page_count=extracted.page_count,
            chunk_count=len(chunks),
            created_at=now,
            updated_at=now,
        )

        await self.store.save_raw_file(storage_path, raw_bytes, mime_type)
        try:
            await self.store.create_document(record)
        except Exception:
            await self.store.delete_raw_file(storage_path)
            raise

        if conversation_id:
            await self._attach_to_conversation(user_id, conversation_id, doc_id)

        if wait:
            return await self._run_indexing(
                user_id, doc_id, chunks, raise_on_error=True
            )

        task = asyncio.create_task(
            self._run_indexing(user_id, doc_id, chunks, raise_on_error=False)
        )
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return record

    async def _attach_to_conversation(
        self, user_id: str, conversation_id: str, document_id: str
    ) -> None:
        current = await self.store.get_conversation_documents(user_id, conversation_id)
        if document_id in current:
            return
        updated = [*current, document_id][
            -self.settings.max_documents_per_conversation :
        ]
        await self.store.sync_conversation_documents(user_id, conversation_id, updated)

    async def _run_indexing(
        self,
        user_id: str,
        document_id: str,
        chunks: list[ChunkDraft],
        *,
        raise_on_error: bool,
    ) -> DocumentRecord:
        async with self._embed_sem:
            try:
                batch_size = self.settings.embed_batch_size
                total = len(chunks)
                embeddings: list[list[float]] = []
                embed_dim: int | None = await self.store.get_existing_embed_dimension(
                    user_id, self.settings.embed_model
                )

                await self.store.update_document_progress(
                    user_id,
                    document_id,
                    status="embedding",
                    progress_percent=25,
                    stage="embedding",
                )

                for start in range(0, total, batch_size):
                    batch = chunks[start : start + batch_size]
                    vectors = await self.ollama.embed(
                        [item.content for item in batch],
                        model=self.settings.embed_model,
                    )
                    for vec in vectors:
                        if embed_dim is None:
                            embed_dim = len(vec)
                        elif len(vec) != embed_dim:
                            raise APIError(
                                "embedding_dimension_mismatch",
                                "Embedding vector dimension does not match "
                                "existing index.",
                                502,
                            )
                    embeddings.extend(vectors)
                    pct = 25 + int(65 * min(1.0, (start + len(batch)) / total))
                    await self.store.update_document_progress(
                        user_id,
                        document_id,
                        status="embedding",
                        progress_percent=pct,
                        stage=f"embedding ({min(start + len(batch), total)}/{total})",
                    )

                assert embed_dim is not None
                await self.store.update_document_progress(
                    user_id,
                    document_id,
                    status="indexing",
                    progress_percent=95,
                    stage="indexing",
                )
                await self.store.save_chunks(
                    user_id,
                    document_id,
                    chunks,
                    embeddings,
                    embed_model=self.settings.embed_model,
                    embed_dimension=embed_dim,
                )
                return await self.store.update_document_progress(
                    user_id,
                    document_id,
                    status="ready",
                    progress_percent=100,
                    stage="ready",
                    chunk_count=total,
                    embed_model=self.settings.embed_model,
                    embed_dimension=embed_dim,
                    indexed_at=utc_now_iso(),
                )
            except APIError as exc:
                updated = await self._mark_failed(
                    user_id, document_id, exc.code, exc.message
                )
                if raise_on_error:
                    raise
                return updated
            except asyncio.CancelledError:
                await self._mark_failed(
                    user_id,
                    document_id,
                    "processing_cancelled",
                    "Document processing was cancelled.",
                )
                raise
            except Exception:
                logger.exception("Unexpected document indexing failure")
                updated = await self._mark_failed(
                    user_id,
                    document_id,
                    "indexing_failed",
                    "Document indexing failed unexpectedly.",
                )
                if raise_on_error:
                    raise APIError(
                        "indexing_failed", "Document indexing failed.", 500
                    ) from None
                return updated

    async def _mark_failed(
        self, user_id: str, document_id: str, code: str, message: str
    ) -> DocumentRecord:
        try:
            return await self.store.update_document_progress(
                user_id,
                document_id,
                status="failed",
                progress_percent=0,
                stage="failed",
                error_code=code,
                error_message=message,
            )
        except APIError:
            # Document may have been deleted concurrently.
            return DocumentRecord(
                id=document_id,
                user_id=user_id,
                filename="",
                storage_path="",
                file_type="txt",
                mime_type="text/plain",
                file_size_bytes=0,
                document_sha256="",
                status="failed",
                progress_percent=0,
                stage="failed",
                page_count=0,
                chunk_count=0,
                created_at=utc_now_iso(),
                updated_at=utc_now_iso(),
                error_code=code,
                error_message=message,
            )

    async def list_documents(
        self, user_id: str, *, conversation_id: str | None = None
    ) -> list[DocumentRecord]:
        return await self.store.list_documents(user_id, conversation_id=conversation_id)

    async def get_document(self, user_id: str, document_id: str) -> DocumentRecord:
        doc = await self.store.get_document(user_id, document_id)
        if doc is None:
            raise not_found()
        return doc

    async def delete_document(self, user_id: str, document_id: str) -> None:
        deleted = await self.store.delete_document(user_id, document_id)
        if deleted is None:
            raise not_found()

    async def authorize_documents(
        self,
        user_id: str,
        document_ids: list[str],
        *,
        conversation_id: str | None = None,
    ) -> list[DocumentRecord]:
        if len(document_ids) > self.settings.max_documents_per_conversation:
            limit = self.settings.max_documents_per_conversation
            raise unprocessable(
                "too_many_documents",
                f"Select at most {limit} documents per conversation.",
            )

        selected_ids = list(document_ids)
        if not selected_ids and conversation_id:
            selected_ids = await self.store.get_conversation_documents(
                user_id, conversation_id
            )

        if not selected_ids:
            raise unprocessable(
                "no_documents_selected",
                "Select at least one indexed document to ask document questions.",
            )

        docs: list[DocumentRecord] = []
        for doc_id in selected_ids:
            doc = await self.store.get_document(user_id, doc_id)
            if doc is None:
                raise not_found(
                    "document_not_found", "Selected document was not found."
                )
            if doc.status == "failed":
                raise unprocessable(
                    "document_failed",
                    f"Document '{doc.filename}' failed processing.",
                )
            if doc.status != "ready":
                raise conflict(
                    "document_not_ready",
                    f"Document '{doc.filename}' is processing "
                    f"({doc.progress_percent}%).",
                )
            docs.append(doc)

        if conversation_id and document_ids:
            await self.store.sync_conversation_documents(
                user_id, conversation_id, [doc.id for doc in docs]
            )
        return docs

    async def search(
        self,
        user_id: str,
        query: str,
        *,
        document_ids: list[str] | None = None,
        limit: int = 6,
    ) -> list[RetrievedChunk]:
        if document_ids:
            docs = await self.authorize_documents(user_id, document_ids)
            target_ids = [doc.id for doc in docs]
        else:
            all_docs = await self.store.list_documents(user_id)
            target_ids = [doc.id for doc in all_docs if doc.status == "ready"]

        if not target_ids:
            return []

        [query_embedding] = await self.ollama.embed(
            [query], model=self.settings.embed_model
        )
        return await self.store.search_chunks(
            user_id,
            target_ids,
            query_embedding,
            query,
            limit=limit,
        )

    async def get_chunks_for_summary(
        self, user_id: str, document_ids: list[str], *, limit: int = 200
    ) -> list[RetrievedChunk]:
        return await self.store.get_document_chunks(user_id, document_ids, limit=limit)
