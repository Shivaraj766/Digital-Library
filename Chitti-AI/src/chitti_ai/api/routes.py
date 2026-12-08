from typing import Annotated

from fastapi import APIRouter, File, Form, Query, Request, UploadFile

from chitti_ai.api.transport import ChatStreamingResponse, until_disconnect
from chitti_ai.core.auth import AuthenticatedUser
from chitti_ai.core.errors import payload_too_large
from chitti_ai.schemas.chat import ChatRequest, ChatResponse
from chitti_ai.schemas.documents import (
    DocumentDeleteResponse,
    DocumentListResponse,
    DocumentResponse,
    DocumentSearchRequest,
    DocumentSearchResponse,
    DocumentSearchResult,
)
from chitti_ai.schemas.errors import ErrorResponse

router = APIRouter()
CHAT_ERRORS = {
    status: {"model": ErrorResponse}
    for status in (401, 404, 409, 422, 429, 500, 502, 503, 504)
}
DOC_ERRORS = {
    status: {"model": ErrorResponse}
    for status in (401, 403, 404, 409, 413, 415, 422, 500, 502, 503, 504)
}


async def _read_bounded(upload: UploadFile, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload.read(256 * 1024)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            limit_mb = max(1, round(max_bytes / (1024 * 1024)))
            raise payload_too_large(
                f"File exceeds the maximum allowed size of {limit_mb} MB."
            )
        chunks.append(chunk)
    return b"".join(chunks)


async def _require_user(request: Request) -> AuthenticatedUser:
    return await request.app.state.auth.authenticate(request)


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready", responses={503: {"model": ErrorResponse}})
async def ready(request: Request) -> dict[str, str]:
    await request.app.state.ollama.ready()
    return {"status": "ready", "model": request.app.state.settings.ollama_model}


@router.post("/v1/chat", response_model=ChatResponse, responses=CHAT_ERRORS)
async def chat(body: ChatRequest, request: Request) -> ChatResponse:
    user = await request.app.state.auth.authenticate_optional(request)
    return await until_disconnect(
        request.app.state.chat.chat_request(body, user), request.receive
    )


@router.post(
    "/v1/chat/stream",
    status_code=200,
    response_class=ChatStreamingResponse,
    responses={
        **CHAT_ERRORS,
        200: {"content": {"text/event-stream": {"schema": {"type": "string"}}}},
    },
)
async def stream(body: ChatRequest, request: Request) -> ChatStreamingResponse:
    user = await request.app.state.auth.authenticate_optional(request)
    return ChatStreamingResponse(request.app.state.chat, body, user)


@router.post(
    "/v1/documents/upload",
    status_code=201,
    response_model=DocumentResponse,
    responses=DOC_ERRORS,
)
async def upload_document(
    request: Request,
    file: Annotated[UploadFile, File()],
    conversation_id: Annotated[str | None, Form()] = None,
    wait: Annotated[bool, Form()] = False,
) -> DocumentResponse:
    user = await _require_user(request)
    try:
        raw_bytes = await _read_bounded(
            file, request.app.state.settings.max_upload_bytes
        )
    finally:
        await file.close()
    record = await request.app.state.documents.upload_and_index(
        user_id=user.id,
        filename=file.filename,
        raw_bytes=raw_bytes,
        conversation_id=conversation_id,
        wait=wait,
    )
    return DocumentResponse.from_record(record)


@router.get(
    "/v1/documents",
    response_model=DocumentListResponse,
    responses=DOC_ERRORS,
)
async def list_documents(
    request: Request,
    conversation_id: Annotated[str | None, Query(max_length=128)] = None,
) -> DocumentListResponse:
    user = await _require_user(request)
    docs = await request.app.state.documents.list_documents(
        user.id, conversation_id=conversation_id
    )
    return DocumentListResponse(
        documents=[DocumentResponse.from_record(doc) for doc in docs],
        max_upload_bytes=request.app.state.settings.max_upload_bytes,
        max_documents_per_conversation=request.app.state.settings.max_documents_per_conversation,
    )


@router.get(
    "/v1/documents/{document_id}",
    response_model=DocumentResponse,
    responses=DOC_ERRORS,
)
async def get_document(document_id: str, request: Request) -> DocumentResponse:
    user = await _require_user(request)
    doc = await request.app.state.documents.get_document(user.id, document_id)
    return DocumentResponse.from_record(doc)


@router.delete(
    "/v1/documents/{document_id}",
    response_model=DocumentDeleteResponse,
    responses=DOC_ERRORS,
)
async def delete_document(document_id: str, request: Request) -> DocumentDeleteResponse:
    user = await _require_user(request)
    await request.app.state.documents.delete_document(user.id, document_id)
    return DocumentDeleteResponse(deleted=True, id=document_id)


@router.post(
    "/v1/documents/search",
    response_model=DocumentSearchResponse,
    responses=DOC_ERRORS,
)
async def search_documents(
    body: DocumentSearchRequest, request: Request
) -> DocumentSearchResponse:
    user = await _require_user(request)
    chunks = await until_disconnect(
        request.app.state.documents.search(
            user.id,
            body.query,
            document_ids=body.document_ids or None,
            limit=body.limit,
        ),
        request.receive,
    )
    return DocumentSearchResponse(
        query=body.query,
        results=[
            DocumentSearchResult(
                chunk_id=chunk.chunk_id,
                document_id=chunk.document_id,
                document_name=chunk.document_name,
                chunk_index=chunk.chunk_index,
                locator_type=chunk.locator_type,
                page_number=chunk.page_number,
                slide_number=chunk.slide_number,
                section_id=chunk.section_id,
                locator_label=chunk.locator_label,
                excerpt=chunk.content,
                token_count=chunk.token_count,
                semantic_score=chunk.semantic_score,
                keyword_score=chunk.keyword_score,
                score=chunk.score,
            )
            for chunk in chunks
        ],
    )
