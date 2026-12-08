import httpx
import pytest

from chitti_ai.app import create_app
from chitti_ai.core.config import Settings
from tests.helpers import parse_sse


@pytest.mark.live
async def test_installed_chitti_model():
    """Opt-in only. Failure is a real failure, never silently skipped on an outage."""
    settings = Settings(_env_file=None, max_new_tokens=32)
    app = create_app(settings)
    async with (
        app.router.lifespan_context(app),
        httpx.AsyncClient(
            transport=httpx.ASGITransport(app), base_url="http://testserver"
        ) as client,
    ):
        assert (await client.get("/health")).status_code == 200
        ready = await client.get("/ready")
        assert ready.status_code == 200, ready.text
        assert ready.json()["model"] == "chitti:v0.1"
        response = await client.post(
            "/v1/chat", json={"message": "Reply with just the number: what is 2 + 2?"}
        )
        assert response.status_code == 200, response.text
        answer = response.json()
        assert answer["model"] == "chitti:v0.1"
        assert answer["answer"].strip()
        assert answer["statistics"]["completion_tokens"] > 0
        print("Live chat:", answer)
        response = await client.post(
            "/v1/chat/stream", json={"message": "Count from one to five briefly."}
        )
        assert response.status_code == 200, response.text
        events = parse_sse(response.text)
        assert events[-1][0] == "done"
        assert all(event != "error" for event, _ in events)
        assert any(event == "token" and data["text"] for event, data in events)
        assert events[-1][1]["model"] == "chitti:v0.1"
        print("Live stream:", events[-1][1])
