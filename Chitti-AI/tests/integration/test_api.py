import asyncio

import httpx
import pytest

from chitti_ai.app import create_app
from tests.helpers import backend, default_handler, frame, ndjson, parse_sse


async def test_health_readiness_chat_and_stream(settings):
    async with backend(settings) as (client, app):
        assert (await client.get("/health")).json() == {"status": "ok"}
        assert (await client.get("/ready")).json() == {
            "status": "ready",
            "model": "chitti:v0.1",
        }
        chat = await client.post("/v1/chat", json={"message": "test"})
        assert chat.status_code == 200
        assert chat.json()["answer"] == "Synthetic test answer"
        assert chat.json()["statistics"]["total_tokens"] == 8
        assert chat.json()["duration_ms"] >= 0
        response = await client.post("/v1/chat/stream", json={"message": "test"})
        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")
        assert response.headers["x-accel-buffering"] == "no"
        events = parse_sse(response.text)
        assert [event for event, _ in events] == ["token", "token", "done"]
        assert events[-1][1]["statistics"]["total_tokens"] == 8
        assert app.state.chat.gate.active == 0
        http = app.state.ollama.http
    assert http.is_closed


async def test_openapi_and_no_cors(settings):
    async with backend(settings) as (client, _):
        response = await client.get(
            "/openapi.json", headers={"Origin": "https://example.com"}
        )
        assert response.status_code == 200
        assert "/v1/chat/stream" in response.json()["paths"]
        for path in ("/v1/chat", "/v1/chat/stream"):
            errors = response.json()["paths"][path]["post"]["responses"]
            schema = errors["422"]["content"]["application/json"]["schema"]
            assert schema["$ref"].endswith("/ErrorResponse")
        assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize("path", ["/v1/chat", "/v1/chat/stream"])
@pytest.mark.parametrize(
    "body", [{}, {"message": " "}, {"message": 1}, {"message": "test", "other": True}]
)
async def test_invalid_requests(settings, path, body):
    async with backend(settings) as (client, _):
        response = await client.post(path, json=body)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "invalid_request"


async def test_malformed_json_is_sanitized(settings):
    async with backend(settings) as (client, _):
        response = await client.post(
            "/v1/chat",
            content="SECRET invalid JSON",
            headers={"Content-Type": "application/json"},
        )
    assert response.status_code == 422
    assert "SECRET" not in response.text


async def test_health_survives_ollama_outage(settings):
    def unavailable(request):
        raise httpx.ConnectError("SECRET config", request=request)

    async with backend(settings, unavailable) as (client, _):
        assert (await client.get("/health")).status_code == 200
        response = await client.get("/ready")
        assert response.status_code == 503
        assert "SECRET" not in response.text


@pytest.mark.parametrize("path", ["/v1/chat", "/v1/chat/stream"])
@pytest.mark.parametrize("status,expected", [(404, 503), (500, 502)])
async def test_early_upstream_errors_use_http_status(settings, path, status, expected):
    async with backend(settings, lambda _: httpx.Response(status, text="SECRET")) as (
        client,
        app,
    ):
        response = await client.post(path, json={"message": "test"})
        assert response.status_code == expected
        assert "SECRET" not in response.text
        assert app.state.chat.gate.active == 0


@pytest.mark.parametrize(
    "tail,code",
    [
        ("", "invalid_upstream_response"),
        ("not json\n", "invalid_upstream_response"),
        ('{"error":"SECRET internal failure"}\n', "upstream_error"),
        (ndjson(frame("", model="unexpected:model")), "invalid_upstream_response"),
    ],
)
async def test_late_stream_failure_emits_error_without_done(settings, tail, code):
    content = ndjson(frame("partial", done=False)) + tail
    async with backend(settings, lambda _: httpx.Response(200, text=content)) as (
        client,
        app,
    ):
        response = await client.post("/v1/chat/stream", json={"message": "test"})
        assert response.status_code == 200
        events = parse_sse(response.text)
        assert [event for event, _ in events] == ["token", "error"]
        assert events[-1][1]["error"]["code"] == code
        assert "SECRET" not in response.text
        assert app.state.chat.gate.active == 0


async def test_busy_response_and_retry(settings):
    entered = asyncio.Event()
    release = asyncio.Event()

    async def handler(request):
        if request.url.path == "/api/chat":
            entered.set()
            await release.wait()
        return default_handler(request)

    async with backend(settings, handler) as (client, app):
        first = asyncio.create_task(client.post("/v1/chat", json={"message": "first"}))
        try:
            await asyncio.wait_for(entered.wait(), 1)
            busy = await client.post("/v1/chat/stream", json={"message": "second"})
            assert busy.status_code == 429
            assert busy.headers["retry-after"] == "1"
            assert (await client.get("/ready")).status_code == 200
        finally:
            release.set()
            await first
        assert app.state.chat.gate.active == 0
        assert (
            await client.post("/v1/chat", json={"message": "retry"})
        ).status_code == 200


@pytest.mark.parametrize("stream", [False, True])
async def test_disconnect_cancels_before_first_token(settings, stream):
    entered = asyncio.Event()
    cancelled = asyncio.Event()

    async def handler(request):
        entered.set()
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()

    app = create_app(settings, transport=httpx.MockTransport(handler))
    body_sent = False

    async def receive():
        nonlocal body_sent
        if not body_sent:
            body_sent = True
            return {
                "type": "http.request",
                "body": b'{"message":"test"}',
                "more_body": False,
            }
        await entered.wait()
        return {"type": "http.disconnect"}

    async def send(message):
        pass

    path = "/v1/chat/stream" if stream else "/v1/chat"
    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.4"},
        "method": "POST",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "headers": [(b"content-type", b"application/json")],
        "scheme": "http",
        "server": ("test", 80),
        "client": ("test", 1),
        "http_version": "1.1",
    }
    async with app.router.lifespan_context(app):
        await asyncio.wait_for(app(scope, receive, send), 1)
        assert cancelled.is_set()
        assert app.state.chat.gate.active == 0


async def test_stream_disconnect_closes_upstream_after_token(settings):
    sent_token = asyncio.Event()
    closed = asyncio.Event()

    class SlowStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield ndjson(frame("first", done=False)).encode()
            await asyncio.Event().wait()

        async def aclose(self):
            closed.set()

    app = create_app(
        settings,
        transport=httpx.MockTransport(
            lambda _: httpx.Response(200, stream=SlowStream())
        ),
    )
    body_sent = False

    async def receive():
        nonlocal body_sent
        if not body_sent:
            body_sent = True
            return {
                "type": "http.request",
                "body": b'{"message":"test"}',
                "more_body": False,
            }
        await sent_token.wait()
        return {"type": "http.disconnect"}

    async def send(message):
        if message["type"] == "http.response.body" and b"event: token" in message.get(
            "body", b""
        ):
            sent_token.set()

    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.4"},
        "method": "POST",
        "path": "/v1/chat/stream",
        "query_string": b"",
        "headers": [(b"content-type", b"application/json")],
        "scheme": "http",
        "server": ("test", 80),
        "client": ("test", 1),
        "http_version": "1.1",
    }
    async with app.router.lifespan_context(app):
        await asyncio.wait_for(app(scope, receive, send), 1)
        assert sent_token.is_set()
        assert closed.is_set()
        assert app.state.chat.gate.active == 0


@pytest.mark.parametrize("stream", [False, True])
async def test_timeout_before_headers(settings, stream):
    async def handler(_):
        await asyncio.sleep(1)
        return httpx.Response(200, json=frame())

    settings = settings.model_copy(update={"ollama_timeout": 0.01})
    async with backend(settings, handler) as (client, app):
        path = "/v1/chat/stream" if stream else "/v1/chat"
        response = await client.post(path, json={"message": "test"})
        assert response.status_code == 504
        assert app.state.chat.gate.active == 0


async def test_timeout_after_first_token(settings):
    closed = asyncio.Event()

    class SlowStream(httpx.AsyncByteStream):
        async def __aiter__(self):
            yield ndjson(frame("first", done=False)).encode()
            await asyncio.sleep(1)

        async def aclose(self):
            closed.set()

    settings = settings.model_copy(update={"ollama_timeout": 0.01})
    async with backend(
        settings, lambda _: httpx.Response(200, stream=SlowStream())
    ) as (client, app):
        response = await client.post("/v1/chat/stream", json={"message": "test"})
        events = parse_sse(response.text)
        assert events[-1][0] == "error"
        assert events[-1][1]["error"]["code"] == "inference_timeout"
        assert app.state.chat.gate.active == 0
    assert closed.is_set()


async def test_unexpected_failure_does_not_leak_exception(settings):
    def fail(_):
        raise RuntimeError("SECRET internal configuration")

    app = create_app(settings, transport=httpx.MockTransport(fail))
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app, raise_app_exceptions=False),
            base_url="http://testserver",
        ) as client,
    ):
        response = await client.post("/v1/chat", json={"message": "test"})
        assert response.status_code == 500
        assert response.json()["error"]["code"] == "internal_error"
        assert "SECRET" not in response.text
        assert app.state.chat.gate.active == 0
