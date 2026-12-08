import asyncio
from collections.abc import Coroutine
from typing import Any, TypeVar

from starlette.requests import ClientDisconnect
from starlette.responses import StreamingResponse
from starlette.types import Receive, Scope, Send

from chitti_ai.core.auth import AuthenticatedUser
from chitti_ai.schemas.chat import ChatRequest
from chitti_ai.services.chat import ChatService

T = TypeVar("T")


async def until_disconnect(work: Coroutine[Any, Any, T], receive: Receive) -> T:
    """Cancel work promptly even if no response bytes are currently being sent."""

    async def listen() -> None:
        while (await receive())["type"] != "http.disconnect":
            pass

    operation = asyncio.create_task(work)
    listener = asyncio.create_task(listen())
    try:
        finished, _ = await asyncio.wait(
            (operation, listener), return_when=asyncio.FIRST_COMPLETED
        )
        if operation in finished:
            return operation.result()
        listener.result()
        raise ClientDisconnect()
    finally:
        operation.cancel()
        listener.cancel()
        await asyncio.gather(operation, listener, return_exceptions=True)


class ChatStreamingResponse(StreamingResponse):
    def __init__(
        self,
        service: ChatService,
        body: ChatRequest | str,
        user: AuthenticatedUser | None = None,
    ) -> None:
        super().__init__(
            content=iter(()),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )
        self.service = service
        self.body = body
        self.user = user

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        async def respond() -> None:
            # This context owns both the slot and upstream response, including failures
            # before the first byte and disconnects while Ollama is still generating.
            stream_ctx = (
                self.service.stream(self.body)
                if isinstance(self.body, str)
                else self.service.stream_request(self.body, self.user)
            )
            async with stream_ctx as events:
                self.body_iterator = events
                await self.stream_response(send)

        try:
            await until_disconnect(respond(), receive)
        except (ClientDisconnect, OSError):
            return
