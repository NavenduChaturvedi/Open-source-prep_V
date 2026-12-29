"""Local account session, CSRF protection and Phase 4 device registration.

This module keeps all Supabase access tokens in process memory.  Refresh tokens
live only in the OS credential store (``academy.secrets.KeyringStore``), and
the browser only receives an HttpOnly/SameSite=Strict local Flask session cookie
plus a per-session CSRF token.  Local SQLite remains authoritative for learning
and stores only the account binding and non-secret device/session metadata.
"""

from __future__ import annotations

import hmac
import json
import os
import secrets
import socket
import sys
import threading
import time
from datetime import datetime, timezone
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import httpx

from flask import Flask, current_app, request, session

from . import db
from .auth_client import (
    AuthApiError,
    AuthConfigError,
    AuthError,
    AuthForbidden,
    AuthInvalidCredentials,
    AuthInvalidGrant,
    AuthNetworkError,
    AuthProtocolError,
    AuthRateLimited,
    AuthUnauthorized,
    AuthUpstreamError,
    SupabaseAuthClient,
)
from .ids import uuid7
from .secrets import (
    CredentialStorageError,
    InMemoryCredentialStore,
    KeyringStore,
    keyring_service_name,
)

DEFAULT_TIMEZONE = "Asia/Kolkata"
DEFAULT_DAILY_GOAL_MINUTES = 90
DEFAULT_DEVICE_NAME = "Windows PC"
SESSION_USER_KEY = "account_user_id"
SESSION_CSRF_KEY = "csrf_token"
SESSION_SECRET_FILENAME = "session-secret.key"
TOKEN_REFRESH_SKEW_SECONDS = 30
PUBLIC_ENV_KEYS = ("SUPABASE_URL", "SUPABASE_ANON_KEY")
SYNC_STATE_CLOUD_USER = "cloud_user_id"
SYNC_STATE_DEVICE_ID = "device_id"
SYNC_STATE_DEVICE_NAME = "device_name"
SYNC_STATE_DEVICE_PLATFORM = "device_platform"
SYNC_STATE_DEVICE_INFO = "device_info_json"
SYNC_STATE_ACCOUNT_EMAIL = "account_email"
SYNC_STATE_PROFILE_JSON = "account_profile_json"


class AccountError(RuntimeError):
    """User-facing account error with a stable code and HTTP status."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = int(status_code)
        self.code = code
        self.message = message
        self.retry_after = retry_after


class SessionKeyError(RuntimeError):
    """Raised when the per-install Flask session signing key cannot be used."""


def _utc_now() -> float:
    return time.time()


def _read_public_env_file(path: Path) -> dict[str, str]:
    """Read only the two non-secret public Supabase settings from ``.env``.

    Operator-only values such as access tokens, service-role keys and database
    passwords are deliberately ignored and never copied into app config or
    ``os.environ``.
    """
    values: dict[str, str] = {}
    try:
        text = path.read_text(encoding="utf-8")
    except OSError:
        return values
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key not in PUBLIC_ENV_KEYS:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {"'", '"'}:
            value = value[1:-1]
        if value:
            values[key] = value
    return values


def _resolve_public_auth_config(app: Flask) -> tuple[str | None, str | None]:
    explicit_url = app.config.get("SUPABASE_URL")
    explicit_key = app.config.get("SUPABASE_ANON_KEY")
    if app.config.get("TESTING"):
        return explicit_url, explicit_key
    file_values: dict[str, str] = {}
    env_file = app.config.get("ENV_FILE")
    if env_file:
        file_values = _read_public_env_file(Path(env_file))
    elif not explicit_url or not explicit_key:
        file_values = _read_public_env_file(Path(app.root_path).parent / ".env")
    url = explicit_url or os.environ.get("SUPABASE_URL") or file_values.get("SUPABASE_URL")
    key = (
        explicit_key
        or os.environ.get("SUPABASE_ANON_KEY")
        or file_values.get("SUPABASE_ANON_KEY")
    )
    return url, key


def load_or_create_session_key(path: Path) -> bytes:
    """Load the per-install Flask signing key, creating it once with 0600."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        if path.exists():
            try:
                raw = path.read_text(encoding="ascii").strip()
            except (OSError, UnicodeError) as exc:
                raise SessionKeyError(
                    "The local session signing key could not be read."
                ) from exc
            if len(raw) < 64:
                raise SessionKeyError("The local session signing key is invalid.")
            try:
                key = bytes.fromhex(raw)
            except ValueError as exc:
                raise SessionKeyError("The local session signing key is invalid.") from exc
            if len(key) < 32:
                raise SessionKeyError("The local session signing key is invalid.")
            return key
        key = secrets.token_bytes(32)
        encoded = key.hex()
        try:
            descriptor = os.open(
                str(path),
                os.O_WRONLY | os.O_CREAT | os.O_EXCL,
                0o600,
            )
            with os.fdopen(descriptor, "w", encoding="ascii", newline="\n") as handle:
                handle.write(encoded + "\n")
        except FileExistsError:
            return load_or_create_session_key(path)
        try:
            os.chmod(path, 0o600)
        except OSError:
            pass
        return key
    except SessionKeyError:
        raise
    except OSError as exc:
        raise SessionKeyError("The local session signing key could not be saved.") from exc


def ensure_csrf_token() -> str:
    """Return the current session CSRF token, creating one if needed."""
    token = session.get(SESSION_CSRF_KEY)
    if not isinstance(token, str) or len(token) < 20:
        token = secrets.token_urlsafe(32)
        session[SESSION_CSRF_KEY] = token
    return token


def rotate_csrf_token() -> str:
    token = secrets.token_urlsafe(32)
    session[SESSION_CSRF_KEY] = token
    return token


def csrf_header_valid() -> bool:
    """Validate the ``X-CSRF-Token`` header against the signed session token."""
    expected = session.get(SESSION_CSRF_KEY)
    header = request.headers.get("X-CSRF-Token")
    if (
        not isinstance(expected, str)
        or not expected
        or not isinstance(header, str)
        or not header
    ):
        return False
    return hmac.compare_digest(expected, header)


def clear_browser_session() -> str:
    """Drop the browser session and issue a fresh anonymous CSRF token."""
    session.clear()
    return rotate_csrf_token()


def _device_default_name(app: Flask) -> str:
    configured = app.config.get("DEVICE_NAME")
    raw = configured if isinstance(configured, str) and configured.strip() else ""
    if not raw:
        try:
            raw = socket.gethostname()
        except OSError:
            raw = ""
    cleaned = "".join(character for character in raw if character.isprintable())
    cleaned = " ".join(cleaned.split())[:80].strip()
    return cleaned or DEFAULT_DEVICE_NAME


def _default_platform() -> str:
    if sys.platform.startswith("win"):
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    if sys.platform.startswith("linux"):
        return "linux"
    return sys.platform[:40] or "unknown"


def _validate_profile_fields(data: Any) -> dict[str, Any]:
    if not isinstance(data, dict):
        raise AccountError(400, "invalid_request", "Request body must be a JSON object.")
    allowed = {"display_name", "timezone", "daily_goal_minutes"}
    unknown = sorted(set(data) - allowed)
    if unknown:
        raise AccountError(
            400,
            "invalid_request",
            f"Unknown field(s): {', '.join(unknown)}",
        )
    if not data:
        raise AccountError(
            400,
            "invalid_request",
            "Provide display_name, timezone or daily_goal_minutes to update.",
        )
    cleaned: dict[str, Any] = {}
    if "display_name" in data:
        value = data["display_name"]
        if not isinstance(value, str):
            raise AccountError(400, "invalid_request", "display_name must be text.")
        value = value.strip()
        if not 1 <= len(value) <= 60:
            raise AccountError(
                400,
                "invalid_request",
                "Display name must be between 1 and 60 characters.",
            )
        cleaned["display_name"] = value
    if "timezone" in data:
        value = data["timezone"]
        if not isinstance(value, str):
            raise AccountError(400, "invalid_request", "timezone must be text.")
        value = value.strip()
        if (
            not value
            or len(value) > 64
            or value.startswith("/")
            or value.endswith("/")
            or "//" in value
            or ".." in value
            or any(
                not (character.isalnum() or character in "_-+/")
                for character in value
            )
        ):
            raise AccountError(
                400,
                "invalid_timezone",
                "Choose a valid IANA timezone such as Asia/Kolkata.",
            )
        cleaned["timezone"] = value
    if "daily_goal_minutes" in data:
        value = data["daily_goal_minutes"]
        if isinstance(value, bool) or not isinstance(value, int):
            raise AccountError(
                400,
                "invalid_request",
                "daily_goal_minutes must be a whole number between 1 and 1440.",
            )
        if not 1 <= value <= 1440:
            raise AccountError(
                400,
                "invalid_request",
                "daily_goal_minutes must be between 1 and 1440.",
            )
        cleaned["daily_goal_minutes"] = value
    return cleaned


@dataclass(repr=False)
class _LiveSession:
    user_id: str
    email: str | None
    display_name: str
    timezone: str
    daily_goal_minutes: int
    access_token: str | None = field(default=None, repr=False)
    access_expires_at: float = 0.0
    device: dict[str, Any] | None = None
    last_error: AccountError | None = field(default=None, repr=False)
    profile_cached: bool = False

    def __repr__(self) -> str:
        return (
            f"_LiveSession(user_id={self.user_id!r}, access_token='<redacted>', "
            f"device={self.device!r})"
        )


class AccountService:
    """Coordinate authentication, memory tokens, vault storage and binding."""

    def __init__(
        self,
        app: Flask,
        *,
        clock: Callable[[], float] = _utc_now,
    ) -> None:
        self.app = app
        self._clock = clock
        self._lock = threading.RLock()
        self._refresh_lock = threading.Lock()
        self._live: dict[str, _LiveSession] = {}
        self._client: SupabaseAuthClient | None = None
        self._config_error: AccountError | None = None
        self._vault: Any = None
        self._session_key_error: AccountError | None = None
        if app.config.pop("_SESSION_KEY_FAILED", False):
            self._session_key_error = AccountError(
                503,
                "session_storage_unavailable",
                "The local session signing key could not be saved under data/. "
                "Cloud sign-in is disabled, but local learning still works.",
            )

        url, key = _resolve_public_auth_config(app)
        base_url = ""
        if url and key:
            try:
                self._client = SupabaseAuthClient(
                    str(url),
                    str(key),
                    transport=app.config.get("AUTH_HTTP_TRANSPORT"),
                )
                base_url = self._client.base_url
            except AuthConfigError as exc:
                self._config_error = AccountError(503, "auth_not_configured", exc.message)
        else:
            self._config_error = AccountError(
                503,
                "auth_not_configured",
                "Cloud account sign-in is not configured. Set SUPABASE_URL and "
                "SUPABASE_ANON_KEY (publishable/anon key only). Local learning "
                "still works offline.",
            )

        configured_vault = app.config.get("CREDENTIAL_STORE")
        if configured_vault is not None:
            self._vault = configured_vault
        else:
            service_name = app.config.get("KEYRING_SERVICE")
            if not service_name:
                service_name = keyring_service_name(base_url or str(url or ""))
            try:
                self._vault = KeyringStore(
                    str(service_name),
                    keyring_module=app.config.get("KEYRING_MODULE"),
                )
                self._vault.check_available()
            except CredentialStorageError:
                # OS credential store unavailable (e.g. Linux/cloud hosting).
                # Fall back to in-memory store so sign-in still works; tokens
                # are lost on server restart but the browser never sees them.
                self._vault = InMemoryCredentialStore()

    # ------------------------------------------------------------- DB helpers
    def _connect(self):
        return db.connect(self.app.config["DATABASE"])

    @staticmethod
    def _sync_get(connection, key: str) -> str | None:
        row = connection.execute(
            "SELECT value FROM sync_state WHERE key = ?", (key,)
        ).fetchone()
        return str(row["value"]) if row is not None else None

    @staticmethod
    def _sync_set(connection, key: str, value: str) -> None:
        connection.execute(
            "INSERT INTO sync_state (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    @staticmethod
    def _sync_delete(connection, key: str) -> None:
        connection.execute("DELETE FROM sync_state WHERE key = ?", (key,))

    def get_binding(self) -> str | None:
        connection = self._connect()
        try:
            return self._sync_get(connection, SYNC_STATE_CLOUD_USER)
        finally:
            connection.close()

    def ensure_device_identity(self) -> dict[str, str]:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            device_id = self._sync_get(connection, SYNC_STATE_DEVICE_ID)
            if not device_id:
                device_id = uuid7()
                self._sync_set(connection, SYNC_STATE_DEVICE_ID, device_id)
            device_name = self._sync_get(connection, SYNC_STATE_DEVICE_NAME)
            if not device_name:
                device_name = _device_default_name(self.app)
                self._sync_set(connection, SYNC_STATE_DEVICE_NAME, device_name)
            platform = self._sync_get(connection, SYNC_STATE_DEVICE_PLATFORM)
            if not platform:
                platform = _default_platform()
                self._sync_set(connection, SYNC_STATE_DEVICE_PLATFORM, platform)
            connection.commit()
            return {"id": device_id, "name": device_name, "platform": platform}
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _load_cached_session_metadata(
        self, user_id: str
    ) -> tuple[str | None, dict[str, Any] | None, dict[str, Any] | None]:
        connection = self._connect()
        try:
            email = self._sync_get(connection, SYNC_STATE_ACCOUNT_EMAIL)
            raw_profile = self._sync_get(connection, SYNC_STATE_PROFILE_JSON)
            raw_device = self._sync_get(connection, SYNC_STATE_DEVICE_INFO)
        finally:
            connection.close()
        profile = None
        if raw_profile:
            try:
                candidate = json.loads(raw_profile)
                profile = self._normalise_cached_profile(candidate, user_id)
            except Exception:
                profile = None
        device = None
        if raw_device:
            try:
                candidate = json.loads(raw_device)
                device = self._normalise_cached_device(candidate)
            except Exception:
                device = None
        if email is not None and not email.strip():
            email = None
        return email, profile, device

    @staticmethod
    def _normalise_cached_profile(candidate: Any, user_id: str) -> dict[str, Any] | None:
        if not isinstance(candidate, dict):
            return None
        if candidate.get("user_id") != user_id:
            return None
        display_name = candidate.get("display_name")
        timezone = candidate.get("timezone")
        daily_goal = candidate.get("daily_goal_minutes")
        if (
            not isinstance(display_name, str)
            or not isinstance(timezone, str)
            or isinstance(daily_goal, bool)
            or not isinstance(daily_goal, int)
        ):
            return None
        return {
            "user_id": user_id,
            "display_name": display_name,
            "timezone": timezone,
            "daily_goal_minutes": daily_goal,
        }

    @staticmethod
    def _normalise_cached_device(candidate: Any) -> dict[str, Any] | None:
        if not isinstance(candidate, dict):
            return None
        device_id = candidate.get("id")
        name = candidate.get("name")
        platform = candidate.get("platform")
        is_primary = candidate.get("is_primary")
        if (
            not isinstance(device_id, str)
            or not isinstance(name, str)
            or not isinstance(platform, str)
            or not isinstance(is_primary, bool)
        ):
            return None
        return {
            "id": device_id,
            "name": name,
            "platform": platform,
            "is_primary": is_primary,
            "created_at": candidate.get("created_at")
            if isinstance(candidate.get("created_at"), str)
            else None,
        }

    def _save_account_metadata(
        self,
        user_id: str,
        email: str | None,
        profile: dict[str, Any],
        device: dict[str, Any] | None,
    ) -> None:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            bound = self._sync_get(connection, SYNC_STATE_CLOUD_USER)
            if bound is None:
                self._sync_set(connection, SYNC_STATE_CLOUD_USER, user_id)
            elif bound != user_id:
                raise AccountError(
                    409,
                    "account_mismatch",
                    "This local workspace is already bound to a different cloud "
                    "account. Use a separate data directory/database for another "
                    "account; existing local data is never merged.",
                )
            if email:
                self._sync_set(connection, SYNC_STATE_ACCOUNT_EMAIL, email)
            self._sync_set(connection, SYNC_STATE_PROFILE_JSON, json.dumps(profile))
            if device is not None:
                self._sync_set(connection, SYNC_STATE_DEVICE_INFO, json.dumps(device))
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _clear_cached_account_metadata(self) -> None:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            self._sync_delete(connection, SYNC_STATE_ACCOUNT_EMAIL)
            self._sync_delete(connection, SYNC_STATE_PROFILE_JSON)
            self._sync_delete(connection, SYNC_STATE_DEVICE_INFO)
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    # ----------------------------------------------------------- error mapping
    @staticmethod
    def _from_auth_error(exc: AuthError, *, context: str = "login") -> AccountError:
        if isinstance(exc, AuthInvalidCredentials):
            return AccountError(401, "invalid_credentials", exc.message)
        if isinstance(exc, AuthInvalidGrant):
            return AccountError(401, "sign_in_required", exc.message)
        if isinstance(exc, AuthNetworkError):
            return AccountError(503, "auth_network_error", exc.message)
        if isinstance(exc, AuthRateLimited):
            return AccountError(
                429,
                "auth_rate_limited",
                exc.message,
                retry_after=getattr(exc, "retry_after", None),
            )
        if isinstance(exc, AuthUpstreamError):
            return AccountError(
                503,
                "auth_service_unavailable",
                exc.message,
                retry_after=getattr(exc, "retry_after", None),
            )
        if isinstance(exc, AuthUnauthorized):
            return AccountError(
                401,
                "sign_in_required",
                "Your cloud session has expired. Sign in again to sync.",
            )
        if isinstance(exc, AuthConfigError):
            return AccountError(503, "auth_not_configured", exc.message)
        if isinstance(exc, AuthForbidden):
            if context == "device":
                return AccountError(
                    409,
                    "device_registration_failed",
                    "This device could not be registered for the signed-in account.",
                )
            return AccountError(
                403,
                "cloud_permission_denied",
                "The cloud account is not permitted to perform this action.",
            )
        if isinstance(exc, AuthApiError):
            if context == "device":
                if exc.api_code == "PGRST202" or exc.status_code == 404:
                    return AccountError(
                        502,
                        "device_registration_unavailable",
                        "The cloud project does not have the device registration "
                        "function yet. Apply the Phase 4 Supabase migration, then "
                        "sign in again.",
                    )
                return AccountError(
                    502,
                    "device_registration_failed",
                    "This device could not be registered with the cloud project.",
                )
            if context == "profile":
                if (
                    exc.api_code == "invalid_timezone"
                    or exc.api_message == "invalid_timezone"
                ):
                    return AccountError(
                        400,
                        "invalid_timezone",
                        "Choose a valid IANA timezone such as Asia/Kolkata.",
                    )
                return AccountError(
                    502,
                    "profile_update_failed",
                    "The profile could not be updated in the cloud workspace.",
                )
            if context == "sync":
                if exc.api_code == "PGRST202" or exc.status_code == 404:
                    return AccountError(
                        502,
                        "sync_unavailable",
                        "The cloud sync endpoint is not available. Ensure the "
                        "shared-platform migrations are applied, then try again.",
                    )
                return AccountError(
                    502,
                    "sync_request_failed",
                    "The cloud sync request could not be completed.",
                    retry_after=getattr(exc, "retry_after", None),
                )
            return AccountError(
                502,
                "auth_service_unavailable",
                "The cloud account request could not be completed.",
                retry_after=getattr(exc, "retry_after", None),
            )
        if isinstance(exc, AuthProtocolError):
            if context == "device":
                return AccountError(
                    502,
                    "device_registration_failed",
                    "This device could not be registered with the cloud project.",
                )
            if context == "profile":
                return AccountError(
                    502,
                    "profile_update_failed",
                    "The profile could not be updated in the cloud workspace.",
                )
            if context == "sync":
                return AccountError(
                    502,
                    "sync_protocol_error",
                    "The cloud sync service returned an unexpected response.",
                )
        return AccountError(
            502,
            "auth_protocol_error",
            "The cloud account service returned an unexpected response.",
        )

    def startup_error(self) -> AccountError | None:
        """Return a safe preflight error for config, session key or keyring."""
        if self._config_error is not None:
            return self._config_error
        if self._session_key_error is not None:
            return self._session_key_error
        probe = getattr(self._vault, "check_available", None)
        if callable(probe):
            try:
                probe()
            except CredentialStorageError as exc:
                return self._credential_error(exc)
            except Exception:
                return self._credential_error(CredentialStorageError())
        return None

    def _require_client(self) -> SupabaseAuthClient:
        if self._config_error is not None:
            raise self._config_error
        if self._session_key_error is not None:
            raise self._session_key_error
        if self._client is None:
            raise AccountError(
                503,
                "auth_not_configured",
                "Cloud account sign-in is not configured in this workspace.",
            )
        return self._client

    def api_client(self) -> SupabaseAuthClient:
        """Return the configured Supabase HTTPS client or a safe error."""
        return self._require_client()

    def _credential_error(self, exc: CredentialStorageError) -> AccountError:
        return AccountError(503, "credential_storage_unavailable", str(exc))

    def _best_effort_sign_out(self, access_token: str | None) -> None:
        if not access_token:
            return
        client = self._client
        if client is None:
            return
        try:
            client.sign_out(access_token)
        except Exception:
            pass

    # --------------------------------------------------------------- login flow
    def login(self, email: str, password: str) -> dict[str, Any]:
        startup = self.startup_error()
        if startup is not None:
            raise startup
        client = self._require_client()
        try:
            tokens = client.sign_in_with_password(email, password)
        except AuthError as exc:
            raise self._from_auth_error(exc) from exc

        bound = self.get_binding()
        if bound is not None and bound != tokens.user_id:
            self._best_effort_sign_out(tokens.access_token)
            raise AccountError(
                409,
                "account_mismatch",
                "This local workspace is already bound to a different cloud "
                "account. Use a separate data directory/database for another "
                "account; existing local data is never merged.",
            )

        identity = self.ensure_device_identity()
        try:
            profile = client.ensure_profile(
                tokens.access_token, tokens.user_id, tokens.email
            )
        except AuthError as exc:
            self._best_effort_sign_out(tokens.access_token)
            raise self._from_auth_error(exc, context="profile") from exc

        try:
            device = client.register_device(
                tokens.access_token,
                device_id=identity["id"],
                name=identity["name"],
                platform=identity["platform"],
                client_version=None,
            )
        except AuthError as exc:
            self._best_effort_sign_out(tokens.access_token)
            raise self._from_auth_error(exc, context="device") from exc

        try:
            self._vault.set_refresh_token(tokens.user_id, tokens.refresh_token)
        except CredentialStorageError as exc:
            self._best_effort_sign_out(tokens.access_token)
            raise self._credential_error(exc) from exc
        except Exception as exc:
            self._best_effort_sign_out(tokens.access_token)
            raise self._credential_error(CredentialStorageError()) from exc

        try:
            self._save_account_metadata(tokens.user_id, tokens.email, profile, device)
        except BaseException:
            try:
                self._vault.delete_refresh_token(tokens.user_id)
            except Exception:
                pass
            self._best_effort_sign_out(tokens.access_token)
            raise

        state = _LiveSession(
            user_id=tokens.user_id,
            email=tokens.email,
            display_name=profile["display_name"],
            timezone=profile["timezone"],
            daily_goal_minutes=profile["daily_goal_minutes"],
            access_token=tokens.access_token,
            access_expires_at=self._clock() + tokens.expires_in,
            device=device,
            last_error=None,
            profile_cached=True,
        )
        with self._lock:
            self._live[tokens.user_id] = state
        return self._state_to_payload(state)

    # ------------------------------------------------------------ refresh flow
    def _clear_live_state(self, user_id: str) -> None:
        with self._lock:
            self._live.pop(user_id, None)

    def _refresh_access_token(
        self,
        user_id: str,
        *,
        stale_token: str | None = None,
        create_offline_on_network_error: bool = False,
    ) -> _LiveSession:
        """Refresh one user's access token with a single shared lock.

        The rotated refresh token is written to the credential store before the
        new access token is returned or stored in memory.
        """
        with self._refresh_lock:
            now = self._clock()
            with self._lock:
                current = self._live.get(user_id)
                if (
                    current is not None
                    and current.access_token
                    and now < current.access_expires_at - 5
                    and (
                        stale_token is None
                        or current.access_token != stale_token
                    )
                ):
                    return current
            client = self._require_client()
            try:
                refresh_token = self._vault.get_refresh_token(user_id)
            except CredentialStorageError as exc:
                raise self._credential_error(exc) from exc
            except Exception as exc:
                raise self._credential_error(CredentialStorageError()) from exc
            if not refresh_token:
                self._clear_live_state(user_id)
                raise AccountError(
                    401,
                    "sign_in_required",
                    "Your cloud session has ended. Sign in again to sync.",
                )
            try:
                tokens = client.refresh(refresh_token, expected_user_id=user_id)
            except AuthInvalidGrant as exc:
                try:
                    self._vault.delete_refresh_token(user_id)
                except Exception:
                    pass
                self._clear_live_state(user_id)
                raise AccountError(401, "sign_in_required", exc.message) from exc
            except AuthError as exc:
                mapped = self._from_auth_error(exc)
                if isinstance(exc, (AuthNetworkError, AuthUpstreamError, AuthRateLimited)):
                    if create_offline_on_network_error:
                        state = self._make_offline_state(user_id, mapped)
                        with self._lock:
                            self._live[user_id] = state
                        return state
                raise mapped from exc

            try:
                self._vault.set_refresh_token(user_id, tokens.refresh_token)
            except CredentialStorageError as exc:
                self._clear_live_state(user_id)
                raise self._credential_error(exc) from exc
            except Exception as exc:
                self._clear_live_state(user_id)
                raise self._credential_error(CredentialStorageError()) from exc

            email, profile, device = self._load_cached_session_metadata(user_id)
            refreshed_at = self._clock()
            with self._lock:
                existing = self._live.get(user_id)
                if existing is None:
                    cached_email = email or tokens.email
                    cached_profile = profile or {
                        "user_id": user_id,
                        "display_name": SupabaseAuthClient.default_display_name(
                            cached_email
                        ),
                        "timezone": DEFAULT_TIMEZONE,
                        "daily_goal_minutes": DEFAULT_DAILY_GOAL_MINUTES,
                    }
                    state = _LiveSession(
                        user_id=user_id,
                        email=cached_email,
                        display_name=cached_profile["display_name"],
                        timezone=cached_profile["timezone"],
                        daily_goal_minutes=cached_profile["daily_goal_minutes"],
                        access_token=tokens.access_token,
                        access_expires_at=refreshed_at + tokens.expires_in,
                        device=device,
                        last_error=None,
                        profile_cached=profile is not None,
                    )
                    self._live[user_id] = state
                else:
                    state = existing
                    state.access_token = tokens.access_token
                    state.access_expires_at = refreshed_at + tokens.expires_in
                    if tokens.email and not state.email:
                        state.email = tokens.email
                    state.last_error = None
                return state

    def _make_offline_state(
        self, user_id: str, error: AccountError
    ) -> _LiveSession:
        email, profile, device = self._load_cached_session_metadata(user_id)
        cached_profile = profile or {
            "user_id": user_id,
            "display_name": SupabaseAuthClient.default_display_name(email),
            "timezone": DEFAULT_TIMEZONE,
            "daily_goal_minutes": DEFAULT_DAILY_GOAL_MINUTES,
        }
        with self._lock:
            existing = self._live.get(user_id)
            if existing is not None:
                existing.last_error = error
                return existing
            state = _LiveSession(
                user_id=user_id,
                email=email,
                display_name=cached_profile["display_name"],
                timezone=cached_profile["timezone"],
                daily_goal_minutes=cached_profile["daily_goal_minutes"],
                access_token=None,
                access_expires_at=0.0,
                device=device or self._local_device_payload(),
                last_error=error,
                profile_cached=profile is not None,
            )
            self._live[user_id] = state
            return state

    def _local_device_payload(self) -> dict[str, Any]:
        identity = self.ensure_device_identity()
        return {
            "id": identity["id"],
            "name": identity["name"],
            "platform": identity["platform"],
            "is_primary": None,
            "created_at": None,
        }

    def get_live_session(self, user_id: str) -> _LiveSession:
        with self._lock:
            existing = self._live.get(user_id)
        if existing is not None:
            return existing
        bound = self.get_binding()
        if bound is not None and bound != user_id:
            raise AccountError(
                401,
                "sign_in_required",
                "The local workspace binding does not match this account. Sign in again.",
            )
        self._require_client()
        return self._refresh_access_token(
            user_id, create_offline_on_network_error=True
        )

    def _valid_access_token(self, user_id: str) -> str:
        with self._lock:
            state = self._live.get(user_id)
        if state is None:
            state = self.get_live_session(user_id)
        now = self._clock()
        if (
            state.access_token
            and state.access_expires_at - TOKEN_REFRESH_SKEW_SECONDS > now
        ):
            return state.access_token
        stale = state.access_token
        refreshed = self._refresh_access_token(user_id, stale_token=stale)
        if not refreshed.access_token:
            raise AccountError(
                401,
                "sign_in_required",
                "Your cloud session has ended. Sign in again to sync.",
            )
        return refreshed.access_token

    def _call_with_token_retry(
        self,
        user_id: str,
        operation: Callable[[str], Any],
        *,
        context: str,
    ) -> Any:
        token = self._valid_access_token(user_id)
        try:
            result = operation(token)
        except AuthUnauthorized as first_error:
            try:
                token = self._refresh_access_token(
                    user_id, stale_token=token
                ).access_token
            except AccountError:
                raise
            if not token:
                raise AccountError(
                    401, "sign_in_required", first_error.message
                ) from first_error
            try:
                result = operation(token)
            except AuthUnauthorized as second_error:
                self._clear_live_state(user_id)
                raise AccountError(
                    401,
                    "sign_in_required",
                    "Your cloud session has expired. Sign in again to sync.",
                ) from second_error
            except AuthError as second_api_error:
                raise self._from_auth_error(
                    second_api_error, context=context
                ) from second_api_error
        except AuthError as exc:
            raise self._from_auth_error(exc, context=context) from exc
        with self._lock:
            state = self._live.get(user_id)
            if state is not None:
                state.last_error = None
        return result

    def _account_api_call(
        self,
        user_id: str,
        operation: Callable[[str], dict[str, Any]],
        *,
        context: str,
    ) -> dict[str, Any]:
        return self._call_with_token_retry(
            user_id, operation, context=context
        )

    def sync_api_call(
        self,
        user_id: str,
        operation: Callable[[str], Any],
    ) -> Any:
        """Run one cloud sync operation with a single coordinated 401 retry."""
        return self._call_with_token_retry(user_id, operation, context="sync")

    # -------------------------------------------------------- shared dashboard
    def get_shared_dashboard(
        self,
        user_id: str,
        *,
        connection_id: str | None = None,
        allow_stale: bool = True,
    ) -> dict[str, Any]:
        client = self._require_client()
        with self._lock:
            state = self._live.get(user_id)
            if state is None:
                raise AccountError(401, "not_signed_in", "Sign in to view the shared dashboard.")

        from .sync.client import SyncApiClient

        sync_client = SyncApiClient(client)

        def operation(token: str) -> dict[str, Any]:
            return sync_client.get_shared_dashboard(
                token,
                connection_id=connection_id,
            )

        try:
            payload = self.sync_api_call(user_id, operation)
        except AccountError:
            if allow_stale:
                cached = self.read_shared_dashboard_cache()
                if cached is not None:
                    cached["stale"] = True
                    cached["cache_used"] = True
                    return cached
            raise

        cached_at = None
        with self._lock:
            cached_at = self._utc_iso()
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            self._sync_set(connection, "last_dashboard_cache_json", json.dumps(payload))
            self._sync_set(connection, "last_dashboard_cache_at", cached_at)
            connection.commit()
        finally:
            connection.close()
        payload = dict(payload)
        payload["stale"] = False
        payload["cached_at"] = cached_at
        return payload

    def read_shared_dashboard_cache(self) -> dict[str, Any] | None:
        connection = self._connect()
        try:
            raw = self._sync_get(connection, "last_dashboard_cache_json")
            cached_at = self._sync_get(connection, "last_dashboard_cache_at")
        finally:
            connection.close()
        if not raw:
            return None
        try:
            payload = json.loads(raw)
        except Exception:
            return None
        if not isinstance(payload, dict):
            return None
        payload = dict(payload)
        payload["cached_at"] = cached_at
        payload["stale"] = True
        payload["cache_used"] = True
        return payload

    def request_connection(self, user_id: str, partner_user_id: str) -> dict[str, str]:
        client = self._require_client()
        from .sync.client import SyncApiClient
        sync_client = SyncApiClient(client)

        def operation(token: str) -> str:
            return sync_client.request_connection(token, partner_user_id)

        connection_id = self.sync_api_call(user_id, operation)
        return {"connection_id": connection_id}

    def respond_connection(self, user_id: str, connection_id: str, accept: bool) -> dict[str, bool]:
        client = self._require_client()
        from .sync.client import SyncApiClient
        sync_client = SyncApiClient(client)

        def operation(token: str) -> None:
            sync_client.respond_connection(token, connection_id, accept)

        self.sync_api_call(user_id, operation)
        return {"accepted": bool(accept)}

    def revoke_connection(self, user_id: str, connection_id: str) -> dict[str, bool]:
        client = self._require_client()
        from .sync.client import SyncApiClient
        sync_client = SyncApiClient(client)

        def operation(token: str) -> None:
            sync_client.revoke_connection(token, connection_id)

        self.sync_api_call(user_id, operation)
        return {"revoked": True}

    def set_shared_visibility(
        self,
        user_id: str,
        *,
        programme_id: str,
        connection_id: str,
        shared: bool,
    ) -> dict[str, bool]:
        client = self._require_client()
        from .sync.client import SyncApiClient
        sync_client = SyncApiClient(client)

        def operation(token: str) -> None:
            sync_client.set_programme_visibility(
                token,
                programme_id=programme_id,
                connection_id=connection_id,
                shared=shared,
            )

        self.sync_api_call(user_id, operation)
        return {"shared": bool(shared)}

    def _utc_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")

    # ---------------------------------------------------------------- profile
    def update_profile(self, user_id: str, fields: dict[str, Any]) -> dict[str, Any]:
        cleaned = _validate_profile_fields(fields)
        client = self._require_client()

        def operation(token: str) -> dict[str, Any]:
            return client.update_profile(token, user_id, cleaned)

        profile = self._account_api_call(user_id, operation, context="profile")
        with self._lock:
            state = self._live.get(user_id)
            if state is None:
                raise AccountError(401, "not_signed_in", "Sign in to update your profile.")
            state.display_name = profile["display_name"]
            state.timezone = profile["timezone"]
            state.daily_goal_minutes = profile["daily_goal_minutes"]
            email = state.email
            device = state.device
        self._save_account_metadata(user_id, email, profile, device)
        return self._state_to_payload(self._live[user_id])

    # ----------------------------------------------------------------- logout
    def logout(self, user_id: str | None) -> AccountError | None:
        access_token = None
        if user_id:
            with self._lock:
                state = self._live.pop(user_id, None)
                access_token = state.access_token if state else None
            error = None
            try:
                self._vault.delete_refresh_token(user_id)
            except CredentialStorageError as exc:
                error = self._credential_error(exc)
            except Exception:
                error = self._credential_error(CredentialStorageError())
            try:
                self._clear_cached_account_metadata()
            except Exception:
                pass
            # Local sign-out and vault cleanup finish before any optional
            # remote session revocation, so being offline never blocks logout.
            self._best_effort_sign_out(access_token)
            return error
        return None

    # ------------------------------------------------------------ session wire
    def _state_to_payload(self, state: _LiveSession) -> dict[str, Any]:
        device = state.device
        if device is None:
            try:
                device = self._local_device_payload()
            except Exception:
                device = None
        error = state.last_error
        return {
            "configured": self._client is not None,
            "signed_in": True,
            "account": {
                "user_id": state.user_id,
                "email": state.email,
                "display_name": state.display_name,
                "timezone": state.timezone,
                "daily_goal_minutes": state.daily_goal_minutes,
            },
            "device": device,
            "storage_ready": True,
            "sync_available": self._client is not None and error is None,
            "error": {"code": error.code, "message": error.message}
            if error is not None
            else None,
        }

    def signed_out_payload(
        self, error: AccountError | None = None
    ) -> dict[str, Any]:
        if error is None:
            error = self.startup_error()
        return {
            "configured": self._client is not None,
            "signed_in": False,
            "account": None,
            "device": None,
            "storage_ready": error is None
            or error.code != "credential_storage_unavailable",
            "sync_available": False,
            "error": {"code": error.code, "message": error.message}
            if error is not None
            else None,
        }


# ----------------------------------------------------------------- module API
def _service() -> AccountService:
    service = current_app.extensions.get("academy_account")
    if not isinstance(service, AccountService):  # pragma: no cover - defensive
        raise RuntimeError("Account service is not initialised.")
    return service


def get_service() -> AccountService:
    return _service()


def init_app(app: Flask) -> None:
    """Configure local session security, signing key and account service."""
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Strict"
    app.config["SESSION_COOKIE_SECURE"] = False

    if not app.config.get("SECRET_KEY"):
        key_path = app.config.get("SESSION_KEY_FILE")
        if key_path:
            path = Path(key_path)
        else:
            path = Path(app.config["DATABASE"]).parent / SESSION_SECRET_FILENAME
        try:
            app.config["SECRET_KEY"] = load_or_create_session_key(path)
        except SessionKeyError:
            app.config["SECRET_KEY"] = secrets.token_bytes(32)
            app.config["_SESSION_KEY_FAILED"] = True

    service = AccountService(
        app, clock=app.config.get("ACCOUNT_CLOCK") or _utc_now
    )
    app.extensions["academy_account"] = service


def _with_csrf(payload: dict[str, Any], csrf_token: str) -> dict[str, Any]:
    body = dict(payload)
    body["csrf_token"] = csrf_token
    return body


def session_response() -> dict[str, Any]:
    service = _service()
    csrf_token = ensure_csrf_token()
    user_id = session.get(SESSION_USER_KEY)
    if not isinstance(user_id, str) or not user_id:
        return _with_csrf(service.signed_out_payload(), csrf_token)
    try:
        state = service.get_live_session(user_id)
    except AccountError as exc:
        if exc.code in {
            "sign_in_required",
            "credential_storage_unavailable",
            "auth_not_configured",
            "session_storage_unavailable",
        }:
            csrf_token = clear_browser_session()
        return _with_csrf(service.signed_out_payload(exc), csrf_token)
    return _with_csrf(service._state_to_payload(state), csrf_token)


def _wake_cloud_sync(*, manual: bool = False) -> None:
    try:
        service = current_app.extensions.get("academy_sync")
    except RuntimeError:
        service = None
    if service is not None:
        try:
            service.wake(manual=manual)
        except Exception:
            pass


def login_response(email: str, password: str) -> dict[str, Any]:
    service = _service()
    payload = service.login(email, password)
    session.clear()
    session[SESSION_USER_KEY] = payload["account"]["user_id"]
    session.permanent = True
    csrf_token = rotate_csrf_token()
    _wake_cloud_sync(manual=True)
    return _with_csrf(payload, csrf_token)


def logout_response() -> dict[str, Any]:
    service = _service()
    user_id = session.get(SESSION_USER_KEY)
    session.clear()
    error = service.logout(user_id if isinstance(user_id, str) else None)
    csrf_token = rotate_csrf_token()
    payload = service.signed_out_payload(error)
    return _with_csrf(payload, csrf_token)


def profile_response(data: Any) -> dict[str, Any]:
    service = _service()
    user_id = session.get(SESSION_USER_KEY)
    if not isinstance(user_id, str) or not user_id:
        raise AccountError(401, "not_signed_in", "Sign in to update your profile.")
    try:
        payload = service.update_profile(user_id, data)
    except AccountError as exc:
        if exc.code == "sign_in_required":
            clear_browser_session()
        raise
    csrf_token = ensure_csrf_token()
    return _with_csrf(payload, csrf_token)


# ---------------------------------------------------------------------------
# Administrator authorization for learner curriculum assignments
# ---------------------------------------------------------------------------

ADMIN_USER_IDS_KEY = "ADMIN_USER_IDS"
SUPABASE_SERVICE_ROLE_KEY_KEY = "SUPABASE_SERVICE_ROLE_KEY"


def _read_admin_user_ids(app: Flask) -> set[str]:
    """Return the configured administrator user IDs, or an empty set.

    Fails closed: if ``ADMIN_USER_IDS`` is not configured, no user is an
    administrator and assignment-mutating endpoints reject all requests.
    """
    raw = app.config.get(ADMIN_USER_IDS_KEY)
    if not raw:
        return set()
    if isinstance(raw, str):
        return {uid.strip() for uid in raw.split(",") if uid.strip()}
    if isinstance(raw, (list, tuple, set)):
        return {str(uid).strip() for uid in raw if str(uid).strip()}
    return set()


def is_admin(user_id: str, app: Flask | None = None) -> bool:
    """Return True when ``user_id`` is a configured administrator.

    Fails closed: missing or empty configuration means no administrators.
    """
    if app is None:
        try:
            app = current_app  # type: ignore[name-defined]
        except Exception:
            return False
    return user_id in _read_admin_user_ids(app)


def _require_admin(user_id: str, app: Flask) -> None:
    """Raise AccountError(403) when ``user_id`` is not an administrator."""
    if not is_admin(user_id, app):
        raise AccountError(
            403,
            "admin_required",
            "Only an administrator can modify learner curriculum assignments.",
        )


def _service_role_headers(app: Flask) -> dict[str, str]:
    """Build headers for backend-only Supabase service-role calls.

    The service-role key is read from configuration and is never returned to
    the frontend.  Fails closed when the key is missing.
    """
    key = app.config.get(SUPABASE_SERVICE_ROLE_KEY_KEY) or os.environ.get(
        "SUPABASE_SERVICE_ROLE_KEY"
    )
    if not key or not isinstance(key, str) or not key.strip():
        raise AccountError(
            503,
            "service_role_not_configured",
            "The service-role key is not configured for this workspace.",
        )
    url = app.config.get("SUPABASE_URL") or os.environ.get("SUPABASE_URL", "")
    if not url or not isinstance(url, str) or not url.strip():
        raise AccountError(
            503,
            "supabase_url_not_configured",
            "The Supabase URL is not configured for this workspace.",
        )
    return {
        "apikey": key.strip(),
        "Authorization": f"Bearer {key.strip()}",
        "base_url": url.rstrip("/"),
    }


def admin_assign_programme(
    admin_user_id: str, target_owner_id: str, programme_id: str, app: Flask
) -> dict[str, str]:
    """Assign a programme to a learner (administrator only).

    Uses the backend-only service-role client so RLS does not block the
    server-side mutation.  The assignment is idempotent: re-assigning the
    same learner/programme pair is a no-op.
    """
    _require_admin(admin_user_id, app)
    headers = _service_role_headers(app)

    with httpx.Client(
        base_url=headers["base_url"],
        headers={
            "apikey": headers["apikey"],
            "Authorization": headers["Authorization"],
            "Prefer": "resolution=merge-duplicates,return=minimal",
        },
        timeout=30,
    ) as client:
        response = client.post(
            "/rest/v1/learner_curriculum_assignments",
            params={"on_conflict": "owner_id,programme_id"},
            json={
                "owner_id": target_owner_id,
                "programme_id": programme_id,
            },
        )
        if response.is_error:
            raise AccountError(
                502,
                "assignment_failed",
                "Could not assign programme.",
            )
    return {"owner_id": target_owner_id, "programme_id": programme_id, "status": "assigned"}


def admin_remove_assignment(
    admin_user_id: str, target_owner_id: str, programme_id: str, app: Flask
) -> dict[str, str]:
    """Remove a learner's programme assignment (administrator only).

    Only the assignment row is deleted.  Historical progress, quiz attempts
    and start dates for the learner/programme pair are preserved in their
    own tables.
    """
    _require_admin(admin_user_id, app)
    headers = _service_role_headers(app)

    with httpx.Client(
        base_url=headers["base_url"],
        headers={
            "apikey": headers["apikey"],
            "Authorization": headers["Authorization"],
        },
        timeout=30,
    ) as client:
        response = client.delete(
            "/rest/v1/learner_curriculum_assignments",
            params={
                "owner_id": f"eq.{target_owner_id}",
                "programme_id": f"eq.{programme_id}",
            },
        )
        if response.is_error:
            raise AccountError(
                502,
                "assignment_removal_failed",
                "Could not remove assignment.",
            )
    return {"owner_id": target_owner_id, "programme_id": programme_id, "status": "removed"}
