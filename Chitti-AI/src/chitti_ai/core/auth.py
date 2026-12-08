import base64
import binascii
import hashlib
import hmac
import json
import math
import re
import time
from dataclasses import dataclass, field

import httpx
from fastapi import Request

from chitti_ai.core.config import Settings
from chitti_ai.core.errors import APIError, unauthorized

_SAFE_USER_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_AUTH_HEADERS = ("authorization", "x-chitti-internal-secret", "x-chitti-user-id")


@dataclass(frozen=True, slots=True)
class AuthenticatedUser:
    id: str
    email: str | None = None
    role: str = "authenticated"
    access_token: str | None = field(default=None, repr=False)


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _decode_object(value: str) -> dict:
    try:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", value):
            raise ValueError
        raw = base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))
        decoded = json.loads(raw)
        if not isinstance(decoded, dict):
            raise ValueError
        return decoded
    except (ValueError, UnicodeError, binascii.Error):
        raise unauthorized("Invalid authentication token.") from None


def _valid_timestamp(value: object) -> bool:
    return (
        type(value) in (int, float)
        and 0 < value < 100_000_000_000
        and math.isfinite(value)
    )


def _subject_and_expiry(payload: dict) -> str:
    sub, exp = payload.get("sub"), payload.get("exp")
    if (
        not isinstance(sub, str)
        or not _SAFE_USER_ID.fullmatch(sub)
        or not _valid_timestamp(exp)
        or exp <= time.time()
    ):
        raise unauthorized("Authentication token has expired or is invalid.")
    nbf = payload.get("nbf")
    if nbf is not None and (not _valid_timestamp(nbf) or nbf > time.time()):
        raise unauthorized("Authentication token is not yet valid.")
    return sub


def mint_local_token(user_id: str, secret: str, *, ttl_seconds: int = 3600) -> str:
    """Explicit development/test credentials; never a substitute for a user session."""
    if not _SAFE_USER_ID.fullmatch(user_id):
        raise ValueError("Invalid user identifier")
    payload = _b64url_encode(
        json.dumps(
            {"sub": user_id, "exp": int(time.time()) + ttl_seconds},
            separators=(",", ":"),
        ).encode()
    )
    sig = _b64url_encode(
        hmac.new(secret.encode(), payload.encode(), hashlib.sha256).digest()
    )
    return f"local.{payload}.{sig}"


def _verify_signature(signing_input: str, signature: str, secret: str) -> None:
    expected = _b64url_encode(
        hmac.new(
            secret.encode(), signing_input.encode("ascii"), hashlib.sha256
        ).digest()
    )
    if not hmac.compare_digest(signature, expected):
        raise unauthorized("Invalid authentication token.")


def _verify_local_token(token: str, secret: str) -> AuthenticatedUser:
    parts = token.split(".")
    if len(parts) != 3 or parts[0] != "local":
        raise unauthorized("Invalid authentication token.")
    _, payload, signature = parts
    _verify_signature(payload, signature, secret)
    return AuthenticatedUser(
        id=_subject_and_expiry(_decode_object(payload)), access_token=token
    )


def _verify_hs256_jwt(token: str, secret: str, issuer: str) -> AuthenticatedUser:
    parts = token.split(".")
    if len(parts) != 3:
        raise unauthorized("Invalid authentication token.")
    header, payload, signature = parts
    if _decode_object(header).get("alg") != "HS256":
        raise unauthorized("Unsupported authentication token algorithm.")
    _verify_signature(f"{header}.{payload}", signature, secret)
    claims = _decode_object(payload)
    sub = _subject_and_expiry(claims)
    audience = claims.get("aud")
    if (
        claims.get("iss") != issuer
        or claims.get("role") != "authenticated"
        or not (
            audience == "authenticated"
            or (isinstance(audience, list) and "authenticated" in audience)
        )
    ):
        raise unauthorized("Invalid authentication claims.")
    email = claims.get("email") if isinstance(claims.get("email"), str) else None
    return AuthenticatedUser(id=sub, email=email, access_token=token)


def auth_unavailable() -> APIError:
    return APIError(
        "auth_unavailable", "Authentication verification is currently unavailable.", 503
    )


class AuthService:
    """Verify credentials before accepting any forwarded user identity."""

    def __init__(
        self, settings: Settings, http: httpx.AsyncClient | None = None
    ) -> None:
        self.settings = settings
        self.http = http

    @staticmethod
    def _bearer_token(request: Request) -> str | None:
        header = request.headers.get("authorization")
        if header is None:
            return None
        scheme, separator, token = header.partition(" ")
        if (
            scheme.lower() != "bearer"
            or not separator
            or not token
            or len(token) > 8192
            or any(not 33 <= ord(c) <= 126 for c in token)
        ):
            raise unauthorized("Invalid authentication token.")
        return token

    async def authenticate(self, request: Request) -> AuthenticatedUser:
        token = self._bearer_token(request)
        internal_secret = request.headers.get("x-chitti-internal-secret")
        internal_user = request.headers.get("x-chitti-user-id")
        if internal_secret is not None or internal_user is not None:
            configured_secret = self.settings.backend_shared_secret
            if (
                not configured_secret
                or internal_secret is None
                or not hmac.compare_digest(
                    internal_secret.encode("utf-8"), configured_secret.encode("utf-8")
                )
            ):
                raise unauthorized("Invalid service authentication.")
            if not internal_user or not _SAFE_USER_ID.fullmatch(internal_user):
                raise unauthorized("Missing verified user identity.")

            # Bind service and bearer credentials to one verified identity when
            # Supabase is configured. Service-only mode trusts the verified BFF.
            if (
                self.settings.supabase_publishable_key
                or self.settings.supabase_jwt_secret
            ):
                if not token:
                    raise unauthorized("Authentication is required.")
                user = await self._verify_bearer(token)
                if user.id != internal_user:
                    raise unauthorized("Authenticated user identity does not match.")
                return user
            return AuthenticatedUser(id=internal_user, access_token=token)

        if not token:
            raise unauthorized("Authentication is required.")
        return await self._verify_bearer(token)

    async def _verify_bearer(self, token: str) -> AuthenticatedUser:
        if token.startswith("local.") and self.settings.local_auth_secret:
            return _verify_local_token(token, self.settings.local_auth_secret)
        # Online verification supports current asymmetric signing keys and legacy
        # HS256 without trusting unsigned JWT decoding or stale cached sessions.
        if self.settings.supabase_url and self.settings.supabase_publishable_key:
            return await self._verify_with_supabase(token)
        if self.settings.supabase_url and self.settings.supabase_jwt_secret:
            issuer = f"{str(self.settings.supabase_url).rstrip('/')}/auth/v1"
            return _verify_hs256_jwt(token, self.settings.supabase_jwt_secret, issuer)
        raise auth_unavailable()

    async def authenticate_optional(self, request: Request) -> AuthenticatedUser | None:
        # Malformed credentials must not silently downgrade to anonymous access.
        if not any(name in request.headers for name in _AUTH_HEADERS):
            return None
        return await self.authenticate(request)

    async def _verify_with_supabase(self, token: str) -> AuthenticatedUser:
        if self.http is None:
            raise auth_unavailable()
        url = f"{str(self.settings.supabase_url).rstrip('/')}/auth/v1/user"
        headers = {
            "apikey": self.settings.supabase_publishable_key or "",
            "Authorization": f"Bearer {token}",
        }
        try:
            response = await self.http.get(url, headers=headers, timeout=5.0)
        except httpx.HTTPError:
            raise auth_unavailable() from None
        if response.status_code in (401, 403):
            raise unauthorized("Invalid or expired authentication session.")
        if response.status_code != 200:
            raise auth_unavailable()
        try:
            data = response.json()
        except ValueError:
            raise auth_unavailable() from None
        user_id = data.get("id") if isinstance(data, dict) else None
        if (
            not isinstance(user_id, str)
            or not _SAFE_USER_ID.fullmatch(user_id)
            or data.get("role", "authenticated") != "authenticated"
        ):
            raise unauthorized("Invalid authenticated user record.")
        email = data.get("email") if isinstance(data.get("email"), str) else None
        return AuthenticatedUser(id=user_id, email=email, access_token=token)
