"""Phase 4 authentication, secure token storage and device registration tests.

All cloud traffic goes through an in-memory ``httpx.MockTransport`` and all
credential storage through an injected fake store, so no test touches the
network, Windows Credential Manager or real learner data.
"""

from __future__ import annotations

import json
import logging
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import httpx
import pytest

from academy import create_app
from academy.auth_client import (
    AuthApiError,
    AuthConfigError,
    AuthForbidden,
    AuthInvalidCredentials,
    AuthInvalidGrant,
    AuthNetworkError,
    AuthProtocolError,
    AuthRateLimited,
    AuthUpstreamError,
    SupabaseAuthClient,
    normalize_supabase_url,
    validate_public_key,
)
from academy.db import connect
from academy.secrets import (
    CredentialStorageError,
    KeyringStore,
    keyring_service_name,
)


BASE_URL = "https://academy-test.supabase.co"
PUBLIC_KEY = "sb_publishable_test_key"
VALID_TIMEZONES = {"Asia/Kolkata", "UTC", "Europe/London", "America/New_York"}


class FakeClock:
    def __init__(self, value: float = 1_000_000.0) -> None:
        self.value = value

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class FakeCredentialStore:
    """In-memory stand-in for KeyringStore with switchable failure modes."""

    def __init__(self) -> None:
        self.tokens: dict[str, str] = {}
        self.fail_probe = False
        self.fail_set = False
        self.fail_get = False
        self.fail_delete = False
        self.set_history: list[tuple[str, str]] = []
        self.delete_history: list[str] = []

    def check_available(self) -> None:
        if self.fail_probe:
            raise CredentialStorageError()

    def set_refresh_token(self, user_id: str, token: str) -> None:
        if self.fail_set:
            raise CredentialStorageError()
        self.tokens[user_id] = token
        self.set_history.append((user_id, token))

    def get_refresh_token(self, user_id: str) -> str | None:
        if self.fail_get:
            raise CredentialStorageError()
        return self.tokens.get(user_id)

    def delete_refresh_token(self, user_id: str) -> None:
        if self.fail_delete:
            raise CredentialStorageError()
        self.tokens.pop(user_id, None)
        self.delete_history.append(user_id)


class FakeSupabase:
    """Small stateful Auth + PostgREST service behind an httpx transport."""

    def __init__(self, *, expires_in: int = 3600) -> None:
        self.assignments: dict[str, set[str]] = {}
        self.start_dates: dict[tuple[str, str], str] = {}
        self.expires_in = expires_in
        self.lock = threading.RLock()
        self.users: dict[str, dict[str, str]] = {}
        self.profiles: dict[str, dict[str, Any]] = {}
        self.devices: dict[str, dict[str, dict[str, Any]]] = {}
        self.access_tokens: dict[str, str] = {}
        self.refresh_tokens: dict[str, str] = {}
        self.issued_access_tokens: set[str] = set()
        self.issued_refresh_tokens: set[str] = set()
        self.requests: list[dict[str, Any]] = []
        self.fail_network = False
        self.force_refresh_invalid = False
        self.force_one_profile_401 = 0
        self.always_401_profile = False
        self.missing_device_rpc = False
        self.refresh_delay = 0.0
        self.refresh_calls = 0
        self.profile_patch_count = 0

    # ------------------------------------------------------------------ users
    def add_user(self, email: str, password: str) -> str:
        user_id = str(uuid.uuid4())
        self.users[email] = {
            "id": user_id,
            "email": email,
            "password": password,
        }
        return user_id

    def user_id(self, email: str) -> str:
        return self.users[email]["id"]

    def _issue_tokens_locked(self, email: str) -> dict[str, Any]:
        user = self.users[email]
        access = "access_" + uuid.uuid4().hex
        refresh = "refresh_" + uuid.uuid4().hex
        self.access_tokens[access] = user["id"]
        self.refresh_tokens[refresh] = email
        self.issued_access_tokens.add(access)
        self.issued_refresh_tokens.add(refresh)
        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": self.expires_in,
            "user": {"id": user["id"], "email": email},
        }

    def _user_for_bearer(self, request: httpx.Request) -> str | None:
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return None
        return self.access_tokens.get(header[len("Bearer ") :])

    def _json_body(self, request: httpx.Request) -> dict[str, Any]:
        if not request.content:
            return {}
        data = json.loads(request.content.decode("utf-8"))
        return data if isinstance(data, dict) else {}

    @staticmethod
    def _json(status: int, payload: Any) -> httpx.Response:
        return httpx.Response(status, json=payload)

    # --------------------------------------------------------------- requests
    def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        query = dict(request.url.params)
        body: dict[str, Any] | None = None
        if request.method in {"POST", "PATCH", "PUT"}:
            try:
                body = self._json_body(request)
            except Exception:
                body = None
        with self.lock:
            self.requests.append(
                {
                    "method": request.method,
                    "path": path,
                    "query": query,
                    "authorization": request.headers.get("Authorization"),
                    "body": body,
                }
            )
        if self.fail_network:
            raise httpx.ConnectError("simulated offline", request=request)

        if path == "/auth/v1/token" and request.method == "POST":
            return self._token(request, query, body or {})
        if path == "/auth/v1/logout" and request.method == "POST":
            return httpx.Response(204)
        if path.startswith("/rest/v1/"):
            return self._rest(request, path, query, body or {})
        return self._json(404, {"message": "not found"})

    def _token(
        self, request: httpx.Request, query: dict[str, str], body: dict[str, Any]
    ) -> httpx.Response:
        grant = query.get("grant_type")
        with self.lock:
            if grant == "password":
                email = body.get("email")
                password = body.get("password")
                user = self.users.get(email)
                if user is None or user["password"] != password:
                    return self._json(
                        400,
                        {
                            "code": "invalid_credentials",
                            "message": "Invalid login credentials",
                        },
                    )
                return self._json(200, self._issue_tokens_locked(email))
            if grant == "refresh_token":
                self.refresh_calls += 1
                token = body.get("refresh_token")
                if (
                    self.force_refresh_invalid
                    or token not in self.refresh_tokens
                ):
                    self.refresh_tokens.pop(token, None)
                    return self._json(
                        400,
                        {
                            "code": "invalid_grant",
                            "message": "Invalid Refresh Token",
                        },
                    )
                email = self.refresh_tokens.pop(token)
                payload = self._issue_tokens_locked(email)
            else:
                return self._json(400, {"code": "unsupported_grant_type"})
        if self.refresh_delay:
            time.sleep(self.refresh_delay)
        return self._json(200, payload)

    def _rest(
        self,
        request: httpx.Request,
        path: str,
        query: dict[str, str],
        body: dict[str, Any],
    ) -> httpx.Response:
        with self.lock:
            user_id = self._user_for_bearer(request)
            if user_id is None:
                return self._json(401, {"message": "JWT expired"})

            if path == "/rest/v1/learner_curriculum_assignments":
                assert query["owner_id"] == f"eq.{user_id}"
                return self._json(200, [
                    {"programme_id": pid} for pid in self.assignments.get(user_id, set())
                    if query["programme_id"] == f"eq.{pid}"
                ])
            if path == "/rest/v1/programmes":
                pid = query["id"].removeprefix("eq.")
                return self._json(200, [{"id": pid, "title": pid}])
            if path in {"/rest/v1/programme_weeks", "/rest/v1/activities",
                        "/rest/v1/activity_progress", "/rest/v1/curriculum_quizzes"}:
                return self._json(200, [])
            if path in {"/rest/v1/rpc/set_learner_start_date", "/rest/v1/rpc/get_learner_start_date"}:
                key = (user_id, body["p_programme_id"])
                if path.endswith("/set_learner_start_date"):
                    self.start_dates[key] = body["p_start_date"]
                return httpx.Response(200, content=json.dumps(self.start_dates.get(key)))
            if path == "/rest/v1/profiles":
                return self._profiles(request, user_id, query, body)
            if path == "/rest/v1/rpc/register_device" and request.method == "POST":
                return self._register_device(request, user_id, body)
        return self._json(404, {"message": "not found"})

    def _profiles(
        self,
        request: httpx.Request,
        user_id: str,
        query: dict[str, str],
        body: dict[str, Any],
    ) -> httpx.Response:
        if request.method == "PATCH" and self.force_one_profile_401 > 0:
            self.force_one_profile_401 -= 1
            return self._json(401, {"message": "JWT expired"})
        if request.method == "PATCH" and self.always_401_profile:
            return self._json(401, {"message": "JWT expired"})

        if request.method == "GET":
            profile = self.profiles.get(user_id)
            return self._json(200, [dict(profile)] if profile else [])
        if request.method == "POST":
            if user_id in self.profiles:
                return self._json(409, {"code": "23505", "message": "duplicate"})
            timezone = body.get("timezone", "Asia/Kolkata")
            if timezone not in VALID_TIMEZONES:
                return self._json(
                    400, {"code": "22023", "message": "invalid_timezone"}
                )
            display = str(body.get("display_name", "")).strip()
            if not display:
                return self._json(
                    400, {"code": "23514", "message": "invalid_display_name"}
                )
            goal = body.get("daily_goal_minutes", 90)
            profile = {
                "user_id": user_id,
                "display_name": display,
                "timezone": timezone,
                "daily_goal_minutes": goal,
                "created_at": "2026-12-25T00:00:00Z",
                "updated_at": "2026-12-25T00:00:00Z",
            }
            self.profiles[user_id] = profile
            return self._json(201, [dict(profile)])
        if request.method == "PATCH":
            self.profile_patch_count += 1
            expected = query.get("user_id")
            if expected != f"eq.{user_id}":
                return self._json(403, {"message": "forbidden"})
            profile = self.profiles.get(user_id)
            if profile is None:
                return self._json(200, [])
            candidate = dict(profile)
            for field in ("display_name", "timezone", "daily_goal_minutes"):
                if field in body:
                    candidate[field] = body[field]
            if candidate["timezone"] not in VALID_TIMEZONES:
                return self._json(
                    400, {"code": "22023", "message": "invalid_timezone"}
                )
            candidate["display_name"] = str(candidate["display_name"]).strip()
            if not candidate["display_name"]:
                return self._json(
                    400, {"code": "23514", "message": "invalid_display_name"}
                )
            candidate["updated_at"] = "2026-12-25T01:00:00Z"
            self.profiles[user_id] = candidate
            return self._json(200, [dict(candidate)])
        return self._json(405, {"message": "method not allowed"})

    def _register_device(
        self, request: httpx.Request, user_id: str, body: dict[str, Any]
    ) -> httpx.Response:
        if self.missing_device_rpc:
            return self._json(
                404,
                {
                    "code": "PGRST202",
                    "message": "Could not find the function public.register_device",
                },
            )
        device_id = body.get("p_device_id")
        name = body.get("p_name")
        platform = body.get("p_platform", "windows")
        client_version = body.get("p_client_version")
        try:
            uuid.UUID(str(device_id))
        except (TypeError, ValueError):
            return self._json(400, {"code": "22023", "message": "invalid_device_id"})
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
            return self._json(
                400, {"code": "22023", "message": "invalid_device_name"}
            )
        if not isinstance(platform, str) or not 1 <= len(platform.strip()) <= 40:
            return self._json(
                400, {"code": "22023", "message": "invalid_device_platform"}
            )
        if client_version is not None and len(str(client_version)) > 40:
            return self._json(
                400, {"code": "22023", "message": "invalid_client_version"}
            )
        owned = self.devices.setdefault(user_id, {})
        existing = owned.get(str(device_id))
        if existing is not None:
            existing.update(
                {
                    "name": name.strip(),
                    "platform": platform.strip(),
                    "client_version": client_version,
                    "last_seen_at": "2026-12-25T02:00:00Z",
                }
            )
            record = existing
        else:
            has_primary = any(
                row["is_primary"] and row.get("revoked_at") is None
                for row in owned.values()
            )
            record = {
                "id": str(device_id),
                "user_id": user_id,
                "name": name.strip(),
                "platform": platform.strip(),
                "client_version": client_version,
                "is_primary": not has_primary,
                "created_at": "2026-12-25T02:00:00Z",
                "last_seen_at": "2026-12-25T02:00:00Z",
                "revoked_at": None,
            }
            owned[str(device_id)] = record
        return self._json(
            200,
            {
                "id": record["id"],
                "name": record["name"],
                "platform": record["platform"],
                "client_version": record["client_version"],
                "is_primary": record["is_primary"],
                "created_at": record["created_at"],
                "last_seen_at": record["last_seen_at"],
            },
        )

    # --------------------------------------------------------------- utilities
    def refresh_tokens_for(self, user_id: str) -> list[str]:
        return [
            token
            for token, email in self.refresh_tokens.items()
            if self.users[email]["id"] == user_id
        ]

    def profile_patch_auth_headers(self) -> list[str | None]:
        return [
            request["authorization"]
            for request in self.requests
            if request["path"] == "/rest/v1/profiles"
            and request["method"] == "PATCH"
        ]


def _make_app(
    content_pack: Path,
    tmp_path: Path,
    *,
    server: FakeSupabase | None = None,
    store: Any | None = None,
    db_path: Path | None = None,
    clock: FakeClock | None = None,
    extra: dict[str, Any] | None = None,
):
    database = db_path or (tmp_path / "account.sqlite3")
    config: dict[str, Any] = {
        "DATABASE": str(database),
        "CONTENT_DIR": str(content_pack),
        "TESTING": True,
        "DEVICE_NAME": "Test Workstation",
        "CREDENTIAL_STORE": store if store is not None else FakeCredentialStore(),
    }
    if server is not None:
        config.update(
            {
                "SUPABASE_URL": BASE_URL,
                "SUPABASE_ANON_KEY": PUBLIC_KEY,
                "AUTH_HTTP_TRANSPORT": httpx.MockTransport(server.handle),
            }
        )
    if clock is not None:
        config["ACCOUNT_CLOCK"] = clock
    if extra:
        config.update(extra)
    app = create_app(config)
    return app, app.test_client(), database


def _session(client):
    response = client.get("/api/account/session")
    assert response.status_code == 200
    return response, response.get_json()


def _login(client, email: str, password: str):
    data = _session(client)[1]
    return client.post(
        "/api/account/login",
        json={"email": email, "password": password},
        headers={"X-CSRF-Token": data["csrf_token"]},
    )


def _profile_patch(client, csrf: str, **fields: Any):
    return client.patch(
        "/api/account/profile",
        json=fields,
        headers={"X-CSRF-Token": csrf},
    )


def _set_session_cookie(client, value: str) -> None:
    client.set_cookie("session", value, domain="localhost")


def _all_secrets(server: FakeSupabase, *, password: str | None = None) -> set[str]:
    secrets = set(server.issued_access_tokens) | set(server.issued_refresh_tokens)
    if password:
        secrets.add(password)
    return {value for value in secrets if value}


def _assert_response_has_no_secrets(response, secrets: set[str]) -> None:
    raw = response.get_data(as_text=True)
    header_text = "\n".join(f"{key}: {value}" for key, value in response.headers)
    for secret in secrets:
        assert secret not in raw
        assert secret not in header_text


def _assert_paths_have_no_secrets(root: Path, secrets: set[str]) -> None:
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        raw = path.read_bytes()
        for secret in secrets:
            assert secret.encode("utf-8") not in raw, (
                f"secret leaked into {path.name}"
            )


def _assert_database_has_no_secrets(db_path: Path, secrets: set[str]) -> None:
    connection = connect(db_path)
    try:
        tables = [
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        ]
        dump_parts = []
        for table in tables:
            rows = connection.execute(f'SELECT * FROM "{table}"').fetchall()
            dump_parts.extend(repr(tuple(row)) for row in rows)
        dump = "\n".join(dump_parts)
    finally:
        connection.close()
    for secret in secrets:
        assert secret not in dump
    _assert_paths_have_no_secrets(db_path.parent, secrets)


def _sync_value(db_path: Path, key: str) -> str | None:
    connection = connect(db_path)
    try:
        row = connection.execute(
            "SELECT value FROM sync_state WHERE key = ?", (key,)
        ).fetchone()
        return str(row["value"]) if row is not None else None
    finally:
        connection.close()


# --------------------------------------------------------------------------- tests
def test_auth_client_configuration_validation() -> None:
    assert normalize_supabase_url("https://Example.Supabase.co/") == (
        "https://example.supabase.co"
    )
    for bad in (
        "",
        "http://example.supabase.co",
        "https://user:pass@example.supabase.co",
        "https://example.supabase.co/path",
        "https://example.supabase.co?x=1",
        "https://example .supabase.co",
    ):
        with pytest.raises(AuthConfigError):
            normalize_supabase_url(bad)

    assert validate_public_key("sb_publishable_abc") == "sb_publishable_abc"
    for bad in ("", "sb_secret_abc", "sb_publishable_a b", "x" * 4097):
        with pytest.raises(AuthConfigError):
            validate_public_key(bad)

    import base64

    payload = base64.urlsafe_b64encode(
        json.dumps({"role": "service_role"}).encode("utf-8")
    ).decode("ascii").rstrip("=")
    service_jwt = f"eyJhbGciOiJub25lIn0.{payload}.sig"
    with pytest.raises(AuthConfigError):
        validate_public_key(service_jwt)

    with pytest.raises(AuthConfigError):
        SupabaseAuthClient("http://example.supabase.co", PUBLIC_KEY)


def test_keyring_store_roundtrip_and_fail_closed() -> None:
    class WorkingKeyring:
        def __init__(self) -> None:
            self.data: dict[tuple[str, str], str] = {}

        def set_password(self, service: str, username: str, token: str) -> None:
            self.data[(service, username)] = token

        def get_password(self, service: str, username: str) -> str | None:
            return self.data.get((service, username))

        def delete_password(self, service: str, username: str) -> None:
            if (service, username) not in self.data:
                class PasswordDeleteError(Exception):
                    pass

                raise PasswordDeleteError()
            del self.data[(service, username)]

    working_backend = WorkingKeyring()
    working_module = type(
        "WorkingModule",
        (),
        {
            "get_keyring": staticmethod(lambda: working_backend),
        },
    )()
    service_name = keyring_service_name("https://Example.Supabase.co/")
    assert "example.supabase.co" in service_name
    store = KeyringStore(service_name, keyring_module=working_module)
    store.check_available()
    assert store.get_refresh_token("user-1") is None
    store.set_refresh_token("user-1", "refresh-first")
    assert store.get_refresh_token("user-1") == "refresh-first"
    store.set_refresh_token("user-1", "refresh-second")
    assert store.get_refresh_token("user-1") == "refresh-second"
    store.delete_refresh_token("user-1")
    store.delete_refresh_token("user-1")
    assert store.get_refresh_token("user-1") is None

    # keyring's fail/null backends are rejected before any operation.
    fail_backend = type(
        "Keyring", (), {"__module__": "keyring.backends.fail"}
    )()
    fail_module = type(
        "FailModule",
        (),
        {"get_keyring": staticmethod(lambda: fail_backend)},
    )()
    fail_store = KeyringStore("service", keyring_module=fail_module)
    with pytest.raises(CredentialStorageError) as probe_exc:
        fail_store.check_available()
    assert "No tokens were saved" in str(probe_exc.value)
    with pytest.raises(CredentialStorageError):
        fail_store.set_refresh_token("user-1", "refresh-secret-value")

    class RaisingKeyring:
        def set_password(self, service: str, username: str, token: str) -> None:
            raise RuntimeError(f"failed saving {token}")

        def get_password(self, service: str, username: str) -> str | None:
            raise RuntimeError("vault locked")

        def delete_password(self, service: str, username: str) -> None:
            raise RuntimeError("vault locked")

    raising_module = type(
        "RaisingModule",
        (),
        {"get_keyring": staticmethod(lambda: RaisingKeyring())},
    )()
    raising_store = KeyringStore("service", keyring_module=raising_module)
    with pytest.raises(CredentialStorageError) as set_exc:
        raising_store.set_refresh_token("user-1", "refresh-do-not-leak")
    assert "refresh-do-not-leak" not in str(set_exc.value)
    with pytest.raises(CredentialStorageError) as get_exc:
        raising_store.get_refresh_token("user-1")
    assert "refresh-do-not-leak" not in str(get_exc.value)


def test_public_env_loader_ignores_operator_secrets(tmp_path: Path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                f"SUPABASE_URL={BASE_URL}",
                f"SUPABASE_ANON_KEY={PUBLIC_KEY}",
                "SUPABASE_ACCESS_TOKEN=operator-access-secret",
                "SUPABASE_SERVICE_ROLE_KEY=operator-service-secret",
                "SUPABASE_DB_PASSWORD=operator-db-secret",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    store = FakeCredentialStore()
    pack = tmp_path / "content"
    pack.mkdir()
    app = create_app(
        {
            "DATABASE": str(tmp_path / "env.sqlite3"),
            "CONTENT_DIR": str(pack),
            "ENV_FILE": str(env_file),
            "CREDENTIAL_STORE": store,
            "SYNC_BACKGROUND": False,
        }
    )
    service = app.extensions["academy_account"]
    assert service._client is not None
    assert service._client.base_url == BASE_URL
    config_dump = repr(app.config)
    for secret in (
        "operator-access-secret",
        "operator-service-secret",
        "operator-db-secret",
    ):
        assert secret not in config_dump
        assert secret not in repr(service._client)
    session = app.test_client().get("/api/account/session").get_json()
    assert session["configured"] is True
    assert session["signed_in"] is False
    assert session["error"] is None
    assert session["csrf_token"]

    secret_env = tmp_path / "secret.env"
    secret_env.write_text(
        f"SUPABASE_URL={BASE_URL}\nSUPABASE_ANON_KEY=sb_secret_should_be_rejected\n",
        encoding="utf-8",
    )
    bad_app = create_app(
        {
            "DATABASE": str(tmp_path / "bad-env.sqlite3"),
            "CONTENT_DIR": str(pack),
            "ENV_FILE": str(secret_env),
            "CREDENTIAL_STORE": FakeCredentialStore(),
            "SYNC_BACKGROUND": False,
        }
    )
    bad_session = bad_app.test_client().get("/api/account/session").get_json()
    assert bad_session["configured"] is False
    assert bad_session["signed_in"] is False
    assert bad_session["error"]["code"] == "auth_not_configured"
    assert "sb_secret_should_be_rejected" not in json.dumps(bad_session)


def test_login_session_cookie_profile_and_token_hygiene(
    content_pack: Path, tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    app, client, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )

    session_response, before = _session(client)
    assert before["configured"] is True
    assert before["signed_in"] is False
    assert before["account"] is None
    assert before["csrf_token"]
    _assert_response_has_no_secrets(session_response, {password})

    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    data = login.get_json()
    assert data["signed_in"] is True
    assert data["configured"] is True
    assert data["storage_ready"] is True
    assert data["sync_available"] is True
    assert data["error"] is None
    assert data["account"] == {
        "user_id": user_id,
        "email": "learner-a@example.test",
        "display_name": "learner-a",
        "timezone": "Asia/Kolkata",
        "daily_goal_minutes": 90,
    }
    assert data["device"]["name"] == "Test Workstation"
    assert data["device"]["is_primary"] is True
    assert data["device"]["id"] == _sync_value(db_path, "device_id")
    uuid.UUID(data["device"]["id"])
    assert data["csrf_token"] != before["csrf_token"]
    assert "access_token" not in data
    assert "refresh_token" not in data
    assert "token" not in data
    assert len(server.devices[user_id]) == 1
    assert server.profiles[user_id]["display_name"] == "learner-a"

    refresh_token = store.tokens[user_id]
    assert refresh_token in server.refresh_tokens
    secrets = _all_secrets(server, password=password)
    _assert_response_has_no_secrets(login, secrets)

    cookie = client.get_cookie("session")
    assert cookie is not None
    set_cookie = login.headers.get("Set-Cookie", "")
    assert "HttpOnly" in set_cookie
    assert "SameSite=Strict" in set_cookie
    assert "access_" not in set_cookie
    assert "refresh_" not in set_cookie
    assert "Test-password" not in set_cookie
    assert cookie.value not in secrets

    # Session metadata and profile updates never expose tokens.
    csrf = data["csrf_token"]
    session_after = client.get("/api/account/session")
    _assert_response_has_no_secrets(session_after, secrets)
    assert session_after.get_json()["signed_in"] is True

    updated = _profile_patch(
        client,
        csrf,
        display_name="Asha Learner",
        timezone="Europe/London",
        daily_goal_minutes=45,
    )
    assert updated.status_code == 200
    updated_data = updated.get_json()
    assert updated_data["account"]["display_name"] == "Asha Learner"
    assert updated_data["account"]["timezone"] == "Europe/London"
    assert updated_data["account"]["daily_goal_minutes"] == 45
    assert updated_data["csrf_token"] == csrf
    _assert_response_has_no_secrets(updated, secrets)
    assert server.profiles[user_id]["display_name"] == "Asha Learner"

    # Invalid cloud timezone maps to a safe validation error and leaves the
    # cached/local profile unchanged.
    invalid_tz = _profile_patch(client, csrf, timezone="Not/AZone")
    assert invalid_tz.status_code == 400
    assert invalid_tz.get_json()["error"]["code"] == "invalid_timezone"
    _assert_response_has_no_secrets(invalid_tz, secrets)
    assert server.profiles[user_id]["timezone"] == "Europe/London"
    assert _session(client)[1]["account"]["timezone"] == "Europe/London"

    # Local database/files/config/browser/logs contain no tokens or password.
    assert _sync_value(db_path, "cloud_user_id") == user_id
    assert _sync_value(db_path, "account_email") == "learner-a@example.test"
    _assert_database_has_no_secrets(db_path, secrets)
    assert not any(secret in repr(app.config) for secret in secrets)
    assert not any(secret in repr(app.extensions) for secret in secrets)
    logged = "\n".join(record.getMessage() for record in caplog.records)
    assert not any(secret in logged for secret in secrets)
    service = app.extensions["academy_account"]
    assert not any(secret in repr(service._live) for secret in secrets)
    assert not hasattr(service, "_refresh_tokens")
    assert all(
        "refresh_token" not in repr(value) or "<redacted>" in repr(value)
        for value in service._live.values()
    )


def test_invalid_credentials_and_offline_login_are_safe(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    _app, client, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )
    secrets = {password}

    invalid = _login(client, "learner-a@example.test", "wrong-password")
    assert invalid.status_code == 401
    error = invalid.get_json()["error"]
    assert error["code"] == "invalid_credentials"
    assert error["message"] == "Email or password is incorrect."
    assert "wrong-password" not in invalid.get_data(as_text=True)
    assert store.tokens == {}
    assert _sync_value(db_path, "cloud_user_id") is None
    assert _session(client)[1]["signed_in"] is False

    # Health remains public. Curriculum reads and writes require a session.
    assert client.get("/api/health").get_json() == {"status": "ok"}
    assert client.get("/api/programme").status_code == 401
    saved = client.put(
        "/api/settings/start-date", json={"start_date": "2026-12-25"}
    )
    assert saved.status_code == 401
    assert saved.get_json()["error"]["code"] == "sign_in_required"

    server.fail_network = True
    offline = _login(client, "learner-a@example.test", password)
    assert offline.status_code == 503
    error = offline.get_json()["error"]
    assert error["code"] == "auth_network_error"
    assert "Local learning" in error["message"] or "local learning" in error["message"]
    assert store.tokens == {}
    assert _sync_value(db_path, "cloud_user_id") is None
    _assert_response_has_no_secrets(offline, secrets)
    assert client.get("/api/health").status_code == 200
    assert client.put(
        "/api/settings/start-date", json={"start_date": "2026-12-26"}
    ).status_code == 401

    server.fail_network = False
    recovered = _login(client, "learner-a@example.test", password)
    assert recovered.status_code == 200
    assert recovered.get_json()["account"]["user_id"] == user_id
    _assert_database_has_no_secrets(db_path, _all_secrets(server, password=password))


def test_csrf_protects_account_mutations_and_signed_out_writes_are_denied(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    server.add_user("learner-a@example.test", password)
    _app, client, _db = _make_app(
        content_pack, tmp_path, server=server, store=FakeCredentialStore()
    )

    # Reject signed-out curriculum mutations before processing their payload.
    assert client.put(
        "/api/settings/start-date", json={"start_date": "2026-12-25"}
    ).status_code == 401

    before = _session(client)[1]
    no_header = client.post(
        "/api/account/login",
        json={"email": "learner-a@example.test", "password": password},
    )
    assert no_header.status_code == 403
    assert no_header.get_json()["error"]["code"] == "csrf_failed"
    assert not any(r["path"] == "/auth/v1/token" for r in server.requests)

    wrong_header = client.post(
        "/api/account/login",
        json={"email": "learner-a@example.test", "password": password},
        headers={"X-CSRF-Token": "not-the-token"},
    )
    assert wrong_header.status_code == 403
    assert wrong_header.get_json()["error"]["code"] == "csrf_failed"
    assert not any(r["path"] == "/auth/v1/token" for r in server.requests)

    login = client.post(
        "/api/account/login",
        json={"email": "learner-a@example.test", "password": password},
        headers={"X-CSRF-Token": before["csrf_token"]},
    )
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    assert csrf != before["csrf_token"]

    # Login rotated the session token, so the original token is rejected.
    stale = _profile_patch(client, before["csrf_token"], display_name="Stale")
    assert stale.status_code == 403
    assert stale.get_json()["error"]["code"] == "csrf_failed"
    assert not any(r["method"] == "PATCH" for r in server.requests)

    missing = client.patch(
        "/api/account/profile", json={"display_name": "No header"}
    )
    assert missing.status_code == 403
    assert missing.get_json()["error"]["code"] == "csrf_failed"

    saved = _profile_patch(client, csrf, display_name="Valid Name")
    assert saved.status_code == 200
    assert saved.get_json()["csrf_token"] == csrf
    assert server.profile_patch_count == 1

    logout_missing = client.post("/api/account/logout")
    assert logout_missing.status_code == 403
    assert _session(client)[1]["signed_in"] is True

    logout = client.post(
        "/api/account/logout", headers={"X-CSRF-Token": csrf}
    )
    assert logout.status_code == 200
    assert logout.get_json()["signed_in"] is False
    assert logout.get_json()["csrf_token"] != csrf


def test_switch_accounts_on_one_device_preserves_queue_and_cloud_settings(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password_a = "Test-password-A-123!"
    password_b = "Test-password-B-456!"
    user_a = server.add_user("learner-a@example.test", password_a)
    user_b = server.add_user("learner-b@example.test", password_b)
    store = FakeCredentialStore()
    _app, client, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )

    login_a = _login(client, "learner-a@example.test", password_a)
    assert login_a.status_code == 200
    assert _sync_value(db_path, "cloud_user_id") == user_a
    pid = "11111111-1111-4111-8111-111111111111"
    server.assignments[user_a] = {pid}
    settings = f"/api/programmes/{pid}/settings/start-date"
    assert client.put(settings, json={"start_date": "2026-12-25"}).status_code == 200
    csrf = login_a.get_json()["csrf_token"]
    logout = client.post(
        "/api/account/logout", headers={"X-CSRF-Token": csrf}
    )
    assert logout.status_code == 200
    assert store.tokens == {}
    assert _sync_value(db_path, "cloud_user_id") == user_a

    login_b = _login(client, "learner-b@example.test", password_b)
    assert login_b.status_code == 200
    assert login_b.get_json()["device"]["id"] != login_a.get_json()["device"]["id"]
    assert _sync_value(db_path, "cloud_user_id") == user_a
    assert _session(client)[1]["account"]["user_id"] == user_b
    server.assignments[user_b] = {pid}
    assert client.put(settings, json={"start_date": "2026-12-26"}).status_code == 200
    assert server.start_dates[user_a, pid] == "2026-12-25"
    assert server.start_dates[user_b, pid] == "2026-12-26"
    _app.extensions["academy_account"]._live.clear()
    assert _session(client)[1]["account"]["email"] == "learner-b@example.test"
    assert client.post("/api/account/logout", headers={
        "X-CSRF-Token": login_b.get_json()["csrf_token"]
    }).status_code == 200
    again = _login(client, "learner-a@example.test", password_a)
    assert again.get_json()["device"]["id"] == login_a.get_json()["device"]["id"]


def test_restart_rehydrates_session_from_keyring_and_refreshes(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    _app1, client1, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )
    login = _login(client1, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    updated = _profile_patch(client1, csrf, display_name="Restart Learner")
    assert updated.status_code == 200
    device_id = updated.get_json()["device"]["id"]
    cookie = client1.get_cookie("session")
    assert cookie is not None
    old_refresh = store.tokens[user_id]
    token_requests_before = sum(
        1 for r in server.requests if r["path"] == "/auth/v1/token"
    )

    # New Flask app/process, same local database, session key and credential
    # vault. The browser cookie and vault token rehydrate the session.
    app2, client2, _db = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        db_path=db_path,
    )
    _set_session_cookie(client2, cookie.value)
    session_response = client2.get("/api/account/session")
    assert session_response.status_code == 200
    data = session_response.get_json()
    assert data["signed_in"] is True
    assert data["account"]["user_id"] == user_id
    assert data["account"]["display_name"] == "Restart Learner"
    assert data["device"]["id"] == device_id
    assert data["device"]["is_primary"] is True
    assert data["error"] is None
    assert store.tokens[user_id] != old_refresh
    assert old_refresh not in server.refresh_tokens
    assert store.tokens[user_id] in server.refresh_tokens
    token_requests_after = [
        r for r in server.requests if r["path"] == "/auth/v1/token"
    ]
    assert len(token_requests_after) == token_requests_before + 1
    assert token_requests_after[-1]["query"]["grant_type"] == "refresh_token"
    assert not any(
        r["path"] == "/auth/v1/token"
        and r["query"].get("grant_type") == "password"
        for r in token_requests_after[token_requests_before:]
    )
    secrets = _all_secrets(server, password=password)
    _assert_response_has_no_secrets(session_response, secrets)
    _assert_database_has_no_secrets(db_path, secrets)
    # Second app can immediately perform an authenticated update with the
    # refreshed in-memory access token.
    patched = _profile_patch(
        client2, data["csrf_token"], display_name="After Restart"
    )
    assert patched.status_code == 200
    assert patched.get_json()["account"]["display_name"] == "After Restart"
    assert app2.extensions["academy_account"]._live[user_id].access_token


def test_proactive_refresh_rotates_refresh_token_before_profile_use(
    content_pack: Path, tmp_path: Path
) -> None:
    clock = FakeClock()
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    _app, client, db_path = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        clock=clock,
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    old_refresh = store.tokens[user_id]
    old_access = next(iter(server.access_tokens))
    clock.advance(3601)

    updated = _profile_patch(client, csrf, display_name="Refreshed Learner")
    assert updated.status_code == 200
    assert server.refresh_calls == 1
    new_refresh = store.tokens[user_id]
    assert new_refresh != old_refresh
    assert old_refresh not in server.refresh_tokens
    assert new_refresh in server.refresh_tokens
    headers = server.profile_patch_auth_headers()
    assert len(headers) == 1
    used_access = headers[-1].removeprefix("Bearer ")
    assert used_access != old_access
    assert used_access in server.access_tokens
    secrets = _all_secrets(server, password=password)
    _assert_response_has_no_secrets(updated, secrets)
    _assert_database_has_no_secrets(db_path, secrets)


def test_refresh_token_store_failure_blocks_new_access_token(
    content_pack: Path, tmp_path: Path
) -> None:
    clock = FakeClock()
    server = FakeSupabase()
    password = "Test-password-A-123!"
    server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    _app, client, _db_path = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        clock=clock,
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    clock.advance(3601)
    store.fail_set = True
    patches_before = server.profile_patch_count

    failed = _profile_patch(client, csrf, display_name="Must Not Apply")
    assert failed.status_code == 503
    assert failed.get_json()["error"]["code"] == "credential_storage_unavailable"
    assert server.profile_patch_count == patches_before
    _assert_response_has_no_secrets(failed, {password})
    # Local API and signed-out UI remain usable.
    assert client.get("/api/health").status_code == 200
    assert _session(client)[1]["signed_in"] is False


def test_401_triggers_one_refresh_and_retry(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    _app, client, _db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    old_refresh = store.tokens[user_id]
    old_access = next(iter(server.access_tokens))
    server.force_one_profile_401 = 1

    updated = _profile_patch(client, csrf, display_name="Retried Learner")
    assert updated.status_code == 200
    assert updated.get_json()["account"]["display_name"] == "Retried Learner"
    assert server.refresh_calls == 1
    assert store.tokens[user_id] != old_refresh
    auths = server.profile_patch_auth_headers()
    assert len(auths) == 2
    assert auths[0] == f"Bearer {old_access}"
    assert auths[1] != auths[0]
    assert auths[1].removeprefix("Bearer ") in server.access_tokens
    _assert_response_has_no_secrets(
        updated, _all_secrets(server, password=password)
    )


def test_repeated_401_stops_after_one_retry(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    server.add_user("learner-a@example.test", password)
    _app, client, _db_path = _make_app(
        content_pack, tmp_path, server=server, store=FakeCredentialStore()
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    server.always_401_profile = True

    failed = _profile_patch(client, csrf, display_name="Never Saved")
    assert failed.status_code == 401
    assert failed.get_json()["error"]["code"] == "sign_in_required"
    assert server.refresh_calls == 1
    assert len(server.profile_patch_auth_headers()) == 2
    assert client.get("/api/programme").status_code == 401


def test_refresh_invalid_grant_clears_session_and_blocks_curriculum(
    content_pack: Path, tmp_path: Path
) -> None:
    clock = FakeClock()
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    _app, client, db_path = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        clock=clock,
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    clock.advance(3601)
    server.force_refresh_invalid = True

    failed = _profile_patch(client, csrf, display_name="Expired")
    assert failed.status_code == 401
    error = failed.get_json()["error"]
    assert error["code"] == "sign_in_required"
    assert user_id not in store.tokens
    assert _sync_value(db_path, "cloud_user_id") == user_id
    assert _session(client)[1]["signed_in"] is False
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/programme").status_code == 401
    assert client.put(
        "/api/settings/start-date", json={"start_date": "2026-12-25"}
    ).status_code == 401
    _assert_response_has_no_secrets(failed, _all_secrets(server, password=password))


def test_refresh_network_failure_keeps_token_and_recovers(
    content_pack: Path, tmp_path: Path
) -> None:
    clock = FakeClock()
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    _app, client, db_path = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        clock=clock,
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    stored_refresh = store.tokens[user_id]
    clock.advance(3601)

    server.fail_network = True
    failed = _profile_patch(client, csrf, display_name="Offline Change")
    assert failed.status_code == 503
    assert failed.get_json()["error"]["code"] == "auth_network_error"
    assert store.tokens[user_id] == stored_refresh
    assert store.get_refresh_token(user_id) == stored_refresh
    assert _session(client)[1]["signed_in"] is True
    assert client.get("/api/programmes").status_code == 503
    assert client.put(
        "/api/programmes/11111111-1111-4111-8111-111111111111/settings/start-date",
        json={"start_date": "2026-12-25"},
    ).status_code == 503
    assert server.start_dates == {}

    server.fail_network = False
    recovered = _profile_patch(client, csrf, display_name="Back Online")
    assert recovered.status_code == 200
    assert recovered.get_json()["account"]["display_name"] == "Back Online"
    assert store.tokens[user_id] != stored_refresh
    assert server.refresh_calls == 1
    _assert_response_has_no_secrets(
        failed, _all_secrets(server, password=password)
    )
    _assert_database_has_no_secrets(db_path, _all_secrets(server, password=password))


def test_offline_restart_uses_cached_profile_and_recovers(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    _app1, client1, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )
    login = _login(client1, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    updated = _profile_patch(
        client1,
        csrf,
        display_name="Cached Learner",
        timezone="America/New_York",
        daily_goal_minutes=120,
    )
    assert updated.status_code == 200
    device_id = updated.get_json()["device"]["id"]
    cookie = client1.get_cookie("session")
    assert cookie is not None
    stored_refresh = store.tokens[user_id]

    _app2, client2, _db = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        db_path=db_path,
    )
    _set_session_cookie(client2, cookie.value)
    server.fail_network = True
    offline_session = client2.get("/api/account/session")
    assert offline_session.status_code == 200
    data = offline_session.get_json()
    assert data["signed_in"] is True
    assert data["sync_available"] is False
    assert data["error"]["code"] == "auth_network_error"
    assert data["account"]["display_name"] == "Cached Learner"
    assert data["account"]["timezone"] == "America/New_York"
    assert data["account"]["daily_goal_minutes"] == 120
    assert data["device"]["id"] == device_id
    assert data["device"]["is_primary"] is True
    assert store.tokens[user_id] == stored_refresh
    _assert_response_has_no_secrets(
        offline_session, _all_secrets(server, password=password)
    )
    assert client2.get("/api/health").status_code == 200
    assert client2.get("/api/programmes").status_code == 503
    assert client2.get("/api/programmes/11111111-1111-4111-8111-111111111111/settings/start-date").status_code == 503

    server.fail_network = False
    rebased = _profile_patch(
        client2, data["csrf_token"], display_name="Online Again"
    )
    assert rebased.status_code == 200
    assert rebased.get_json()["account"]["display_name"] == "Online Again"
    assert store.tokens[user_id] != stored_refresh
    _assert_database_has_no_secrets(db_path, _all_secrets(server, password=password))


def test_credential_store_failure_fails_closed_and_has_no_plaintext_fallback(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    app, client, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )
    store.fail_probe = True

    probe_session = _session(client)[1]
    assert probe_session["signed_in"] is False
    assert probe_session["storage_ready"] is False
    assert probe_session["error"]["code"] == "credential_storage_unavailable"
    assert not any(r["path"] == "/auth/v1/token" for r in server.requests)

    blocked_login = _login(client, "learner-a@example.test", password)
    assert blocked_login.status_code == 503
    assert blocked_login.get_json()["error"]["code"] == "credential_storage_unavailable"
    assert "No tokens were saved" in blocked_login.get_json()["error"]["message"]
    assert store.tokens == {}
    assert _sync_value(db_path, "cloud_user_id") is None

    # A set failure after password auth also fails closed, signs the remote
    # session out, removes no plaintext fallback, and leaves local API intact.
    store.fail_probe = False
    store.fail_set = True
    failed = _login(client, "learner-a@example.test", password)
    assert failed.status_code == 503
    assert failed.get_json()["error"]["code"] == "credential_storage_unavailable"
    assert store.tokens == {}
    assert _sync_value(db_path, "cloud_user_id") is None
    assert _session(client)[1]["signed_in"] is False
    assert any(r["path"] == "/auth/v1/logout" for r in server.requests)
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/programme").status_code == 401
    secrets = _all_secrets(server, password=password)
    _assert_response_has_no_secrets(failed, secrets)
    _assert_database_has_no_secrets(db_path, secrets)

    # Once storage works, login succeeds and stores only in the vault.
    store.fail_set = False
    ok = _login(client, "learner-a@example.test", password)
    assert ok.status_code == 200
    assert store.tokens[user_id] in server.refresh_tokens
    secrets = _all_secrets(server, password=password)
    _assert_database_has_no_secrets(db_path, secrets)

    # A failing read during restart surfaces an explicit error, clears the
    # browser session and leaves local functionality usable.
    cookie = client.get_cookie("session")
    assert cookie is not None
    store.fail_get = True
    _app2, client2, _db = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        db_path=db_path,
    )
    _set_session_cookie(client2, cookie.value)
    broken = client2.get("/api/account/session")
    assert broken.status_code == 200
    broken_data = broken.get_json()
    assert broken_data["signed_in"] is False
    assert broken_data["error"]["code"] == "credential_storage_unavailable"
    assert broken_data["storage_ready"] is False
    set_cookie = broken.headers.get("Set-Cookie", "")
    assert "HttpOnly" in set_cookie
    assert "SameSite=Strict" in set_cookie
    assert broken_data["csrf_token"]
    assert client2.get("/api/health").status_code == 200
    assert client2.get("/api/programme").status_code == 401
    _assert_response_has_no_secrets(broken, secrets)


def test_keyring_backend_unavailable_disables_login_before_network(
    content_pack: Path, tmp_path: Path
) -> None:
    fail_backend = type(
        "Keyring", (), {"__module__": "keyring.backends.fail"}
    )()
    fail_module = type(
        "FailModule",
        (),
        {"get_keyring": staticmethod(lambda: fail_backend)},
    )()
    store = KeyringStore("GSoC Academy (test)", keyring_module=fail_module)
    server = FakeSupabase()
    server.add_user("learner-a@example.test", "Test-password-A-123!")
    app, client, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )

    session = _session(client)[1]
    assert session["signed_in"] is False
    assert session["storage_ready"] is False
    assert session["error"]["code"] == "credential_storage_unavailable"
    login = _login(client, "learner-a@example.test", "Test-password-A-123!")
    assert login.status_code == 503
    assert login.get_json()["error"]["code"] == "credential_storage_unavailable"
    assert not any(r["path"] == "/auth/v1/token" for r in server.requests)
    assert client.get("/api/programme").status_code == 401
    assert _sync_value(db_path, "cloud_user_id") is None
    _assert_paths_have_no_secrets(
        db_path.parent, {"Test-password-A-123!"}
    )


def test_signed_out_without_config_or_with_bad_config_blocks_curriculum(
    content_pack: Path, tmp_path: Path
) -> None:
    app, client, _db = _make_app(content_pack, tmp_path, server=None)
    session = _session(client)[1]
    assert session["configured"] is False
    assert session["signed_in"] is False
    assert session["storage_ready"] is True
    assert session["error"]["code"] == "auth_not_configured"
    login = _login(client, "learner@example.test", "password")
    assert login.status_code == 503
    assert login.get_json()["error"]["code"] == "auth_not_configured"
    assert client.get("/api/health").status_code == 200
    assert client.get("/api/programme").status_code == 401
    assert client.put(
        "/api/settings/start-date", json={"start_date": "2026-12-25"}
    ).status_code == 401

    http_server = FakeSupabase()
    bad_app, bad_client, _bad_db = _make_app(
        content_pack,
        tmp_path,
        server=http_server,
        db_path=tmp_path / "bad.sqlite3",
        extra={"SUPABASE_URL": "http://insecure.example.test"},
    )
    bad_session = _session(bad_client)[1]
    assert bad_session["configured"] is False
    assert bad_session["error"]["code"] == "auth_not_configured"
    assert bad_client.get("/api/health").status_code == 200
    assert not any(r["path"] == "/auth/v1/token" for r in http_server.requests)


def test_device_registration_is_stable_and_single_primary(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    app, client, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    first_device = login.get_json()["device"]
    assert first_device["is_primary"] is True
    assert list(server.devices[user_id]) == [first_device["id"]]
    register_calls = [
        r for r in server.requests if r["path"] == "/rest/v1/rpc/register_device"
    ]
    assert len(register_calls) == 1
    assert register_calls[0]["body"]["p_device_id"] == first_device["id"]
    assert register_calls[0]["body"]["p_name"] == "Test Workstation"

    csrf = login.get_json()["csrf_token"]
    logout = client.post(
        "/api/account/logout", headers={"X-CSRF-Token": csrf}
    )
    assert logout.status_code == 200
    relogin = _login(client, "learner-a@example.test", password)
    assert relogin.status_code == 200
    assert relogin.get_json()["device"]["id"] == first_device["id"]
    assert relogin.get_json()["device"]["is_primary"] is True
    assert len(server.devices[user_id]) == 1
    assert len(
        [r for r in server.requests if r["path"] == "/rest/v1/rpc/register_device"]
    ) == 2

    # Registering a second device through the real auth client reuses the
    # existing row and never creates a second primary device.
    service = app.extensions["academy_account"]
    token = service._live[user_id].access_token
    auth_client = SupabaseAuthClient(
        BASE_URL, PUBLIC_KEY, transport=httpx.MockTransport(server.handle)
    )
    second_id = str(uuid.uuid4())
    second = auth_client.register_device(
        token,
        device_id=second_id,
        name="Second Device",
        platform="windows",
    )
    assert second["id"] == second_id
    assert second["is_primary"] is False
    assert len(server.devices[user_id]) == 2
    assert sum(
        1 for device in server.devices[user_id].values() if device["is_primary"]
    ) == 1
    updated_second = auth_client.register_device(
        token,
        device_id=second_id,
        name="Renamed Second Device",
        platform="windows",
    )
    assert updated_second["name"] == "Renamed Second Device"
    assert updated_second["is_primary"] is False
    assert len(server.devices[user_id]) == 2
    assert len(
        [r for r in server.requests if r["path"] == "/rest/v1/rpc/register_device"]
    ) == 4
    assert _sync_value(db_path, "device_id") == first_device["id"]


def test_device_rpc_missing_and_validation_errors_are_safe(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    server.missing_device_rpc = True
    store = FakeCredentialStore()
    _app, client, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )
    missing = _login(client, "learner-a@example.test", password)
    assert missing.status_code == 502
    error = missing.get_json()["error"]
    assert error["code"] == "device_registration_unavailable"
    assert "Phase 4" in error["message"]
    assert store.tokens == {}
    assert _sync_value(db_path, "cloud_user_id") is None
    assert _session(client)[1]["signed_in"] is False
    _assert_response_has_no_secrets(
        missing, _all_secrets(server, password=password)
    )

    server.missing_device_rpc = False
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    assert login.get_json()["account"]["user_id"] == user_id
    csrf = login.get_json()["csrf_token"]
    before_requests = len(server.requests)
    invalid_payloads = [
        {},
        {"unknown": "field"},
        {"display_name": ""},
        {"display_name": "x" * 61},
        {"timezone": "../etc/passwd"},
        {"timezone": "UTC/"},
        {"daily_goal_minutes": True},
        {"daily_goal_minutes": 0},
        {"daily_goal_minutes": 1441},
        {"daily_goal_minutes": "90"},
    ]
    for payload in invalid_payloads:
        response = client.patch(
            "/api/account/profile",
            json=payload,
            headers={"X-CSRF-Token": csrf},
        )
        assert response.status_code == 400, payload
        assert response.get_json()["error"]["code"] in {
            "invalid_request",
            "invalid_timezone",
        }
    assert len(server.requests) == before_requests


def test_auth_client_error_mapping_never_includes_tokens_or_passwords() -> None:
    secret_password = "Never-Leak-Password-987"
    access_marker = "access_secret_marker"
    refresh_marker = "refresh_secret_marker"
    client_id = str(uuid.uuid4())
    profile = {
        "user_id": client_id,
        "display_name": "Learner",
        "timezone": "Asia/Kolkata",
        "daily_goal_minutes": 90,
    }

    def transport(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if path == "/auth/v1/token":
            body = json.loads(request.content)
            if request.url.params.get("grant_type") == "refresh_token":
                return httpx.Response(
                    400, json={"code": "invalid_grant", "message": "revoked"}
                )
            if body.get("email") == "rate@example.test":
                return httpx.Response(429, json={"message": "slow down"})
            if body.get("email") == "upstream@example.test":
                return httpx.Response(503, json={"message": "down"})
            if body.get("email") == "protocol@example.test":
                return httpx.Response(200, json={"unexpected": True})
            if body.get("email") == "network@example.test":
                raise httpx.ConnectError("offline", request=request)
            return httpx.Response(
                200,
                json={
                    "access_token": access_marker,
                    "refresh_token": refresh_marker,
                    "expires_in": 3600,
                    "user": {"id": client_id, "email": "a@example.test"},
                },
            )
        if path == "/rest/v1/profiles":
            if request.method == "GET":
                return httpx.Response(200, json=[profile])
            if request.method == "PATCH":
                return httpx.Response(403, json={"message": "denied"})
        if path == "/rest/v1/rpc/register_device":
            return httpx.Response(
                400,
                json={
                    "code": "22023",
                    "message": f"invalid_device_name {secret_password}",
                },
            )
        return httpx.Response(404)

    client = SupabaseAuthClient(
        BASE_URL,
        PUBLIC_KEY,
        transport=httpx.MockTransport(transport),
    )
    with pytest.raises(AuthRateLimited):
        client.sign_in_with_password("rate@example.test", secret_password)
    with pytest.raises(AuthUpstreamError):
        client.sign_in_with_password("upstream@example.test", secret_password)
    with pytest.raises(AuthProtocolError):
        client.sign_in_with_password("protocol@example.test", secret_password)
    with pytest.raises(AuthNetworkError):
        client.sign_in_with_password("network@example.test", secret_password)
    with pytest.raises(AuthInvalidCredentials):
        client.sign_in_with_password("", secret_password)

    tokens = client.sign_in_with_password("a@example.test", secret_password)
    assert tokens.access_token == access_marker
    assert tokens.refresh_token == refresh_marker
    assert access_marker not in repr(tokens)
    assert refresh_marker not in repr(tokens)
    assert "supabase.co" in repr(client)
    assert PUBLIC_KEY not in repr(client)

    with pytest.raises(AuthInvalidGrant):
        client.refresh(refresh_marker)

    with pytest.raises(AuthForbidden) as forbidden_exc:
        client.update_profile(access_marker, client_id, {"display_name": "X"})
    assert access_marker not in str(forbidden_exc.value)
    assert refresh_marker not in str(forbidden_exc.value)

    with pytest.raises(AuthApiError) as device_exc:
        client.register_device(
            access_marker,
            device_id=str(uuid.uuid4()),
            name="",
            platform="windows",
        )
    assert "Never-Leak-Password" not in str(device_exc.value)
    assert secret_password not in str(device_exc.value)
    assert access_marker not in str(device_exc.value)


def test_single_flight_refresh_under_concurrent_requests(
    content_pack: Path, tmp_path: Path
) -> None:
    clock = FakeClock()
    server = FakeSupabase()
    server.refresh_delay = 0.15
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    app, client, db_path = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        clock=clock,
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    csrf = login.get_json()["csrf_token"]
    cookie = client.get_cookie("session")
    assert cookie is not None
    old_refresh = store.tokens[user_id]
    clock.advance(3601)

    def perform(name: str, goal: int) -> int:
        thread_client = app.test_client()
        _set_session_cookie(thread_client, cookie.value)
        response = _profile_patch(
            thread_client,
            csrf,
            display_name=name,
            daily_goal_minutes=goal,
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(perform, "Concurrent One", 30),
            pool.submit(perform, "Concurrent Two", 60),
        ]
        statuses = [future.result(timeout=10) for future in futures]

    assert statuses == [200, 200]
    assert server.refresh_calls == 1
    assert store.tokens[user_id] != old_refresh
    assert store.tokens[user_id] in server.refresh_tokens
    auths = server.profile_patch_auth_headers()
    assert len(auths) == 2
    assert auths[0] == auths[1]
    assert auths[0] is not None
    assert auths[0].removeprefix("Bearer ") in server.access_tokens
    assert server.profiles[user_id]["display_name"] in {
        "Concurrent One",
        "Concurrent Two",
    }
    _assert_database_has_no_secrets(
        db_path, _all_secrets(server, password=password)
    )


def test_concurrent_recovery_from_offline_state_refreshes_once(
    content_pack: Path, tmp_path: Path
) -> None:
    server = FakeSupabase()
    server.refresh_delay = 0.15
    password = "Test-password-A-123!"
    user_id = server.add_user("learner-a@example.test", password)
    store = FakeCredentialStore()
    app, client, db_path = _make_app(
        content_pack, tmp_path, server=server, store=store
    )
    login = _login(client, "learner-a@example.test", password)
    assert login.status_code == 200
    updated = _profile_patch(
        client,
        login.get_json()["csrf_token"],
        display_name="Offline Cached",
        timezone="Asia/Kolkata",
        daily_goal_minutes=45,
    )
    assert updated.status_code == 200
    cookie = client.get_cookie("session")
    assert cookie is not None
    old_refresh = store.tokens[user_id]

    # Restart while offline so the browser session has only cached metadata
    # and no live access token.
    app2, client2, _db = _make_app(
        content_pack,
        tmp_path,
        server=server,
        store=store,
        db_path=db_path,
    )
    _set_session_cookie(client2, cookie.value)
    server.fail_network = True
    offline = client2.get("/api/account/session")
    assert offline.status_code == 200
    offline_data = offline.get_json()
    assert offline_data["signed_in"] is True
    assert offline_data["sync_available"] is False
    assert offline_data["error"]["code"] == "auth_network_error"
    csrf = offline_data["csrf_token"]
    service = app2.extensions["academy_account"]
    with service._lock:
        assert service._live[user_id].access_token is None
    assert server.refresh_calls == 0

    server.fail_network = False

    def perform(name: str, goal: int) -> int:
        thread_client = app2.test_client()
        _set_session_cookie(thread_client, cookie.value)
        response = _profile_patch(
            thread_client,
            csrf,
            display_name=name,
            daily_goal_minutes=goal,
        )
        return response.status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(perform, "Recovered One", 30),
            pool.submit(perform, "Recovered Two", 60),
        ]
        statuses = [future.result(timeout=10) for future in futures]

    assert statuses == [200, 200]
    assert server.refresh_calls == 1
    assert store.tokens[user_id] != old_refresh
    assert store.tokens[user_id] in server.refresh_tokens
    _assert_database_has_no_secrets(
        db_path, _all_secrets(server, password=password)
    )
