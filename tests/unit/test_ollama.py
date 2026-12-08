import asyncio
import json

import httpx
import pytest

from chitti_ai.core.errors import APIError
from chitti_ai.integrations.ollama import OllamaClient
from tests.helpers import frame, ndjson


async def test_chat_payload_and_actual_model(settings):
    def handler(request):
        assert request.url.path == "/api/chat"
        payload = json.loads(request.content)
        assert payload == {
            "model": "chitti:v0.1",
            "stream": False,
            "think": False,
            "messages": [{"role": "user", "content": "test"}],
            "options": {"temperature": 0.3, "num_ctx": 2048, "num_predict": 512},
        }
        return httpx.Response(200, json=frame(model="actual:model", eval_count=2))

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="http://ollama"
    ) as http:
        result = await OllamaClient(http, settings).chat("test")
    assert result.model == "actual:model"
    assert result.statistics().completion_tokens == 2
    assert result.statistics().prompt_tokens is None
    assert result.statistics().total_tokens is None


@pytest.mark.parametrize(
    "status,code",
    [
        (404, "model_unavailable"),
        (503, "ollama_unavailable"),
        (429, "ollama_unavailable"),
        (500, "upstream_error"),
    ],
)
async def test_http_errors_are_sanitized(settings, status, code):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(
            lambda _: httpx.Response(status, text="SECRET upstream internals")
        ),
        base_url="http://ollama",
    ) as http:
        with pytest.raises(APIError) as error:
            await OllamaClient(http, settings).chat("test")
    assert error.value.code == code
    assert "SECRET" not in str(error.value)


@pytest.mark.parametrize(
    "exception,code",
    [
        (httpx.ConnectError, "ollama_unavailable"),
        (httpx.ReadTimeout, "inference_timeout"),
        (httpx.ReadError, "upstream_error"),
    ],
)
async def test_transport_errors(settings, exception, code):
    def handler(request):
        raise exception("SECRET", request=request)

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="http://ollama"
    ) as http:
        with pytest.raises(APIError) as error:
            await OllamaClient(http, settings).chat("test")
    assert error.value.code == code
    assert "SECRET" not in str(error.value)


@pytest.mark.parametrize(
    "payload",
    [
        {},
        [],
        frame(done=False),
        frame(eval_count=-1),
        frame(eval_count=True),
        frame(message={"role": "assistant"}),
        frame(done="true"),
        {"error": "SECRET"},
    ],
)
async def test_invalid_response(settings, payload):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload)),
        base_url="http://ollama",
    ) as http:
        with pytest.raises(APIError):
            await OllamaClient(http, settings).chat("test")


async def test_stream_decodes_frames_and_closes(settings):
    response = httpx.Response(
        200, text=ndjson(frame("a", done=False), frame("", eval_count=1))
    )
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: response), base_url="http://ollama"
    ) as http:
        frames = [item async for item in OllamaClient(http, settings).stream("test")]
    assert [item.message.content for item in frames] == ["a", ""]
    assert frames[-1].done
    assert response.is_closed


@pytest.mark.parametrize(
    "content", ["", "not-json\n", ndjson(frame("partial", done=False))]
)
async def test_stream_requires_valid_terminal_frame(settings, content):
    response = httpx.Response(200, text=content)
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: response), base_url="http://ollama"
    ) as http:
        with pytest.raises(APIError) as error:
            _ = [item async for item in OllamaClient(http, settings).stream("test")]
    assert error.value.code == "invalid_upstream_response"
    assert response.is_closed


async def test_absolute_timeout(settings):
    async def handler(request):
        await asyncio.sleep(1)
        return httpx.Response(200, json=frame())

    settings = settings.model_copy(update={"ollama_timeout": 0.01})
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(handler), base_url="http://ollama"
    ) as http:
        with pytest.raises(APIError) as error:
            await OllamaClient(http, settings).chat("test")
    assert error.value.status_code == 504


@pytest.mark.parametrize(
    "payload",
    [{}, {"models": []}, {"models": [1]}, {"models": [{"name": "qwen3:1.7b"}]}],
)
async def test_readiness_requires_exact_model(settings, payload):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload)),
        base_url="http://ollama",
    ) as http:
        with pytest.raises(APIError) as error:
            await OllamaClient(http, settings).ready()
    assert error.value.status_code == 503
