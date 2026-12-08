import json
import logging
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager
from time import perf_counter

from chitti_ai.core.auth import AuthenticatedUser
from chitti_ai.core.errors import APIError, invalid_upstream, unauthorized
from chitti_ai.documents.models import RetrievedChunk
from chitti_ai.integrations.ollama import OllamaClient
from chitti_ai.schemas.chat import (
    ChatRequest,
    ChatResponse,
    OllamaFrame,
    TokenStatistics,
)
from chitti_ai.services.documents import DocumentService
from chitti_ai.services.rag import (
    RagOrchestrator,
    build_validated_citations,
    is_summarization_query,
)

logger = logging.getLogger(__name__)


class InferenceGate:
    """Event-loop-local admission with no waiting queue; use one ASGI worker."""

    def __init__(self, capacity: int) -> None:
        self.capacity = capacity
        self.active = 0

    @contextmanager
    def slot(self) -> Iterator[None]:
        # No await between the check and increment, so admission is atomic on the loop.
        if self.active >= self.capacity:
            raise APIError(
                "inference_busy", "The AI service is busy. Please retry shortly.", 429
            )
        self.active += 1
        try:
            yield
        finally:
            self.active -= 1


def sse(event: str, data: dict) -> str:
    # JSON escaping prevents newlines in generated text from becoming SSE fields.
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


class ChatService:
    def __init__(
        self,
        ollama: OllamaClient,
        capacity: int,
        *,
        documents: DocumentService | None = None,
        rag: RagOrchestrator | None = None,
    ) -> None:
        self.ollama = ollama
        self.gate = InferenceGate(capacity)
        self.documents = documents
        self.rag = rag

    async def chat(self, message: str) -> ChatResponse:
        with self.gate.slot():
            started = perf_counter()
            frame = await self.ollama.chat(message)
            return ChatResponse(
                answer=frame.message.content,
                model=frame.model,
                statistics=frame.statistics(),
                duration_ms=round((perf_counter() - started) * 1000, 3),
                done_reason=frame.done_reason,
                mode="general",
            )

    @asynccontextmanager
    async def stream(self, message: str) -> AsyncIterator[AsyncIterator[str]]:
        with self.gate.slot():
            started = perf_counter()
            upstream = self.ollama.stream(message)
            try:
                # Fetch before sending headers so early failures use HTTP errors.
                try:
                    first = await anext(upstream)
                except StopAsyncIteration:
                    raise invalid_upstream() from None
                events = self._events(first, upstream, started, selected_chunks=None)
                try:
                    yield events
                finally:
                    await events.aclose()
            finally:
                await upstream.aclose()

    async def _prepare_request(
        self, body: ChatRequest, user: AuthenticatedUser | None
    ) -> tuple[
        str,
        list[dict[str, str]] | None,
        list[RetrievedChunk] | None,
        str | None,
    ]:
        mode = body.resolved_mode()
        if mode == "general":
            if not body.history or self.rag is None:
                return mode, None, None, None
            return (
                mode,
                self.rag.prepare_general_messages(body.message, body.history),
                None,
                None,
            )

        if mode == "library":
            if self.rag is None:
                return mode, None, None, None
            msgs = self.rag.prepare_library_messages(
                body.message, body.history, body.library_context
            )
            return mode, msgs, None, None

        # Document-grounded mode requires auth, DocumentService, and RagOrchestrator.
        if user is None:
            raise unauthorized("Sign in to ask questions about uploaded documents.")
        if self.documents is None or self.rag is None:
            raise APIError(
                "documents_unavailable",
                "Document retrieval service is not available.",
                503,
            )

        docs = await self.documents.authorize_documents(
            user.id, body.document_ids, conversation_id=body.conversation_id
        )
        doc_ids = [doc.id for doc in docs]
        retrieved = await self.documents.search(
            user.id,
            body.message,
            document_ids=doc_ids,
            limit=10,
        )
        all_chunks = (
            await self.documents.get_chunks_for_summary(user.id, doc_ids)
            if is_summarization_query(body.message)
            else None
        )
        prepared = await self.rag.prepare_document_prompt(
            message=body.message,
            document_ids=doc_ids,
            retrieved=retrieved,
            all_doc_chunks=all_chunks,
            history=body.history,
        )
        return mode, prepared.messages, prepared.selected_chunks, prepared.direct_answer

    async def chat_request(
        self, body: ChatRequest, user: AuthenticatedUser | None = None
    ) -> ChatResponse:
        mode = body.resolved_mode()
        if mode == "general" and not body.history:
            return await self.chat(body.message)

        with self.gate.slot():
            started = perf_counter()
            (
                resolved_mode,
                messages,
                selected_chunks,
                direct_answer,
            ) = await self._prepare_request(body, user)
            if direct_answer is not None:
                return ChatResponse(
                    answer=direct_answer,
                    model=self.ollama.settings.ollama_model,
                    statistics=TokenStatistics(),
                    duration_ms=round((perf_counter() - started) * 1000, 3),
                    done_reason="stop",
                    mode=resolved_mode,
                    citations=[],
                )
            if messages is None:
                frame = await self.ollama.chat(body.message)
            else:
                frame = await self.ollama.chat_messages(messages)
            citations = (
                build_validated_citations(frame.message.content, selected_chunks)
                if selected_chunks
                else []
            )
            return ChatResponse(
                answer=frame.message.content,
                model=frame.model,
                statistics=frame.statistics(),
                duration_ms=round((perf_counter() - started) * 1000, 3),
                done_reason=frame.done_reason,
                mode=resolved_mode,
                citations=citations,
            )

    @asynccontextmanager
    async def stream_request(
        self, body: ChatRequest, user: AuthenticatedUser | None = None
    ) -> AsyncIterator[AsyncIterator[str]]:
        mode = body.resolved_mode()
        if mode == "general" and not body.history:
            async with self.stream(body.message) as events:
                yield events
            return

        with self.gate.slot():
            started = perf_counter()
            _, messages, selected_chunks, direct_answer = await self._prepare_request(
                body, user
            )
            if direct_answer is not None:
                yield self._direct_events(direct_answer, started)
                return

            upstream = (
                self.ollama.stream(body.message)
                if messages is None
                else self.ollama.stream_messages(messages)
            )
            try:
                try:
                    first = await anext(upstream)
                except StopAsyncIteration:
                    raise invalid_upstream() from None
                events = self._events(
                    first, upstream, started, selected_chunks=selected_chunks
                )
                try:
                    yield events
                finally:
                    await events.aclose()
            finally:
                await upstream.aclose()

    async def _direct_events(self, text: str, started: float) -> AsyncIterator[str]:
        model = self.ollama.settings.ollama_model
        yield sse("token", {"text": text, "model": model})
        yield sse(
            "done",
            {
                "model": model,
                "statistics": TokenStatistics().model_dump(),
                "duration_ms": round((perf_counter() - started) * 1000, 3),
                "done_reason": "stop",
            },
        )

    async def _events(
        self,
        frame: OllamaFrame,
        upstream: AsyncIterator[OllamaFrame],
        started: float,
        *,
        selected_chunks: list[RetrievedChunk] | None,
    ) -> AsyncIterator[str]:
        model = frame.model
        accumulated: list[str] = []
        try:
            while True:
                if frame.model != model:
                    raise invalid_upstream()
                if frame.message.content:
                    if selected_chunks:
                        accumulated.append(frame.message.content)
                    yield sse(
                        "token", {"text": frame.message.content, "model": frame.model}
                    )
                if frame.done:
                    if selected_chunks:
                        citations = build_validated_citations(
                            "".join(accumulated), selected_chunks
                        )
                        if citations:
                            yield sse(
                                "citation",
                                {
                                    "citations": [
                                        item.model_dump() for item in citations
                                    ]
                                },
                            )
                    yield sse(
                        "done",
                        {
                            "model": frame.model,
                            "statistics": frame.statistics().model_dump(),
                            "duration_ms": round((perf_counter() - started) * 1000, 3),
                            "done_reason": frame.done_reason,
                        },
                    )
                    return
                try:
                    frame = await anext(upstream)
                except StopAsyncIteration:
                    raise invalid_upstream() from None
        except APIError as exc:
            yield sse("error", exc.body())
        except Exception:
            logger.exception("Unexpected streaming failure")
            yield sse(
                "error",
                {
                    "error": {
                        "code": "internal_error",
                        "message": "The request could not be completed.",
                    }
                },
            )
