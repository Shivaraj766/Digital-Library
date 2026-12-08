import pytest
from pydantic import ValidationError

from chitti_ai.core.config import Settings
from chitti_ai.schemas.chat import ChatRequest


def test_defaults(settings):
    assert settings.app_host == "127.0.0.1"
    assert settings.app_port == 8000
    assert str(settings.ollama_base_url) == "http://127.0.0.1:11434/"
    assert settings.ollama_model == "chitti:v0.1"
    assert settings.ollama_timeout == 120
    assert settings.max_concurrent_requests == 1
    assert settings.max_new_tokens == 512
    assert settings.context_length == 2048
    assert settings.temperature == 0.3


@pytest.mark.parametrize(
    "changes",
    [
        {"app_port": 0},
        {"app_port": 65536},
        {"app_env": "unknown"},
        {"app_host": "0.0.0.0"},
        {"app_host": "::"},
        {"ollama_base_url": "https://example.com"},
        {"ollama_base_url": "http://user:secret@localhost:11434"},
        {"ollama_base_url": "http://localhost:11434/api"},
        {"ollama_model": " "},
        {"ollama_model": "chitti:v0.1 "},
        {"ollama_timeout": 0},
        {"ollama_timeout": "nan"},
        {"max_concurrent_requests": 0},
        {"max_new_tokens": 2048},
        {"max_new_tokens": -1},
        {"context_length": 128},
        {"temperature": 3},
        {"log_level": "LOUD"},
    ],
)
def test_invalid_configuration(changes):
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **changes)


def test_environment_and_dotenv(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    env.write_text("APP_PORT=8001\nMAX_NEW_TOKENS=32\nUNRELATED=value\n")
    monkeypatch.setenv("APP_PORT", "8002")
    config = Settings(_env_file=env)
    assert config.app_port == 8002
    assert config.max_new_tokens == 32


def test_message_trims_outer_whitespace():
    assert ChatRequest(message="  Explain an array. \n").message == "Explain an array."


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"message": ""},
        {"message": " \n\t"},
        {"message": "x" * 4001},
        {"message": 123},
        {"message": None},
        {"message": ["hello"]},
        {"message": "hello", "model": "other"},
    ],
)
def test_request_validation(body):
    with pytest.raises(ValidationError):
        ChatRequest.model_validate(body)
