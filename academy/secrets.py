"""Secure refresh-token storage backed by the operating system keyring.

The application must never fall back to plaintext files, SQLite, configuration
or browser storage for refresh tokens.  ``keyring`` is used directly so the
Windows backend stores credentials in Windows Credential Manager.  Any missing
or failing backend is reported explicitly through :class:`CredentialStorageError`
and callers fail closed.
"""

from __future__ import annotations

from typing import Any


class CredentialStorageError(RuntimeError):
    """Raised when the OS credential store cannot be used safely."""

    def __init__(self) -> None:
        super().__init__(
            "Secure credential storage (Windows Credential Manager) is "
            "unavailable, so cloud sign-in and token persistence are disabled. "
            "No tokens were saved. Local learning still works offline."
        )


def keyring_service_name(supabase_url: str) -> str:
    """Return one fixed keyring service namespace for a Supabase project URL."""
    normalized = str(supabase_url or "").strip().rstrip("/").lower()
    return f"GSoC Academy ({normalized})"


class KeyringStore:
    """Store one refresh token per cloud user through ``keyring``.

    ``keyring_module`` is injectable for automated tests.  In production it is
    the real :mod:`keyring` package and therefore the configured OS backend
    (Windows Credential Manager on Windows).  No credential value is ever
    included in exception messages.
    """

    def __init__(
        self,
        service_name: str,
        *,
        keyring_module: Any | None = None,
    ) -> None:
        self.service_name = str(service_name)
        self._keyring_module = keyring_module

    def _load_module(self) -> Any:
        if self._keyring_module is not None:
            return self._keyring_module
        try:
            import keyring  # type: ignore[import-not-found]
        except Exception as exc:  # pragma: no cover - dependency is pinned
            raise CredentialStorageError() from exc
        return keyring

    def _require_backend(self) -> Any:
        module = self._load_module()
        try:
            backend = module.get_keyring()
        except Exception as exc:
            raise CredentialStorageError() from exc
        backend_type = type(backend)
        module_name = str(getattr(backend_type, "__module__", "")).lower()
        name = str(getattr(backend_type, "__name__", "")).lower()
        if (
            module_name.endswith(".fail")
            or module_name.endswith(".null")
            or "failkeyring" in name
            or "nullkeyring" in name
        ):
            raise CredentialStorageError()
        return backend

    def check_available(self) -> None:
        """Raise when no usable OS credential backend is available.

        This only asks keyring for its configured backend; it neither reads nor
        writes any credential.  Callers use it to fail closed before sign-in.
        """
        self._require_backend()

    @staticmethod
    def _validate_user_id(user_id: str) -> str:
        if not isinstance(user_id, str) or not user_id.strip():
            raise CredentialStorageError()
        return user_id.strip()

    def set_refresh_token(self, user_id: str, token: str) -> None:
        """Persist ``token`` under the fixed service and ``user_id`` account."""
        username = self._validate_user_id(user_id)
        if not isinstance(token, str) or not token.strip():
            raise CredentialStorageError()
        backend = self._require_backend()
        try:
            backend.set_password(self.service_name, username, token)
        except Exception as exc:
            raise CredentialStorageError() from exc

    def get_refresh_token(self, user_id: str) -> str | None:
        """Read the stored refresh token, or ``None`` when none exists."""
        username = self._validate_user_id(user_id)
        backend = self._require_backend()
        try:
            value = backend.get_password(self.service_name, username)
        except Exception as exc:
            raise CredentialStorageError() from exc
        if value is None:
            return None
        if not isinstance(value, str):
            raise CredentialStorageError()
        return value if value.strip() else None

    def delete_refresh_token(self, user_id: str) -> None:
        """Delete the stored token; deleting an absent token is a no-op."""
        username = self._validate_user_id(user_id)
        backend = self._require_backend()
        try:
            backend.delete_password(self.service_name, username)
        except Exception as exc:
            # keyring raises PasswordDeleteError when there is nothing to
            # delete.  Treat only that class as an idempotent success.
            if type(exc).__name__ == "PasswordDeleteError":
                return
            try:
                from keyring.errors import PasswordDeleteError
            except Exception:  # pragma: no cover - defensive
                PasswordDeleteError = ()  # type: ignore[assignment,misc]
            if isinstance(exc, PasswordDeleteError):
                return
            raise CredentialStorageError() from exc


class InMemoryCredentialStore:
    """In-memory refresh-token store for cloud/Linux deployments.

    Tokens live only in process memory and are lost when the server restarts.
    This is acceptable for cloud hosting where the OS keyring is unavailable;
    the browser never receives refresh tokens, and all access tokens are
    short-lived.  Use this only when the OS credential store is not available.
    """

    def __init__(self) -> None:
        self._tokens: dict[str, str] = {}

    def check_available(self) -> None:
        """Always available in memory."""
        return None

    def set_refresh_token(self, user_id: str, token: str) -> None:
        if not isinstance(user_id, str) or not user_id.strip():
            raise CredentialStorageError()
        if not isinstance(token, str) or not token.strip():
            raise CredentialStorageError()
        self._tokens[user_id.strip()] = token.strip()

    def get_refresh_token(self, user_id: str) -> str | None:
        if not isinstance(user_id, str) or not user_id.strip():
            raise CredentialStorageError()
        return self._tokens.get(user_id.strip())

    def delete_refresh_token(self, user_id: str) -> None:
        if not isinstance(user_id, str) or not user_id.strip():
            raise CredentialStorageError()
        self._tokens.pop(user_id.strip(), None)

