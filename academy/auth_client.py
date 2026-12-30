"""HTTPS client for Supabase Auth and the small set of PostgREST calls used
by local account management.

Only the publishable/anon key and short-lived user access tokens are sent to
Supabase.  Tokens and passwords are never logged, included in exception text,
or returned to the browser.  HTTPS certificate verification is always enabled
and redirects are disabled so bearer headers cannot be forwarded elsewhere.
"""

from __future__ import annotations

import base64
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any
from urllib.parse import urlsplit

import httpx

DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0, read=15.0, write=15.0, pool=5.0)
PROFILE_COLUMNS = "user_id,display_name,timezone,daily_goal_minutes"
DEFAULT_TIMEZONE = "Asia/Kolkata"
DEFAULT_DAILY_GOAL_MINUTES = 90


class AuthError(RuntimeError):
    """Base error with a stable, non-sensitive code."""

    code = "auth_error"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or "The account service request failed."
        super().__init__(self.message)


class AuthConfigError(AuthError):
    code = "auth_not_configured"


class AuthInvalidCredentials(AuthError):
    code = "invalid_credentials"

    def __init__(self) -> None:
        super().__init__("Email or password is incorrect.")


class AuthInvalidGrant(AuthError):
    code = "sign_in_required"

    def __init__(self) -> None:
        super().__init__("Your cloud session has expired. Sign in again to sync.")


class AuthNetworkError(AuthError):
    code = "auth_network_error"

    def __init__(self) -> None:
        super().__init__(
            "Could not reach the cloud account service. Check your connection "
            "and try again. Local learning still works offline."
        )


class AuthRateLimited(AuthError):
    code = "auth_rate_limited"

    def __init__(self, retry_after: float | None = None) -> None:
        self.retry_after = retry_after
        super().__init__(
            "The cloud account service is temporarily limiting requests. "
            "Wait a moment and try again."
        )


class AuthUpstreamError(AuthError):
    code = "auth_service_unavailable"

    def __init__(self, retry_after: float | None = None) -> None:
        self.retry_after = retry_after
        super().__init__(
            "The cloud account service is temporarily unavailable. "
            "Local learning is unaffected."
        )


class AuthProtocolError(AuthError):
    code = "auth_protocol_error"

    def __init__(self) -> None:
        super().__init__("The cloud account service returned an unexpected response.")


class AuthUnauthorized(AuthError):
    code = "auth_unauthorized"

    def __init__(self) -> None:
        super().__init__("The cloud session was not accepted.")


class AuthForbidden(AuthError):
    code = "auth_forbidden"

    def __init__(self) -> None:
        super().__init__("The cloud account is not permitted to perform this action.")


class AuthApiError(AuthError):
    code = "auth_api_error"

    def __init__(
        self,
        status_code: int,
        api_code: str | None = None,
        api_message: str | None = None,
        retry_after: float | None = None,
    ) -> None:
        self.status_code = int(status_code)
        self.api_code = api_code if isinstance(api_code, str) else None
        self.api_message = api_message if isinstance(api_message, str) else None
        self.retry_after = retry_after
        super().__init__("The cloud request could not be completed.")


@dataclass(repr=False)
class AuthTokens:
    """Token result kept in memory only; repr never exposes token values."""

    access_token: str = field(repr=False)
    refresh_token: str = field(repr=False)
    expires_in: int
    user_id: str
    email: str | None = None

    def __repr__(self) -> str:
        return (
            f"AuthTokens(user_id={self.user_id!r}, expires_in={self.expires_in!r}, "
            "access_token='<redacted>', refresh_token='<redacted>')"
        )


def normalize_supabase_url(raw: str) -> str:
    """Validate and normalise the configured Supabase project URL."""
    if not isinstance(raw, str) or not raw.strip():
        raise AuthConfigError("Cloud account sign-in is not configured.")
    value = raw.strip()
    if any(character.isspace() for character in value):
        raise AuthConfigError("SUPABASE_URL is not a valid HTTPS URL.")
    parts = urlsplit(value)
    if parts.scheme.lower() != "https":
        raise AuthConfigError("SUPABASE_URL must use HTTPS.")
    if (
        not parts.hostname
        or parts.username is not None
        or parts.password is not None
        or parts.query
        or parts.fragment
        or parts.path not in ("", "/")
    ):
        raise AuthConfigError("SUPABASE_URL is not a valid project URL.")
    try:
        port = parts.port
    except ValueError as exc:
        raise AuthConfigError("SUPABASE_URL is not a valid project URL.") from exc
    host = parts.hostname.lower()
    netloc = f"[{host}]" if ":" in host else host
    if port is not None:
        netloc = f"{netloc}:{port}"
    return f"https://{netloc}"


def _decode_jwt_payload(token: str) -> dict[str, Any] | None:
    parts = token.split(".")
    if len(parts) != 3:
        return None
    payload = parts[1]
    payload += "=" * (-len(payload) % 4)
    try:
        decoded = base64.urlsafe_b64decode(payload.encode("ascii"))
        data = json.loads(decoded.decode("utf-8"))
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def validate_public_key(raw: str) -> str:
    """Reject privileged/secret keys and obviously malformed values."""
    if not isinstance(raw, str) or not raw.strip():
        raise AuthConfigError("Cloud account sign-in is not configured.")
    value = raw.strip()
    if len(value) > 4096 or any(character.isspace() for character in value):
        raise AuthConfigError("SUPABASE_ANON_KEY is not a valid public key.")
    lowered = value.lower()
    if lowered.startswith(("sb_secret_", "service_role")):
        raise AuthConfigError(
            "Cloud account configuration must use a publishable/anon key, "
            "never a secret or service-role key."
        )
    payload = _decode_jwt_payload(value)
    if payload is not None:
        role = str(payload.get("role") or "").lower()
        if role in {"service_role", "supabase_admin"}:
            raise AuthConfigError(
                "Cloud account configuration must use a publishable/anon key, "
                "never a service-role key."
            )
    return value


def _safe_api_code(response: httpx.Response) -> str | None:
    try:
        data = response.json()
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    for key in ("code", "error_code", "error"):
        value = data.get(key)
        if isinstance(value, str) and 0 < len(value) <= 80:
            if all(character.isalnum() or character in "_-" for character in value):
                return value
    return None


_ALLOWLISTED_API_MESSAGES = {"invalid_timezone"}


def _safe_api_message(response: httpx.Response) -> str | None:
    try:
        data = response.json()
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    value = data.get("message")
    if isinstance(value, str) and value in _ALLOWLISTED_API_MESSAGES:
        return value
    return None


def _response_is_rate_limited(response: httpx.Response) -> bool:
    return response.status_code == 429


def _retry_after_seconds(response: httpx.Response) -> float | None:
    """Parse a bounded Retry-After header without trusting server text."""
    raw = response.headers.get("Retry-After")
    if not isinstance(raw, str) or not raw.strip():
        return None
    value = raw.strip()
    if value.isdigit():
        return float(min(int(value), 86400))
    try:
        when = parsedate_to_datetime(value)
    except (TypeError, ValueError, IndexError):
        return None
    if when is None:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    delta = (when - datetime.now(timezone.utc)).total_seconds()
    return float(min(max(delta, 0.0), 86400.0))


class SupabaseAuthClient:
    """Minimal Supabase Auth/PostgREST client for Phase 4 account handling."""

    def __init__(
        self,
        base_url: str,
        anon_key: str,
        *,
        transport: httpx.BaseTransport | None = None,
        timeout: httpx.Timeout | None = None,
    ) -> None:
        self.base_url = normalize_supabase_url(base_url)
        self.anon_key = validate_public_key(anon_key)
        # Reuse TLS connections across requests. Auth is per request and the
        # shared client must never forward a previous response's cookies.
        self._http = httpx.Client(
            base_url=self.base_url, transport=transport, timeout=timeout or DEFAULT_TIMEOUT,
            verify=True, follow_redirects=False,
            event_hooks={"request": [self._strip_cookies]},
        )

    @staticmethod
    def _strip_cookies(request: httpx.Request) -> None:
        request.headers.pop("cookie", None)

    def __repr__(self) -> str:
        return f"SupabaseAuthClient(base_url={self.base_url!r})"

    # --------------------------------------------------------------- transport
    def _request(
        self,
        method: str,
        path: str,
        *,
        bearer: str | None = None,
        json_body: Any | None = None,
        params: Any | None = None,
        prefer: str | None = None,
    ) -> httpx.Response:
        headers = {
            "apikey": self.anon_key,
            "Accept": "application/json",
        }
        if bearer:
            headers["Authorization"] = f"Bearer {bearer}"
        if prefer:
            headers["Prefer"] = prefer
        kwargs: dict[str, Any] = {
            "headers": headers,
            "params": params,
        }
        if json_body is not None:
            kwargs["json"] = json_body
        try:
            return self._http.request(method, path, **kwargs)
        except httpx.TimeoutException as exc:
            raise AuthNetworkError() from exc
        except httpx.RequestError as exc:
            raise AuthNetworkError() from exc
        except AuthError:
            raise
        except Exception as exc:
            raise AuthProtocolError() from exc

    @staticmethod
    def _decode_json(response: httpx.Response, *, allow_empty: bool = False) -> Any:
        if response.status_code in {204, 205}:
            if allow_empty:
                return None
            raise AuthProtocolError()
        if not response.content:
            if allow_empty:
                return None
            raise AuthProtocolError()
        try:
            return response.json()
        except Exception as exc:
            raise AuthProtocolError() from exc

    # -------------------------------------------------------------------- auth
    def _token_request(self, grant_type: str, body: dict[str, str]) -> AuthTokens:
        response = self._request(
            "POST",
            "/auth/v1/token",
            params={"grant_type": grant_type},
            json_body=body,
        )
        if response.status_code in {400, 401, 403}:
            code = (_safe_api_code(response) or "").lower()
            if grant_type == "password":
                raise AuthInvalidCredentials()
            if code in {
                "invalid_grant",
                "refresh_token_not_found",
                "refresh_token_already_used",
                "invalid_credentials",
            } or response.status_code in {400, 401}:
                raise AuthInvalidGrant()
            raise AuthInvalidGrant()
        if _response_is_rate_limited(response):
            raise AuthRateLimited(_retry_after_seconds(response))
        if 500 <= response.status_code < 600:
            raise AuthUpstreamError(_retry_after_seconds(response))
        if response.status_code in {301, 302, 303, 307, 308} or not (
            200 <= response.status_code < 300
        ):
            raise AuthProtocolError()
        data = self._decode_json(response)
        if not isinstance(data, dict):
            raise AuthProtocolError()
        access_token = data.get("access_token")
        refresh_token = data.get("refresh_token")
        user = data.get("user")
        if not isinstance(access_token, str) or not access_token.strip():
            raise AuthProtocolError()
        if not isinstance(refresh_token, str) or not refresh_token.strip():
            raise AuthProtocolError()
        if not isinstance(user, dict):
            raise AuthProtocolError()
        user_id = user.get("id")
        if not isinstance(user_id, str) or not user_id.strip():
            raise AuthProtocolError()
        expires_raw = data.get("expires_in", 3600)
        if isinstance(expires_raw, bool) or not isinstance(expires_raw, (int, float)):
            raise AuthProtocolError()
        expires_in = int(expires_raw)
        if expires_in <= 0:
            raise AuthProtocolError()
        email = user.get("email") if isinstance(user.get("email"), str) else None
        return AuthTokens(
            access_token=access_token.strip(),
            refresh_token=refresh_token.strip(),
            expires_in=expires_in,
            user_id=user_id.strip(),
            email=email.strip() if isinstance(email, str) and email.strip() else None,
        )

    def sign_in_with_password(self, email: str, password: str) -> AuthTokens:
        if not isinstance(email, str) or not email.strip():
            raise AuthInvalidCredentials()
        if not isinstance(password, str) or not password:
            raise AuthInvalidCredentials()
        return self._token_request(
            "password", {"email": email.strip(), "password": password}
        )

    def refresh(self, refresh_token: str, expected_user_id: str | None = None) -> AuthTokens:
        if not isinstance(refresh_token, str) or not refresh_token.strip():
            raise AuthInvalidGrant()
        tokens = self._token_request(
            "refresh_token", {"refresh_token": refresh_token.strip()}
        )
        if expected_user_id is not None and tokens.user_id != expected_user_id:
            raise AuthInvalidGrant()
        return tokens

    def sign_out(self, access_token: str) -> None:
        """Best-effort local-session revocation at Supabase Auth."""
        if not isinstance(access_token, str) or not access_token.strip():
            return
        response = self._request(
            "POST",
            "/auth/v1/logout",
            bearer=access_token.strip(),
            params={"scope": "local"},
        )
        if response.status_code in {401, 403, 404}:
            return
        if _response_is_rate_limited(response):
            raise AuthRateLimited(_retry_after_seconds(response))
        if 500 <= response.status_code < 600:
            raise AuthUpstreamError(_retry_after_seconds(response))
        if response.status_code in {301, 302, 303, 307, 308} or not (
            200 <= response.status_code < 300
        ):
            raise AuthProtocolError()

    # ---------------------------------------------------------------- PostgREST
    def api_request(
        self,
        access_token: str,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        json_body: Any | None = None,
        prefer: str | None = None,
    ) -> Any:
        if not isinstance(access_token, str) or not access_token.strip():
            raise AuthUnauthorized()
        response = self._request(
            method,
            path,
            bearer=access_token.strip(),
            params=params,
            json_body=json_body,
            prefer=prefer,
        )
        if response.status_code == 401:
            raise AuthUnauthorized()
        if response.status_code == 403:
            raise AuthForbidden()
        if _response_is_rate_limited(response):
            raise AuthRateLimited(_retry_after_seconds(response))
        if 500 <= response.status_code < 600:
            raise AuthUpstreamError(_retry_after_seconds(response))
        if response.status_code in {301, 302, 303, 307, 308}:
            raise AuthProtocolError()
        if not (200 <= response.status_code < 300):
            raise AuthApiError(
                response.status_code,
                _safe_api_code(response),
                _safe_api_message(response),
                _retry_after_seconds(response),
            )
        return self._decode_json(response, allow_empty=True)

    @staticmethod
    def _normalise_profile(row: Any) -> dict[str, Any]:
        if not isinstance(row, dict):
            raise AuthProtocolError()
        user_id = row.get("user_id")
        display_name = row.get("display_name")
        timezone = row.get("timezone")
        daily_goal = row.get("daily_goal_minutes")
        if not isinstance(user_id, str) or not isinstance(display_name, str):
            raise AuthProtocolError()
        if not isinstance(timezone, str):
            raise AuthProtocolError()
        if isinstance(daily_goal, bool) or not isinstance(daily_goal, int):
            raise AuthProtocolError()
        return {
            "user_id": user_id,
            "display_name": display_name,
            "timezone": timezone,
            "daily_goal_minutes": daily_goal,
        }

    @staticmethod
    def default_display_name(email: str | None) -> str:
        local = (email or "").split("@", 1)[0].strip()
        cleaned = "".join(character for character in local if character.isprintable())
        cleaned = cleaned.strip()[:60]
        return cleaned or "Learner"

    def get_profile(self, access_token: str, user_id: str) -> dict[str, Any] | None:
        data = self.api_request(
            access_token,
            "GET",
            "/rest/v1/profiles",
            params={
                "select": PROFILE_COLUMNS,
                "user_id": f"eq.{user_id}",
            },
        )
        if data is None:
            return None
        if not isinstance(data, list):
            raise AuthProtocolError()
        if not data:
            return None
        profile = self._normalise_profile(data[0])
        if profile["user_id"] != user_id:
            raise AuthProtocolError()
        return profile

    def ensure_profile(
        self, access_token: str, user_id: str, email: str | None
    ) -> dict[str, Any]:
        profile = self.get_profile(access_token, user_id)
        if profile is not None:
            return profile
        default_name = self.default_display_name(email)
        try:
            data = self.api_request(
                access_token,
                "POST",
                "/rest/v1/profiles",
                json_body={
                    "display_name": default_name,
                    "timezone": DEFAULT_TIMEZONE,
                    "daily_goal_minutes": DEFAULT_DAILY_GOAL_MINUTES,
                },
                prefer="return=representation",
            )
        except AuthApiError as exc:
            if exc.status_code == 409:
                profile = self.get_profile(access_token, user_id)
                if profile is not None:
                    return profile
            raise
        if not isinstance(data, list) or not data:
            raise AuthProtocolError()
        profile = self._normalise_profile(data[0])
        if profile["user_id"] != user_id:
            raise AuthProtocolError()
        return profile

    def update_profile(
        self,
        access_token: str,
        user_id: str,
        fields: dict[str, Any],
    ) -> dict[str, Any]:
        data = self.api_request(
            access_token,
            "PATCH",
            "/rest/v1/profiles",
            params={"user_id": f"eq.{user_id}"},
            json_body=fields,
            prefer="return=representation",
        )
        if not isinstance(data, list) or len(data) != 1:
            raise AuthProtocolError()
        profile = self._normalise_profile(data[0])
        if profile["user_id"] != user_id:
            raise AuthProtocolError()
        return profile

    def register_device(
        self,
        access_token: str,
        *,
        device_id: str,
        name: str,
        platform: str,
        client_version: str | None = None,
    ) -> dict[str, Any]:
        data = self.api_request(
            access_token,
            "POST",
            "/rest/v1/rpc/register_device",
            json_body={
                "p_device_id": device_id,
                "p_name": name,
                "p_platform": platform,
                "p_client_version": client_version,
            },
        )
        if isinstance(data, list):
            if len(data) != 1:
                raise AuthProtocolError()
            data = data[0]
        if not isinstance(data, dict):
            raise AuthProtocolError()
        returned_id = data.get("id")
        returned_name = data.get("name")
        returned_platform = data.get("platform")
        is_primary = data.get("is_primary")
        if (
            returned_id != device_id
            or not isinstance(returned_name, str)
            or not isinstance(returned_platform, str)
            or not isinstance(is_primary, bool)
        ):
            raise AuthProtocolError()
        return {
            "id": returned_id,
            "name": returned_name,
            "platform": returned_platform,
            "is_primary": is_primary,
            "created_at": data.get("created_at")
            if isinstance(data.get("created_at"), str)
            else None,
        }
