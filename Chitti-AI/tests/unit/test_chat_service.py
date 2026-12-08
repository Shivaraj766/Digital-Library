import asyncio
from unittest.mock import AsyncMock

import pytest

from chitti_ai.core.errors import APIError
from chitti_ai.schemas.chat import OllamaFrame
from chitti_ai.services.chat import ChatService
from tests.helpers import frame, parse_sse


async def test_chat_returns_statistics_and_timing():
    ollama = AsyncMock()
    ollama.chat.return_value = OllamaFrame.model_validate(
        frame(prompt_eval_count=4, eval_count=6, total_duration=100)
    )
    service = ChatService(ollama, 1)
    result = await service.chat("test")
    assert result.answer == "Synthetic test answer"
    assert result.statistics.total_tokens == 10
    assert result.statistics.total_duration_ns == 100
    assert result.duration_ms >= 0
    assert service.gate.active == 0


async def test_busy_rejected_without_queue_and_cancellation_releases_slot():
    entered = asyncio.Event()

    async def slow(_):
        entered.set()
        await asyncio.Event().wait()

    ollama = AsyncMock()
    ollama.chat.side_effect = slow
    service = ChatService(ollama, 1)
    first = asyncio.create_task(service.chat("first"))
    await asyncio.wait_for(entered.wait(), 1)
    try:
        with pytest.raises(APIError) as error:
            await service.chat("second")
        assert error.value.status_code == 429
        assert ollama.chat.call_count == 1
    finally:
        first.cancel()
        with pytest.raises(asyncio.CancelledError):
            await first
    assert service.gate.active == 0
    ollama.chat.side_effect = None
    ollama.chat.return_value = OllamaFrame.model_validate(frame())
    assert (await service.chat("retry")).answer


async def test_failure_releases_slot():
    ollama = AsyncMock()
    ollama.chat.side_effect = APIError("test", "Safe test failure", 502)
    service = ChatService(ollama, 1)
    with pytest.raises(APIError):
        await service.chat("test")
    assert service.gate.active == 0


async def test_stream_holds_slot_and_closes_on_abandonment():
    closed = asyncio.Event()

    class Ollama:
        async def stream(self, _):
            try:
                yield OllamaFrame.model_validate(
                    frame("a\nevent: injected", done=False)
                )
                await asyncio.Event().wait()
            finally:
                closed.set()

    service = ChatService(Ollama(), 1)
    async with service.stream("test") as events:
        event = parse_sse(await anext(events))[0]
        assert event[0] == "token"
        assert event[1]["text"] == "a\nevent: injected"
        assert service.gate.active == 1
        with pytest.raises(APIError):
            await service.chat("busy")
    assert closed.is_set()
    assert service.gate.active == 0
