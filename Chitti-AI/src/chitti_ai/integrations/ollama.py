import asyncio
import json
import math
from collections.abc import AsyncIterator

import httpx
from pydantic import ValidationError

from chitti_ai.core.config import Settings
from chitti_ai.core.errors import (
    APIError,
    embed_model_unavailable,
    invalid_upstream,
    timed_out,
    unavailable,
)
from chitti_ai.schemas.chat import OllamaFrame


class OllamaClient:
    def __init__(self, http: httpx.AsyncClient, settings: Settings) -> None:
        self.http = http
        self.settings = settings

    def _payload(
        self,
        messages: list[dict[str, str]],
        *,
        stream: bool,
        num_predict: int | None = None,
    ) -> dict:
        return {
            "model": self.settings.ollama_model,
            "messages": messages,
            "stream": stream,
            "think": False,
            "options": {
                "temperature": self.settings.temperature,
                "num_ctx": self.settings.context_length,
                "num_predict": (
                    self.settings.max_new_tokens if num_predict is None else num_predict
                ),
            },
        }

    @staticmethod
    def _check_status(response: httpx.Response, *, is_embed: bool = False) -> None:
        if response.status_code == 404:
            if is_embed:
                raise embed_model_unavailable()
            raise APIError(
                "model_unavailable", "The configured AI model is unavailable.", 503
            )
        if response.status_code in (429, 503):
            raise unavailable()
        if not response.is_success:
            raise APIError(
                "upstream_error", "The AI service could not complete the request.", 502
            )

    @staticmethod
    def _frame(data: object) -> OllamaFrame:
        if isinstance(data, dict) and "error" in data:
            raise APIError(
                "upstream_error", "The AI service could not complete the request.", 502
            )
        try:
            return OllamaFrame.model_validate(data)
        except ValidationError:
            raise invalid_upstream() from None

    async def list_models(self) -> set[str]:
        try:
            async with asyncio.timeout(min(5, self.settings.ollama_timeout)):
                response = await self.http.get("/api/tags")
                if not response.is_success:
                    raise unavailable()
                data = response.json()
                models = data.get("models") if isinstance(data, dict) else None
                if not isinstance(models, list) or not all(
                    isinstance(m, dict) for m in models
                ):
                    raise unavailable()
                names: set[str] = set()
                for m in models:
                    for key in ("name", "model"):
                        val = m.get(key)
                        if isinstance(val, str) and val:
                            names.add(val)
                return names
        except (httpx.HTTPError, TimeoutError, ValueError):
            raise unavailable() from None

    async def ready(self) -> None:
        names = await self.list_models()
        if self.settings.ollama_model not in names:
            raise APIError(
                "model_unavailable",
                "The configured AI model is unavailable.",
                503,
            )

    async def embed_ready(self) -> bool:
        try:
            names = await self.list_models()
        except APIError:
            return False
        target = self.settings.embed_model
        return target in names or f"{target}:latest" in names

    async def embed(
        self, texts: list[str], *, model: str | None = None
    ) -> list[list[float]]:
        if not texts:
            return []
        target_model = model or self.settings.embed_model
        payload = {"model": target_model, "input": texts, "truncate": True}
        try:
            async with asyncio.timeout(self.settings.embed_timeout):
                response = await self.http.post("/api/embed", json=payload)
                self._check_status(response, is_embed=True)
                data = response.json()
        except APIError:
            raise
        except (httpx.TimeoutException, TimeoutError):
            raise timed_out() from None
        except httpx.ConnectError:
            raise unavailable() from None
        except httpx.HTTPError:
            raise APIError(
                "upstream_error", "Communication with the AI service failed.", 502
            ) from None
        except (ValueError, UnicodeError):
            raise invalid_upstream() from None

        if not isinstance(data, dict) or "error" in data:
            raise invalid_upstream()
        raw_embeddings = data.get("embeddings")
        if not isinstance(raw_embeddings, list) or len(raw_embeddings) != len(texts):
            raise invalid_upstream()

        validated: list[list[float]] = []
        expected_dim: int | None = self.settings.expected_embed_dimension
        for vec in raw_embeddings:
            if not isinstance(vec, list) or not vec:
                raise invalid_upstream()
            floats: list[float] = []
            for item in vec:
                if isinstance(item, bool) or not isinstance(item, (int, float)):
                    raise invalid_upstream()
                val = float(item)
                if not math.isfinite(val):
                    raise invalid_upstream()
                floats.append(val)
            if expected_dim is None:
                expected_dim = len(floats)
            elif len(floats) != expected_dim:
                raise APIError(
                    "embedding_dimension_mismatch",
                    "Embedding vector dimensions do not match the configured index.",
                    502,
                )
            validated.append(floats)
        return validated

    async def chat(self, message: str) -> OllamaFrame:
        return await self.chat_messages([{"role": "user", "content": message}])

    async def chat_messages(
        self, messages: list[dict[str, str]], *, num_predict: int | None = None
    ) -> OllamaFrame:
        try:
            async with asyncio.timeout(self.settings.ollama_timeout):
                response = await self.http.post(
                    "/api/chat",
                    json=self._payload(messages, stream=False, num_predict=num_predict),
                )
                self._check_status(response)
                frame = self._frame(response.json())
                if not frame.done:
                    raise invalid_upstream()
                return frame
        except APIError:
            raise
        except (httpx.TimeoutException, TimeoutError):
            raise timed_out() from None
        except httpx.ConnectError:
            raise unavailable() from None
        except httpx.HTTPError:
            raise APIError(
                "upstream_error", "Communication with the AI service failed.", 502
            ) from None
        except (ValueError, UnicodeError):
            raise invalid_upstream() from None

    async def stream(self, message: str) -> AsyncIterator[OllamaFrame]:
        async for item in self.stream_messages([{"role": "user", "content": message}]):
            yield item

    async def stream_messages(
        self, messages: list[dict[str, str]], *, num_predict: int | None = None
    ) -> AsyncIterator[OllamaFrame]:
        response = None
        deadline = asyncio.get_running_loop().time() + self.settings.ollama_timeout
        try:
            async with asyncio.timeout_at(deadline):
                request = self.http.build_request(
                    "POST",
                    "/api/chat",
                    json=self._payload(messages, stream=True, num_predict=num_predict),
                )
                response = await self.http.send(request, stream=True)
                self._check_status(response)
            lines = response.aiter_lines()
            while True:
                # An absolute deadline also bounds a stream that keeps trickling tokens.
                async with asyncio.timeout_at(deadline):
                    try:
                        line = await anext(lines)
                    except StopAsyncIteration:
                        raise invalid_upstream() from None
                if not line.strip():
                    continue
                frame = self._frame(json.loads(line))
                yield frame
                if frame.done:
                    return
        except APIError:
            raise
        except (httpx.TimeoutException, TimeoutError):
            raise timed_out() from None
        except httpx.ConnectError:
            raise unavailable() from None
        except httpx.HTTPError:
            raise APIError(
                "upstream_error", "Communication with the AI service failed.", 502
            ) from None
        except (ValueError, UnicodeError):
            raise invalid_upstream() from None
        finally:
            if response is not None:
                await response.aclose()
