import json
from contextlib import asynccontextmanager

import httpx

from chitti_ai.app import create_app


def frame(text="Synthetic test answer", *, done=True, **kwargs):
    return {
        "model": "chitti:v0.1",
        "message": {"role": "assistant", "content": text},
        "done": done,
        **kwargs,
    }


def ndjson(*frames):
    return "\n".join(json.dumps(item) for item in frames) + "\n"


def default_handler(request):
    if request.url.path == "/api/tags":
        return httpx.Response(200, json={"models": [{"name": "chitti:v0.1"}]})
    payload = json.loads(request.content)
    if payload["stream"]:
        return httpx.Response(
            200,
            text=ndjson(
                frame("Synthetic ", done=False),
                frame("test answer", done=False),
                frame("", eval_count=3, prompt_eval_count=5, done_reason="stop"),
            ),
        )
    return httpx.Response(200, json=frame(eval_count=3, prompt_eval_count=5))


@asynccontextmanager
async def backend(settings, handler=default_handler):
    app = create_app(settings, transport=httpx.MockTransport(handler))
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://testserver"
        ) as client:
            yield client, app


def parse_sse(text):
    events = []
    for block in text.strip().split("\n\n"):
        event, data = block.split("\n", 1)
        events.append(
            (event.removeprefix("event: "), json.loads(data.removeprefix("data: ")))
        )
    return events
