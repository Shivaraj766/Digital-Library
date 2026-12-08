import base64
import hashlib
import hmac
import json
import time

import httpx
import pytest
from pydantic import ValidationError
from starlette.requests import Request

from chitti_ai.core.auth import AuthService, mint_local_token
from chitti_ai.core.config import Settings
from chitti_ai.core.errors import APIError

SECRET = "synthetic-test-secret-with-at-least-32-characters"


def request(headers=None):
    return Request(
        {
            "type": "http",
            "headers": [
                (name.lower().encode(), value.encode())
                for name, value in (headers or {}).items()
            ],
        }
    )


def config(**kwargs):
    return Settings(_env_file=None, **kwargs)


def jwt(claims, header=None):
    def encode(value):
        return (
            base64.urlsafe_b64encode(json.dumps(value).encode()).rstrip(b"=").decode()
        )

    message = (
        f"{encode(header if header is not None else {'alg': 'HS256'})}.{encode(claims)}"
    )
    signature = (
        base64.urlsafe_b64encode(
            hmac.new(SECRET.encode(), message.encode(), hashlib.sha256).digest()
        )
        .rstrip(b"=")
        .decode()
    )
    return f"{message}.{signature}"


def claims():
    return {
        "sub": "user-alpha",
        "exp": time.time() + 60,
        "iss": "https://auth.example/auth/v1",
        "aud": "authenticated",
        "role": "authenticated",
    }


@pytest.mark.parametrize(
    "headers",
    [
        {"Authorization": "Basic test"},
        {"Authorization": "Bearer "},
        {"Authorization": "Bearer has spaces"},
        {"X-Chitti-User-Id": "user-alpha"},
        {"X-Chitti-Internal-Secret": SECRET},
        {"X-Chitti-Internal-Secret": "wrong", "X-Chitti-User-Id": "user-alpha"},
    ],
)
async def test_invalid_credentials_never_become_anonymous(headers):
    with pytest.raises(APIError) as error:
        await AuthService(config(backend_shared_secret=SECRET)).authenticate_optional(
            request(headers)
        )
    assert error.value.status_code == 401


async def test_service_only_identity_and_no_secret_leak():
    settings = config(backend_shared_secret=SECRET)
    service = AuthService(settings)
    user = await service.authenticate(
        request({"X-Chitti-Internal-Secret": SECRET, "X-Chitti-User-Id": "user-alpha"})
    )
    assert user.id == "user-alpha"
    assert SECRET not in repr(settings)
    assert await service.authenticate_optional(request()) is None


@pytest.mark.parametrize(
    "forwarded_id,expected", [(None, 200), ("user-alpha", 200), ("user-beta", 401)]
)
async def test_supabase_bearer_and_forwarded_identity_binding(forwarded_id, expected):
    def verify(req):
        assert req.url.path == "/auth/v1/user"
        assert req.headers["authorization"] == "Bearer opaque-signed-token"
        assert req.headers["apikey"] == "synthetic-publishable-key"
        return httpx.Response(200, json={"id": "user-alpha", "role": "authenticated"})

    settings = config(
        supabase_url="https://auth.example",
        supabase_publishable_key="synthetic-publishable-key",
        backend_shared_secret=SECRET,
    )
    headers = {"Authorization": "Bearer opaque-signed-token"}
    if forwarded_id:
        headers.update(
            {"X-Chitti-Internal-Secret": SECRET, "X-Chitti-User-Id": forwarded_id}
        )
    async with httpx.AsyncClient(transport=httpx.MockTransport(verify)) as http:
        service = AuthService(settings, http)
        if expected == 401:
            with pytest.raises(APIError) as error:
                await service.authenticate(request(headers))
            assert error.value.status_code == expected
        else:
            assert (await service.authenticate(request(headers))).id == "user-alpha"


async def test_supabase_enabled_service_auth_requires_bearer():
    service = AuthService(
        config(
            supabase_url="https://auth.example",
            supabase_publishable_key="synthetic-key",
            backend_shared_secret=SECRET,
        )
    )
    with pytest.raises(APIError) as error:
        await service.authenticate(
            request(
                {"X-Chitti-Internal-Secret": SECRET, "X-Chitti-User-Id": "user-alpha"}
            )
        )
    assert error.value.status_code == 401


@pytest.mark.parametrize(
    "status,expected", [(401, 401), (403, 401), (429, 503), (500, 503)]
)
async def test_supabase_rejection_is_fail_closed(status, expected):
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: httpx.Response(status, text=SECRET))
    ) as http:
        service = AuthService(
            config(
                supabase_url="https://auth.example",
                supabase_publishable_key="synthetic-key",
            ),
            http,
        )
        with pytest.raises(APIError) as error:
            await service.authenticate(
                request({"Authorization": "Bearer opaque-token"})
            )
        assert error.value.status_code == expected
        assert SECRET not in str(error.value)


async def test_session_is_reverified_and_revocation_not_cached():
    responses = iter(
        [httpx.Response(200, json={"id": "user-alpha"}), httpx.Response(401)]
    )
    async with httpx.AsyncClient(
        transport=httpx.MockTransport(lambda _: next(responses))
    ) as http:
        service = AuthService(
            config(
                supabase_url="https://auth.example",
                supabase_publishable_key="synthetic-key",
            ),
            http,
        )
        req = request({"Authorization": "Bearer opaque-token"})
        assert (await service.authenticate(req)).id == "user-alpha"
        with pytest.raises(APIError):
            await service.authenticate(req)


@pytest.mark.parametrize(
    "changes",
    [
        {"exp": None},
        {"exp": False},
        {"exp": float("inf")},
        {"exp": float("nan")},
        {"exp": time.time() - 1},
        {"nbf": time.time() + 3600},
        {"iss": "https://other.example/auth/v1"},
        {"aud": "other"},
        {"role": "service_role"},
        {"sub": ".."},
    ],
)
async def test_hs256_requires_expiry_issuer_audience_and_user_role(changes):
    token = jwt({**claims(), **changes})
    service = AuthService(
        config(supabase_url="https://auth.example", supabase_jwt_secret=SECRET)
    )
    with pytest.raises(APIError) as error:
        await service.authenticate(request({"Authorization": f"Bearer {token}"}))
    assert error.value.status_code == 401


@pytest.mark.parametrize("header", [[], {"alg": "none"}, {"alg": "RS256"}])
async def test_unsupported_jwt_headers(header):
    service = AuthService(
        config(supabase_url="https://auth.example", supabase_jwt_secret=SECRET)
    )
    with pytest.raises(APIError):
        await service.authenticate(
            request({"Authorization": f"Bearer {jwt(claims(), header)}"})
        )


async def test_valid_hs256_and_tampered_signature():
    service = AuthService(
        config(supabase_url="https://auth.example", supabase_jwt_secret=SECRET)
    )
    token = jwt(claims())
    assert (
        await service.authenticate(request({"Authorization": f"Bearer {token}"}))
    ).id == "user-alpha"
    with pytest.raises(APIError):
        await service.authenticate(
            request({"Authorization": f"Bearer {token}tampered"})
        )


async def test_expired_local_token_rejected():
    service = AuthService(config(local_auth_secret=SECRET))
    token = mint_local_token("user-alpha", SECRET, ttl_seconds=-1)
    with pytest.raises(APIError):
        await service.authenticate(request({"Authorization": f"Bearer {token}"}))


@pytest.mark.parametrize("secret", ["short", " " * 40, "x" * 32 + " ", "é" * 32])
def test_invalid_secret_configuration_is_redacted(secret):
    with pytest.raises(ValidationError) as error:
        config(backend_shared_secret=secret)
    assert secret not in str(error.value)


def test_supabase_env_aliases_and_canonical_precedence(monkeypatch):
    monkeypatch.setenv("NEXT_PUBLIC_SUPABASE_URL", "https://legacy.example")
    monkeypatch.setenv("NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY", "synthetic-key")
    assert str(config().supabase_url) == "https://legacy.example/"
    monkeypatch.setenv("SUPABASE_URL", "https://canonical.example")
    assert str(config().supabase_url) == "https://canonical.example/"


def test_default_dotenv_location_is_independent_of_cwd(monkeypatch, tmp_path):
    from chitti_ai.core.config import PROJECT_ROOT

    assert Settings.model_config["env_file"] == PROJECT_ROOT / ".env"
    # Use an isolated absolute .env rather than reading real credentials in tests.
    env = tmp_path / "app.env"
    env.write_text("APP_PORT=8123\n")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    assert Settings(_env_file=env).app_port == 8123


def test_incomplete_or_production_local_auth_rejected():
    with pytest.raises(ValidationError):
        config(supabase_publishable_key="synthetic-key")
    with pytest.raises(ValidationError):
        config(supabase_jwt_secret=SECRET)
    with pytest.raises(ValidationError):
        config(app_env="production", local_auth_secret=SECRET)
