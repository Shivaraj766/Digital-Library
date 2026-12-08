import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.requests import ClientDisconnect

from chitti_ai.api.routes import router
from chitti_ai.core.auth import AuthService
from chitti_ai.core.config import Settings
from chitti_ai.core.errors import APIError
from chitti_ai.documents.store import SQLiteDocumentStore, SupabaseDocumentStore
from chitti_ai.integrations.ollama import OllamaClient
from chitti_ai.services.chat import ChatService
from chitti_ai.services.documents import DocumentService
from chitti_ai.services.rag import LibraryKnowledgeService, RagOrchestrator

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    transport: httpx.AsyncBaseTransport | None = None,
    auth_transport: httpx.AsyncBaseTransport | None = None,
) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        # Leave one connection available for readiness during inference.
        async with (
            httpx.AsyncClient(
                base_url=str(settings.ollama_base_url),
                timeout=httpx.Timeout(settings.ollama_timeout, connect=5, pool=1),
                limits=httpx.Limits(
                    max_connections=settings.max_concurrent_requests + 2,
                    max_keepalive_connections=settings.max_concurrent_requests + 2,
                ),
                trust_env=False,
                follow_redirects=False,
                transport=transport,
            ) as http,
            httpx.AsyncClient(
                timeout=httpx.Timeout(15, connect=5, pool=2),
                trust_env=False,
                follow_redirects=False,
                transport=auth_transport,
            ) as external_http,
        ):
            app.state.settings = settings
            app.state.ollama = OllamaClient(http, settings)
            app.state.auth = AuthService(settings, external_http)
            logger.info(
                "Authentication verifiers configured: service=%s supabase=%s local=%s",
                bool(settings.backend_shared_secret),
                bool(
                    settings.supabase_url
                    and (
                        settings.supabase_publishable_key
                        or settings.supabase_jwt_secret
                    )
                ),
                bool(settings.local_auth_secret),
            )

            if settings.uses_supabase_storage():
                store = SupabaseDocumentStore(settings, external_http)
            else:
                store = SQLiteDocumentStore(
                    settings.data_dir, settings.resolved_database_path()
                )

            documents = DocumentService(settings, store, app.state.ollama)
            await documents.startup()
            library = LibraryKnowledgeService(settings.syllabus_data_path)
            rag = RagOrchestrator(settings, app.state.ollama, library)

            app.state.documents = documents
            app.state.rag = rag
            app.state.chat = ChatService(
                app.state.ollama,
                settings.max_concurrent_requests,
                documents=documents,
                rag=rag,
            )
            try:
                yield
            finally:
                await documents.shutdown()

    app = FastAPI(title="Chitti AI", version="0.2.0", lifespan=lifespan)
    app.include_router(router)

    @app.exception_handler(APIError)
    async def api_error(_: Request, exc: APIError) -> JSONResponse:
        headers = {"Retry-After": "1"} if exc.status_code == 429 else None
        return JSONResponse(exc.body(), status_code=exc.status_code, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Do not echo user messages, parser context, or arbitrary exception values.
        return JSONResponse(
            {
                "error": {
                    "code": "invalid_request",
                    "message": (
                        "Provide a valid JSON or multipart request "
                        "matching the API schema."
                    ),
                }
            },
            status_code=422,
        )

    @app.exception_handler(ClientDisconnect)
    async def disconnected(_: Request, exc: ClientDisconnect) -> Response:
        return Response(status_code=499)

    @app.exception_handler(Exception)
    async def unexpected(_: Request, exc: Exception) -> JSONResponse:
        logger.error("Unhandled application failure", exc_info=exc)
        return JSONResponse(
            {
                "error": {
                    "code": "internal_error",
                    "message": "The request could not be completed.",
                }
            },
            status_code=500,
        )

    return app
