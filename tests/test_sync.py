"""Phase 5 outbound asynchronous sync tests.

All cloud traffic uses an in-memory ``httpx.MockTransport`` fake Supabase
Auth/PostgREST service and all credential storage uses an in-memory fake
keyring. No test touches the network, Windows Credential Manager or real data.
"""

from __future__ import annotations

import json
import re
import sqlite3
import threading
import time
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

import httpx
import pytest

from academy import create_app
from academy import outbox, sync as sync_package
from academy.db import connect
from support import install_quiz_activity, sample_quiz, write_json

BASE_URL = "https://academy-test.supabase.co"
PUBLIC_KEY = "sb_publishable_test_key"
UUID7_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
ALLOWED_EVENT_KEYS = {
    "id",
    "programme_id",
    "event_type",
    "activity_ref",
    "activity_type",
    "revision",
    "estimated_minutes",
    "occurred_at",
    "summary",
    "attempt_ref",
}
CORRECT_ANSWERS = {
    "q1": "b",
    "q2": ["a", "c"],
    "q3": True,
    "q4": "git status",
}
SENSITIVE_STRING = "SECRET-EXPLANATION"


class FakeClock:
    def __init__(self, value: float = 1_000_000.0) -> None:
        self.value = value

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class FakeCredentialStore:
    def __init__(self) -> None:
        self.tokens: dict[str, str] = {}
        self.set_history: list[tuple[str, str]] = []
        self.delete_history: list[str] = []

    def check_available(self) -> None:
        return None

    def set_refresh_token(self, user_id: str, token: str) -> None:
        self.tokens[user_id] = token
        self.set_history.append((user_id, token))

    def get_refresh_token(self, user_id: str) -> str | None:
        return self.tokens.get(user_id)

    def delete_refresh_token(self, user_id: str) -> None:
        self.tokens.pop(user_id, None)
        self.delete_history.append(user_id)


class FakeCloud:
    """Stateful fake Supabase Auth/PostgREST service for Phase 5 tests."""

    def __init__(self, *, expires_in: int = 3600) -> None:
        self.expires_in = expires_in
        self.lock = threading.RLock()
        self.users: dict[str, dict[str, str]] = {}
        self.profiles: dict[str, dict[str, Any]] = {}
        self.devices: dict[str, dict[str, dict[str, Any]]] = {}
        self.access_tokens: dict[str, str] = {}
        self.refresh_tokens: dict[str, str] = {}
        self.issued_access_tokens: set[str] = set()
        self.issued_refresh_tokens: set[str] = set()
        self.programmes: dict[str, dict[str, Any]] = {}
        self.assignments: set[tuple[str, str]] = set()
        self.connections: dict[str, dict[str, Any]] = {}
        self.visibility: dict[tuple[str, str], bool] = {}
        self.visibility_calls: list[dict[str, Any]] = []
        self.events: dict[str, dict[str, Any]] = {}
        self.requests: list[dict[str, Any]] = []
        self.ingest_calls: list[list[dict[str, Any]]] = []
        self.refresh_calls = 0
        self.fail_network = False
        self.fail_ingest_status: tuple[int, dict[str, str]] | None = None
        self.fail_visibility_status: tuple[int, dict[str, Any]] | None = None
        self.reject_http_400_ids: set[str] = set()
        self.status_overrides: dict[str, str] = {}
        self.timeout_after_accept_calls = 0
        self.always_401_ingest = False
        self.force_refresh_invalid = False
        self.ingest_gate: tuple[threading.Event, threading.Event] | None = None

    # ---------------------------------------------------------------- fixtures
    def add_user(self, email: str, password: str) -> str:
        user_id = str(uuid.uuid4())
        self.users[email] = {"id": user_id, "email": email, "password": password}
        return user_id

    def user_id(self, email: str) -> str:
        return self.users[email]["id"]

    def add_connection(
        self,
        user_a: str,
        user_b: str,
        *,
        consented_a: bool = True,
        consented_b: bool = True,
        revoked: bool = False,
    ) -> str:
        connection_id = str(uuid.uuid4())
        self.connections[connection_id] = {
            "id": connection_id,
            "user_a": user_a,
            "user_b": user_b,
            "requested_by": user_a,
            "user_a_consented_at": "2026-12-25T00:00:00Z" if consented_a else None,
            "user_b_consented_at": "2026-12-25T00:00:00Z" if consented_b else None,
            "created_at": "2026-12-25T00:00:00Z",
            "revoked_at": "2026-12-25T01:00:00Z" if revoked else None,
        }
        return connection_id

    def revoke_connection(self, connection_id: str) -> None:
        row = self.connections[connection_id]
        row["revoked_at"] = "2026-12-25T02:00:00Z"
        row["revoked_by"] = row["user_a"]

    def invalidate_access_tokens(self) -> None:
        with self.lock:
            self.access_tokens.clear()

    def event_ids(self) -> list[str]:
        with self.lock:
            return list(self.events)

    def ingest_requests(self) -> list[dict[str, Any]]:
        with self.lock:
            return [
                request
                for request in self.requests
                if request["path"] == "/rest/v1/rpc/ingest_activity_events"
            ]

    # ------------------------------------------------------------------- auth
    @staticmethod
    def _json(status: int, payload: Any, headers: dict[str, str] | None = None):
        return httpx.Response(status, json=payload, headers=headers or {})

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

    def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        query = dict(request.url.params)
        body: dict[str, Any] | None = None
        if request.content:
            try:
                parsed = json.loads(request.content.decode("utf-8"))
                if isinstance(parsed, dict):
                    body = parsed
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
            return self._token(query, body or {})
        if path == "/auth/v1/logout" and request.method == "POST":
            return httpx.Response(204)
        if path.startswith("/rest/v1/"):
            return self._rest(request, path, query, body or {})
        return self._json(404, {"message": "not found"})

    def _token(self, query: dict[str, str], body: dict[str, Any]) -> httpx.Response:
        grant = query.get("grant_type")
        with self.lock:
            if grant == "password":
                email = body.get("email")
                password = body.get("password")
                user = self.users.get(str(email))
                if user is None or user["password"] != password:
                    return self._json(
                        400,
                        {"code": "invalid_credentials", "message": "Invalid login"},
                    )
                return self._json(200, self._issue_tokens_locked(str(email)))
            if grant == "refresh_token":
                self.refresh_calls += 1
                token = body.get("refresh_token")
                if self.force_refresh_invalid or token not in self.refresh_tokens:
                    self.refresh_tokens.pop(token, None)
                    return self._json(
                        400,
                        {"code": "invalid_grant", "message": "Invalid Refresh Token"},
                    )
                email = self.refresh_tokens.pop(token)
                payload = self._issue_tokens_locked(email)
                return self._json(200, payload)
            return self._json(400, {"code": "unsupported_grant_type"})

    # ------------------------------------------------------------------- REST
    def _rest(
        self,
        request: httpx.Request,
        path: str,
        query: dict[str, str],
        body: dict[str, Any],
    ) -> httpx.Response:
        header = request.headers.get("Authorization", "")
        token = header[len("Bearer ") :] if header.startswith("Bearer ") else ""
        with self.lock:
            user_id = self.access_tokens.get(token)
        if user_id is None:
            return self._json(401, {"message": "JWT expired"})

        if path == "/rest/v1/profiles":
            return self._profiles(request.method, user_id, query, body)
        if path == "/rest/v1/rpc/register_device" and request.method == "POST":
            return self._register_device(user_id, body)
        if path == "/rest/v1/learning_connections" and request.method == "GET":
            return self._list_connections(user_id)
        if path == "/rest/v1/learner_curriculum_assignments" and request.method == "GET":
            pid = query["programme_id"].removeprefix("eq.")
            allowed = query["owner_id"] == f"eq.{user_id}" and (user_id, pid) in self.assignments
            return self._json(200, [{"programme_id": pid}] if allowed else [])
        if path == "/rest/v1/programmes":
            return self._programmes(request.method, user_id, query, body)
        if path == "/rest/v1/rpc/set_programme_visibility" and request.method == "POST":
            return self._set_visibility(user_id, body)
        if (
            path == "/rest/v1/rpc/ingest_activity_events"
            and request.method == "POST"
        ):
            return self._ingest(user_id, request, body)
        return self._json(404, {"message": "not found"})

    def _profiles(
        self, method: str, user_id: str, query: dict[str, str], body: dict[str, Any]
    ) -> httpx.Response:
        with self.lock:
            if method == "GET":
                profile = self.profiles.get(user_id)
                return self._json(200, [dict(profile)] if profile else [])
            if method == "POST":
                if user_id in self.profiles:
                    return self._json(409, {"code": "23505", "message": "duplicate"})
                display = str(body.get("display_name", "")).strip()
                if not display:
                    return self._json(
                        400, {"code": "23514", "message": "invalid_display_name"}
                    )
                profile = {
                    "user_id": user_id,
                    "display_name": display,
                    "timezone": body.get("timezone", "Asia/Kolkata"),
                    "daily_goal_minutes": body.get("daily_goal_minutes", 90),
                    "created_at": "2026-12-25T00:00:00Z",
                    "updated_at": "2026-12-25T00:00:00Z",
                }
                self.profiles[user_id] = profile
                return self._json(201, [dict(profile)])
            if method == "PATCH":
                profile = self.profiles.get(user_id)
                if profile is None:
                    return self._json(200, [])
                candidate = dict(profile)
                for field in ("display_name", "timezone", "daily_goal_minutes"):
                    if field in body:
                        candidate[field] = body[field]
                self.profiles[user_id] = candidate
                return self._json(200, [dict(candidate)])
            return self._json(405, {"message": "method not allowed"})

    def _register_device(self, user_id: str, body: dict[str, Any]) -> httpx.Response:
        device_id = str(body.get("p_device_id"))
        try:
            uuid.UUID(device_id)
        except (TypeError, ValueError):
            return self._json(400, {"code": "22023", "message": "invalid_device_id"})
        name = body.get("p_name")
        platform = body.get("p_platform", "windows")
        if not isinstance(name, str) or not 1 <= len(name.strip()) <= 80:
            return self._json(400, {"code": "22023", "message": "invalid_device_name"})
        with self.lock:
            owned = self.devices.setdefault(user_id, {})
            existing = owned.get(device_id)
            if existing is not None:
                record = existing
            else:
                has_primary = any(
                    row["is_primary"] and row.get("revoked_at") is None
                    for row in owned.values()
                )
                record = {
                    "id": device_id,
                    "user_id": user_id,
                    "name": name.strip(),
                    "platform": str(platform),
                    "is_primary": not has_primary,
                    "created_at": "2026-12-25T00:00:00Z",
                    "revoked_at": None,
                }
                owned[device_id] = record
        return self._json(
            200,
            {
                "id": record["id"],
                "name": record["name"],
                "platform": record["platform"],
                "client_version": None,
                "is_primary": record["is_primary"],
                "created_at": record["created_at"],
                "last_seen_at": record["created_at"],
            },
        )

    def _list_connections(self, user_id: str) -> httpx.Response:
        # Deliberately returns every member row (including revoked/incomplete
        # consent) so client-side filtering is exercised rather than trusted.
        with self.lock:
            rows = [
                dict(row)
                for row in self.connections.values()
                if row["user_a"] == user_id or row["user_b"] == user_id
            ]
        return self._json(200, rows)

    def _programmes(
        self, method: str, user_id: str, query: dict[str, str], body: dict[str, Any]
    ) -> httpx.Response:
        with self.lock:
            if method == "GET":
                rows = [
                    dict(row)
                    for row in self.programmes.values()
                    if row["owner_id"] == user_id
                ]
                id_filter = query.get("id")
                if id_filter and id_filter.startswith("eq."):
                    rows = [row for row in rows if row["id"] == id_filter[3:]]
                key_filter = query.get("client_key")
                if key_filter and key_filter.startswith("eq."):
                    rows = [
                        row for row in rows if row["client_key"] == key_filter[3:]
                    ]
                return self._json(200, rows)
            if method == "POST":
                programme_id = str(body.get("id"))
                client_key = body.get("client_key")
                title = body.get("title")
                total_days = body.get("total_days")
                total_activities = body.get("total_activities", 0)
                if (
                    not re.fullmatch(
                        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                        programme_id,
                    )
                    or not isinstance(client_key, str)
                    or not 1 <= len(client_key) <= 120
                    or not isinstance(title, str)
                    or not 1 <= len(title) <= 120
                    or (
                        total_days is not None
                        and (
                            isinstance(total_days, bool)
                            or not isinstance(total_days, int)
                            or total_days <= 0
                        )
                    )
                    or isinstance(total_activities, bool)
                    or not isinstance(total_activities, int)
                    or total_activities < 0
                ):
                    return self._json(
                        400, {"code": "23514", "message": "invalid_programme"}
                    )
                if programme_id in self.programmes or any(
                    row["owner_id"] == user_id and row["client_key"] == client_key
                    for row in self.programmes.values()
                ):
                    return self._json(
                        409,
                        {"code": "23505", "message": "duplicate key value"},
                    )
                row = {
                    "id": programme_id,
                    "owner_id": user_id,
                    "client_key": client_key,
                    "title": title,
                    "total_days": total_days,
                    "total_activities": total_activities,
                }
                self.programmes[programme_id] = row
                return self._json(201, [dict(row)])
            if method == "PATCH":
                id_filter = query.get("id", "")
                owner_filter = query.get("owner_id", "")
                if (
                    not id_filter.startswith("eq.")
                    or owner_filter != f"eq.{user_id}"
                ):
                    return self._json(200, [])
                row = self.programmes.get(id_filter[3:])
                if row is None or row["owner_id"] != user_id:
                    return self._json(200, [])
                for field in ("title", "total_days", "total_activities"):
                    if field in body:
                        row[field] = body[field]
                return self._json(200, [dict(row)])
            return self._json(405, {"message": "method not allowed"})

    def _set_visibility(self, user_id: str, body: dict[str, Any]) -> httpx.Response:
        if self.fail_visibility_status is not None:
            status, payload = self.fail_visibility_status
            return self._json(status, payload)
        programme_id = body.get("p_programme_id")
        connection_id = body.get("p_connection_id")
        shared = body.get("p_shared")
        if not isinstance(shared, bool):
            return self._json(400, {"code": "22023", "message": "invalid_request"})
        with self.lock:
            programme = self.programmes.get(str(programme_id))
            connection = self.connections.get(str(connection_id))
            if programme is None or programme["owner_id"] != user_id:
                return self._json(
                    400, {"code": "P0002", "message": "programme_not_found"}
                )
            if (
                connection is None
                or connection.get("revoked_at") is not None
                or connection.get("user_a_consented_at") is None
                or connection.get("user_b_consented_at") is None
                or user_id not in {connection["user_a"], connection["user_b"]}
            ):
                return self._json(
                    400, {"code": "P0001", "message": "connection_not_active"}
                )
            self.visibility[(str(programme_id), str(connection_id))] = shared
            self.visibility_calls.append(
                {
                    "programme_id": str(programme_id),
                    "connection_id": str(connection_id),
                    "shared": shared,
                }
            )
        return httpx.Response(204)

    def _is_shared_for_user(self, programme_id: str, user_id: str) -> bool:
        for (pid, cid), shared in self.visibility.items():
            if pid != programme_id or not shared:
                continue
            connection = self.connections.get(cid)
            if (
                connection is not None
                and connection.get("revoked_at") is None
                and connection.get("user_a_consented_at") is not None
                and connection.get("user_b_consented_at") is not None
                and user_id in {connection["user_a"], connection["user_b"]}
            ):
                return True
        return False

    def _ingest(
        self,
        user_id: str,
        request: httpx.Request,
        body: dict[str, Any],
    ) -> httpx.Response:
        if self.always_401_ingest:
            return self._json(401, {"message": "JWT expired"})
        if self.fail_ingest_status is not None:
            status, headers = self.fail_ingest_status
            return self._json(status, {"message": "simulated failure"}, headers)
        if self.ingest_gate is not None:
            started, release = self.ingest_gate
            started.set()
            release.wait(timeout=10.0)
        events = body.get("p_events")
        if not isinstance(events, list):
            return self._json(400, {"code": "22023", "message": "events_must_be_array"})
        with self.lock:
            self.ingest_calls.append([dict(event) for event in events])
            if any(
                isinstance(event, dict) and event.get("id") in self.reject_http_400_ids
                for event in events
            ):
                return self._json(
                    400, {"code": "23514", "message": "invalid_request"}
                )
            results: list[dict[str, str]] = []
            for event in events:
                if not isinstance(event, dict):
                    results.append({"id": None, "status": "invalid"})
                    continue
                event_id = event.get("id") if isinstance(event.get("id"), str) else None
                if event_id in self.status_overrides:
                    override_status = self.status_overrides[event_id]
                    results.append({"id": event_id, "status": override_status})
                    if override_status == "accepted":
                        self.events[event_id] = {
                            "user_id": user_id,
                            "payload": dict(event),
                        }
                    continue
                if not self._valid_event_envelope(event):
                    results.append({"id": event_id, "status": "invalid"})
                    continue
                assert event_id is not None
                if event_id in self.events:
                    existing = self.events[event_id]
                    results.append(
                        {
                            "id": event_id,
                            "status": "duplicate"
                            if existing["user_id"] == user_id
                            else "conflict",
                        }
                    )
                    continue
                programme_id = str(event.get("programme_id"))
                programme = self.programmes.get(programme_id)
                if programme is None or programme["owner_id"] != user_id:
                    results.append({"id": event_id, "status": "not_owner"})
                    continue
                if not self._is_shared_for_user(programme_id, user_id):
                    results.append({"id": event_id, "status": "not_shared"})
                    continue
                self.events[event_id] = {
                    "user_id": user_id,
                    "payload": dict(event),
                }
                results.append({"id": event_id, "status": "accepted"})
            if self.timeout_after_accept_calls > 0:
                self.timeout_after_accept_calls -= 1
                raise httpx.ReadTimeout("simulated timeout", request=request)
        return self._json(200, results)

    @staticmethod
    def _valid_event_envelope(event: dict[str, Any]) -> bool:
        keys = set(event)
        if not keys <= ALLOWED_EVENT_KEYS:
            return False
        if not {
            "id",
            "programme_id",
            "event_type",
            "activity_ref",
            "activity_type",
            "revision",
            "estimated_minutes",
            "occurred_at",
            "summary",
        } <= keys:
            return False
        if not isinstance(event["id"], str):
            return False
        try:
            uuid.UUID(event["id"])
            uuid.UUID(str(event["programme_id"]))
        except (ValueError, TypeError):
            return False
        if event["event_type"] not in {
            "activity_completed",
            "activity_undone",
            "quiz_attempt_recorded",
        }:
            return False
        if not isinstance(event["summary"], dict):
            return False
        return True


def _make_sync_app(
    content_pack: Path,
    tmp_path: Path,
    *,
    cloud: FakeCloud | None = None,
    store: FakeCredentialStore | None = None,
    db_path: Path | None = None,
    clock: FakeClock | None = None,
    extra: dict[str, Any] | None = None,
):
    cloud = cloud or FakeCloud()
    store = store if store is not None else FakeCredentialStore()
    clock = clock or FakeClock()
    database = db_path or (tmp_path / "sync.sqlite3")
    config: dict[str, Any] = {
        "DATABASE": str(database),
        "CONTENT_DIR": str(content_pack),
        "TESTING": True,
        "DEVICE_NAME": "Sync Test PC",
        "CREDENTIAL_STORE": store,
        "SUPABASE_URL": BASE_URL,
        "SUPABASE_ANON_KEY": PUBLIC_KEY,
        "AUTH_HTTP_TRANSPORT": httpx.MockTransport(cloud.handle),
        "ACCOUNT_CLOCK": clock,
        "SYNC_ENABLED": True,
        "SYNC_BACKGROUND": False,
        "SYNC_CLOCK": clock,
        "SYNC_JITTER": False,
        "SYNC_BACKOFF_BASE_SECONDS": 5.0,
        "SYNC_BACKOFF_CAP_SECONDS": 3600.0,
        "SYNC_BLOCKED_RETRY_SECONDS": 60.0,
        "SYNC_POLL_SECONDS": 15.0,
    }
    if extra:
        config.update(extra)
    app = create_app(config)
    app.extensions["sync_test_cloud"] = cloud
    return app, app.test_client(), database, cloud, store, clock


def _csrf(client) -> str:
    session = client.get("/api/account/session").get_json()
    assert isinstance(session.get("csrf_token"), str)
    return session["csrf_token"]


def _login(client, email: str, password: str = "secret-pass"):
    response = client.post(
        "/api/account/login",
        json={"email": email, "password": password},
        headers={"X-CSRF-Token": _csrf(client)},
    )
    assert response.status_code == 200, response.get_data(as_text=True)
    # The visibility API now requires an existing assignment and mapping.
    # Provision these in the fake only, independently of sharing preferences.
    user_id = response.get_json()["account"]["user_id"]
    cloud = client.application.extensions["sync_test_cloud"]
    with closing(connect(client.application.config["DATABASE"])) as connection:
        for row in connection.execute("SELECT * FROM programmes").fetchall():
            pid = row["cloud_programme_id"]
            if pid:
                continue
            pid = str(uuid.uuid4())
            cloud.programmes[pid] = {
                "id": pid, "owner_id": user_id, "client_key": row["id"],
                "title": row["title"], "total_days": row["total_days"],
                "total_activities": row["total_activities"],
            }
            cloud.assignments.add((user_id, pid))
            connection.execute("UPDATE programmes SET cloud_programme_id=? WHERE id=?", (pid, row["id"]))
        connection.commit()
    return response.get_json()


def _mapped_id(client, local_id):
    with closing(connect(client.application.config["DATABASE"])) as connection:
        return connection.execute(
            "SELECT cloud_programme_id FROM programmes WHERE id=?", (local_id,)
        ).fetchone()[0]


def _share(client, programme_id: str = "gsoc-academy", shared: bool = True):
    response = client.put(
        f"/api/programmes/{programme_id}/visibility",
        headers={"X-CSRF-Token": _csrf(client)},
        json={"shared": shared},
    )
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.get_json()


def _complete(
    client,
    activity_id: str = "w01-d01.exercise",
    programme_id: str = "gsoc-academy",
):
    response = client.post(
        f"/api/programmes/{_mapped_id(client, programme_id)}/activities/{activity_id}/complete"
    )
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.get_json()


def _events(db_path: Path) -> list[dict[str, Any]]:
    connection = connect(db_path)
    try:
        return [
            dict(row)
            for row in connection.execute(
                "SELECT * FROM outbox_events ORDER BY seq"
            ).fetchall()
        ]
    finally:
        connection.close()


def _set_event_row(db_path: Path, event_id: str, **fields: Any) -> None:
    connection = connect(db_path)
    try:
        assignments = ", ".join(f"{name} = ?" for name in fields)
        connection.execute(
            f"UPDATE outbox_events SET {assignments} WHERE id = ?",
            [*fields.values(), event_id],
        )
        connection.commit()
    finally:
        connection.close()


def _service(app):
    return app.extensions["academy_sync"]


def _write_second_pack(root: Path, *, programme_id: str = "second-programme") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    relative = "days/day-01.md"
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Day 1\n\nIndependent programme content.\n", encoding="utf-8")
    write_json(
        root / "programme.json",
        {
            "id": programme_id,
            "title": "Second programme",
            "description": "Second local programme for sync isolation tests.",
            "format": "academy-programme",
            "total_weeks": 1,
            "total_days": 1,
            "days_per_week": 1,
            "daily_minutes": 30,
            "days": [
                {
                    "day": 1,
                    "title": "Day 1",
                    "goal": "Goal 1",
                    "activities": [
                        {
                            "id": "w01-d01.exercise",
                            "type": "exercise",
                            "title": "Lesson 1",
                            "minutes": 30,
                            "file": relative,
                        }
                    ],
                }
            ],
        },
    )
    return root


def _setup_synced_user(
    make_content_pack,
    tmp_path: Path,
    *,
    connect_partner: bool = True,
    extra: dict[str, Any] | None = None,
):
    pack = make_content_pack(ready_weeks=(1,))
    cloud = FakeCloud()
    user_id = cloud.add_user("learner@example.test", "secret-pass")
    if connect_partner:
        partner_id = cloud.add_user("partner@example.test", "partner-pass")
        connection_id = cloud.add_connection(user_id, partner_id)
    else:
        partner_id = None
        connection_id = None
    app, client, db_path, cloud, store, clock = _make_sync_app(
        pack, tmp_path, cloud=cloud, extra=extra
    )
    login = _login(client, "learner@example.test")
    assert login["account"]["user_id"] == user_id
    return {
        "pack": pack,
        "app": app,
        "client": client,
        "db_path": db_path,
        "cloud": cloud,
        "store": store,
        "clock": clock,
        "user_id": user_id,
        "partner_id": partner_id,
        "connection_id": connection_id,
        "service": _service(app),
    }


# --------------------------------------------------------------------------- tests
def test_offline_then_online_retries_with_backoff_and_clears_status(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    client = setup["client"]
    cloud = setup["cloud"]
    clock = setup["clock"]
    db_path = setup["db_path"]
    service = setup["service"]
    _share(client)
    _complete(client)
    event_id = _events(db_path)[0]["id"]

    cloud.fail_network = True
    first = service.run_once()
    assert first["ran"] is True
    assert first["claimed"] == 1
    assert first["synced"] == 0
    row = _events(db_path)[0]
    assert row["status"] == "pending"
    assert row["attempt_count"] == 1
    assert row["last_error"] == "auth_network_error"
    assert row["next_attempt_at"] is not None
    status = client.get("/api/sync/status").get_json()
    assert status["state"] == "offline"
    assert status["pending"] == 1
    assert status["synced"] == 0
    assert status["last_error"]["code"] == "auth_network_error"
    assert status["last_sync_at"] is None

    # Second failed attempt increases the backoff delay (5s -> 10s).
    cloud.fail_network = False
    cloud.fail_ingest_status = (503, {})
    clock.advance(5.0)
    second = service.run_once()
    assert second["synced"] == 0
    row = _events(db_path)[0]
    assert row["status"] == "pending"
    assert row["attempt_count"] == 2
    assert row["last_error"] == "auth_service_unavailable"
    clock.advance(9.0)
    assert service.run_once()["claimed"] == 0
    clock.advance(2.0)

    cloud.fail_ingest_status = None
    third = service.run_once()
    assert third["claimed"] == 1
    assert third["synced"] == 1
    row = _events(db_path)[0]
    assert row["status"] == "synced"
    assert row["attempt_count"] == 3
    assert row["last_error"] is None
    assert row["acked_at"] is not None
    assert row["id"] == event_id
    assert cloud.event_ids() == [event_id]
    status = client.get("/api/sync/status").get_json()
    assert status["state"] == "idle"
    assert status["pending"] == 0
    assert status["synced"] == 1
    assert status["last_error"] is None
    assert status["last_sync_at"] is not None


def test_retry_after_header_is_honoured_for_429_and_5xx(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    client = setup["client"]
    cloud = setup["cloud"]
    clock = setup["clock"]
    db_path = setup["db_path"]
    service = setup["service"]
    _share(client)
    _complete(client, "w01-d01.exercise")

    cloud.fail_ingest_status = (429, {"Retry-After": "120"})
    result = service.run_once()
    assert result["synced"] == 0
    row = _events(db_path)[0]
    assert row["status"] == "pending"
    assert row["last_error"] == "auth_rate_limited"
    assert row["attempt_count"] == 1
    clock.advance(100.0)
    assert service.run_once()["claimed"] == 0
    clock.advance(25.0)
    cloud.fail_ingest_status = None
    assert service.run_once()["synced"] == 1
    assert _events(db_path)[0]["status"] == "synced"

    _complete(client, "w01-d02.exercise")
    cloud.fail_ingest_status = (503, {"Retry-After": "30"})
    result = service.run_once()
    assert result["synced"] == 0
    pending = [row for row in _events(db_path) if row["status"] == "pending"]
    assert len(pending) == 1
    assert pending[0]["last_error"] == "auth_service_unavailable"
    clock.advance(29.0)
    assert service.run_once()["claimed"] == 0
    clock.advance(2.0)
    cloud.fail_ingest_status = None
    assert service.run_once()["synced"] == 1
    assert all(row["status"] == "synced" for row in _events(db_path))


def test_duplicate_delivery_and_stale_lease_resend_same_event_id(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    client = setup["client"]
    cloud = setup["cloud"]
    clock = setup["clock"]
    db_path = setup["db_path"]
    service = setup["service"]
    _share(client)
    _complete(client)
    event_id = _events(db_path)[0]["id"]

    # Server accepts the event, then the response is lost (simulated timeout).
    cloud.timeout_after_accept_calls = 1
    first = service.run_once()
    assert first["synced"] == 0
    row = _events(db_path)[0]
    assert row["status"] == "pending"
    assert row["last_error"] == "auth_network_error"
    assert cloud.event_ids() == [event_id]

    clock.advance(6.0)
    retry = service.run_once()
    assert retry["synced"] == 1
    assert _events(db_path)[0]["status"] == "synced"
    assert cloud.event_ids() == [event_id]
    ingest_bodies = [request["body"] for request in cloud.ingest_requests()]
    assert len(ingest_bodies) == 2
    sent_ids = [
        body["p_events"][0]["id"] for body in ingest_bodies if body is not None
    ]
    assert sent_ids == [event_id, event_id]

    # Simulate a crashed worker that left a sending lease in the future and
    # never updated local state after the server accepted the event.
    lease_until = "2026-12-25T00:02:00.000000Z"
    _set_event_row(
        db_path,
        event_id,
        status="pending",
        acked_at=None,
        next_attempt_at=lease_until,
        attempt_count=2,
        last_error=None,
    )
    # Current fake clock is well before the constructed lease; use a relative
    # future timestamp derived from the clock instead.
    from academy.sync.worker import _iso_from_ts

    future_lease = _iso_from_ts(clock() + 120.0)
    _set_event_row(db_path, event_id, next_attempt_at=future_lease)
    assert service.run_once()["claimed"] == 0
    assert _events(db_path)[0]["status"] == "pending"
    clock.advance(121.0)
    reclaimed = service.run_once()
    assert reclaimed["claimed"] == 1
    assert reclaimed["synced"] == 1
    assert _events(db_path)[0]["status"] == "synced"
    assert cloud.event_ids() == [event_id]
    latest_body = cloud.ingest_requests()[-1]["body"]
    assert latest_body is not None
    assert latest_body["p_events"][0]["id"] == event_id


def test_expired_access_token_refreshes_once_and_reauth_after_second_401(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    client = setup["client"]
    cloud = setup["cloud"]
    clock = setup["clock"]
    db_path = setup["db_path"]
    service = setup["service"]
    _share(client)
    _complete(client)

    cloud.invalidate_access_tokens()
    result = service.run_once()
    assert result["synced"] == 1
    assert cloud.refresh_calls == 1
    assert _events(db_path)[0]["status"] == "synced"

    # A persistent 401 after one refresh keeps the event pending and stops.
    _complete(client, "w01-d02.exercise")
    cloud.always_401_ingest = True
    result = service.run_once()
    assert result["synced"] == 0
    row = [row for row in _events(db_path) if row["status"] != "synced"][0]
    assert row["status"] == "pending"
    assert row["last_error"] == "sign_in_required"
    assert row["acked_at"] is None
    assert cloud.refresh_calls == 2
    status = client.get("/api/sync/status").get_json()
    assert status["state"] == "auth_required"
    assert status["pending"] == 1

    # Once the server accepts tokens again, the queued event syncs without
    # loss; the account service uses the refresh token saved in the vault.
    cloud.always_401_ingest = False
    clock.advance(6.0)
    recovered = service.run_once()
    assert recovered["synced"] == 1
    assert all(row["status"] == "synced" for row in _events(db_path))
    assert cloud.refresh_calls == 3


def test_invalid_refresh_grant_preserves_queue_and_requires_sign_in(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    client = setup["client"]
    cloud = setup["cloud"]
    store = setup["store"]
    db_path = setup["db_path"]
    service = setup["service"]
    user_id = setup["user_id"]
    _share(client)
    _complete(client)

    cloud.invalidate_access_tokens()
    cloud.force_refresh_invalid = True
    result = service.run_once()
    assert result["synced"] == 0
    row = _events(db_path)[0]
    assert row["status"] == "pending"
    assert row["last_error"] == "sign_in_required"
    assert row["acked_at"] is None
    assert cloud.refresh_calls == 1
    assert user_id not in store.tokens
    status = client.get("/api/sync/status").get_json()
    assert status["state"] == "auth_required"
    assert status["pending"] == 1
    assert status["synced"] == 0


def test_revoked_connection_and_partial_consent_block_without_uploading(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    client = setup["client"]
    cloud = setup["cloud"]
    db_path = setup["db_path"]
    service = setup["service"]
    _share(client)
    _complete(client)
    cloud.revoke_connection(setup["connection_id"])

    result = service.run_once()
    assert result["synced"] == 0
    assert cloud.ingest_requests() == []
    row = _events(db_path)[0]
    assert row["status"] == "blocked"
    assert row["last_error"] == "not_shared"
    assert row["acked_at"] is None
    status = client.get("/api/sync/status").get_json()
    assert status["state"] == "blocked"
    assert status["pending"] == 0
    assert status["blocked"] == 1
    assert status["synced"] == 0
    assert status["last_error"]["code"] == "not_shared"

    # A second workspace whose only connection has partial consent (one side
    # withheld) must also block even if a row is visible from the server.
    setup2 = _setup_synced_user(
        make_content_pack, tmp_path / "partial", connect_partner=False
    )
    cloud2 = setup2["cloud"]
    user2 = setup2["user_id"]
    partner2 = cloud2.add_user("partner2@example.test", "partner-pass")
    cloud2.add_connection(user2, partner2, consented_a=True, consented_b=False)
    _share(setup2["client"])
    _complete(setup2["client"])
    result2 = setup2["service"].run_once()
    assert result2["synced"] == 0
    assert cloud2.ingest_requests() == []
    row2 = _events(setup2["db_path"])[0]
    assert row2["status"] == "blocked"
    assert row2["last_error"] == "not_shared"


def test_server_visibility_rejection_and_not_shared_response_keep_events_blocked(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    client = setup["client"]
    cloud = setup["cloud"]
    clock = setup["clock"]
    db_path = setup["db_path"]
    service = setup["service"]
    _share(client)
    _complete(client)

    cloud.fail_visibility_status = (
        400,
        {"code": "P0001", "message": "connection_not_active"},
    )
    first = service.run_once()
    assert first["synced"] == 0
    assert cloud.ingest_requests() == []
    row = _events(db_path)[0]
    assert row["status"] == "blocked"
    assert row["last_error"] == "not_shared"

    # Manual sync resets the blocked retry timer; when the server accepts
    # visibility again the same event uploads.
    cloud.fail_visibility_status = None
    clock.advance(1.0)
    manual = service.run_once(manual=True)
    assert manual["synced"] == 1
    assert _events(db_path)[0]["status"] == "synced"

    # Server ingest returning not_shared is also treated as blocked, not synced.
    _complete(client, "w01-d02.exercise")
    second_event = [
        row for row in _events(db_path) if row["status"] == "pending"
    ][0]
    cloud.status_overrides = {second_event["id"]: "not_shared"}
    result = service.run_once()
    assert result["synced"] == 0
    row = _events(db_path)[-1]
    assert row["status"] == "blocked"
    assert row["last_error"] == "not_shared"
    assert row["acked_at"] is None
    assert cloud.event_ids() == [_events(db_path)[0]["id"]]


def test_private_programme_excluded_until_locally_shared_again(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,), name="legacy")
    second_pack = _write_second_pack(tmp_path / "second-pack")
    cloud = FakeCloud()
    user_id = cloud.add_user("learner@example.test", "secret-pass")
    partner_id = cloud.add_user("partner@example.test", "partner-pass")
    cloud.add_connection(user_id, partner_id)
    app, client, db_path, cloud, store, clock = _make_sync_app(
        pack,
        tmp_path,
        cloud=cloud,
        extra={"PROGRAMME_DIRS": [str(second_pack)]},
    )
    _login(client, "learner@example.test")
    service = _service(app)

    _share(client, "gsoc-academy", True)
    _share(client, "second-programme", True)
    _complete(client, "w01-d01.exercise", "gsoc-academy")
    _complete(client, "w01-d01.exercise", "second-programme")
    # Local opt-out before upload stops the private programme from uploading.
    _share(client, "second-programme", False)
    second_events_before = [
        event
        for event in _events(db_path)
        if event["programme_id"] == "second-programme"
    ]
    assert len(second_events_before) == 1
    assert service.run_once()["synced"] == 1

    uploaded_programmes = {
        event["payload"]["programme_id"] for event in cloud.events.values()
    }
    assert len(uploaded_programmes) == 1
    assert uploaded_programmes == set(cloud.programmes)
    # The private programme's cloud row was never created and its event stays
    # pending, untouched, in SQLite.
    local_rows = _events(db_path)
    legacy_row = next(
        row for row in local_rows if row["programme_id"] == "gsoc-academy"
    )
    second_row = next(
        row for row in local_rows if row["programme_id"] == "second-programme"
    )
    assert legacy_row["status"] == "synced"
    assert second_row["status"] == "pending"
    assert second_row["attempt_count"] == 0
    assert second_row["next_attempt_at"] is None
    assert len(cloud.programmes) == 1
    assert any(
        row["client_key"] == "gsoc-academy" for row in cloud.programmes.values()
    )
    assert not any(
        row["client_key"] == "second-programme" for row in cloud.programmes.values()
    )

    # Re-sharing the second programme uploads the preserved pending event.
    _share(client, "second-programme", True)
    assert service.run_once()["synced"] == 1
    assert all(row["status"] == "synced" for row in _events(db_path))
    assert len(cloud.events) == 2
    assert {row["client_key"] for row in cloud.programmes.values()} == {
        "gsoc-academy",
        "second-programme",
    }


def test_ingest_status_mapping_and_http_400_isolation(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    client = setup["client"]
    cloud = setup["cloud"]
    db_path = setup["db_path"]
    service = setup["service"]
    _share(client)
    _complete(client, "w01-d01.exercise")
    _complete(client, "w01-d02.exercise")
    events = _events(db_path)
    bad_event, good_event = events[0], events[1]
    cloud.status_overrides = {
        bad_event["id"]: "invalid",
        good_event["id"]: "accepted",
    }

    result = service.run_once()
    assert result["synced"] == 1
    rows = {row["id"]: row for row in _events(db_path)}
    assert rows[bad_event["id"]]["status"] == "failed"
    assert rows[bad_event["id"]]["last_error"] == "invalid"
    assert rows[bad_event["id"]]["acked_at"] is None
    assert rows[bad_event["id"]]["next_attempt_at"] is None
    assert rows[good_event["id"]]["status"] == "synced"
    assert cloud.event_ids() == [good_event["id"]]
    status = client.get("/api/sync/status").get_json()
    assert status["failed"] == 1
    assert status["synced"] == 1
    assert status["state"] == "error"

    # An HTTP 400 batch response is split so a bad item is quarantined while
    # valid items still sync in the same pass.
    cloud.status_overrides = {}
    _complete(client, "w01-d03.exercise")
    _complete(client, "w01-d04.exercise")
    new_events = [
        row for row in _events(db_path) if row["status"] == "pending"
    ]
    assert len(new_events) == 2
    cloud.reject_http_400_ids = {new_events[0]["id"]}
    result = service.run_once()
    assert result["synced"] == 1
    rows = {row["id"]: row for row in _events(db_path)}
    assert rows[new_events[0]["id"]]["status"] == "failed"
    assert rows[new_events[0]["id"]]["last_error"] == "sync_request_failed"
    assert rows[new_events[1]["id"]]["status"] == "synced"
    assert rows[new_events[0]["id"]]["id"] not in cloud.event_ids()


def test_quiz_upload_contains_only_allowlisted_summary_no_private_content(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    install_quiz_activity(
        pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz(), day_index=0
    )
    cloud = FakeCloud()
    user_id = cloud.add_user("learner@example.test", "secret-pass")
    partner_id = cloud.add_user("partner@example.test", "partner-pass")
    cloud.add_connection(user_id, partner_id)
    app, client, db_path, cloud, store, clock = _make_sync_app(
        pack, tmp_path, cloud=cloud
    )
    _login(client, "learner@example.test")
    _share(client)
    response = client.post(
        f"/api/programmes/{_mapped_id(client, 'gsoc-academy')}/quizzes/quiz-w01/attempts",
        json={"answers": CORRECT_ANSWERS},
    )
    assert response.status_code == 201, response.get_data(as_text=True)
    service = _service(app)
    assert service.run_once()["synced"] == 1

    requests = cloud.ingest_requests()
    assert len(requests) == 1
    body = requests[0]["body"]
    assert isinstance(body, dict)
    assert set(body) == {"p_events"}
    event = body["p_events"][0]
    assert set(event) <= ALLOWED_EVENT_KEYS
    assert event["event_type"] == "quiz_attempt_recorded"
    assert "schema_version" not in event
    assert "device_id" not in event
    assert "device_seq" not in event
    assert set(event["summary"]) == {
        "title",
        "week",
        "day",
        "quiz_id",
        "attempt_ref",
        "score",
        "max_score",
        "passed",
        "percentage",
        "content_version",
        "scoring_version",
    }
    raw_request = json.dumps(requests[0]["body"])
    for forbidden in (
        "answers",
        "correct_answer",
        "accepted_answers",
        "questions",
        "prompt",
        "explanation",
        SENSITIVE_STRING,
        "git status",
        "Practice content for day",
        "Lesson 1",
    ):
        assert forbidden not in raw_request
    assert len(cloud.ingest_calls[0]) == 1


def test_concurrent_local_writes_during_network_sync_are_not_blocked_or_lost(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    app = setup["app"]
    client = setup["client"]
    cloud = setup["cloud"]
    db_path = setup["db_path"]
    service = setup["service"]
    _share(client)
    _complete(client, "w01-d01.exercise")
    first_event = _events(db_path)[0]
    started = threading.Event()
    release = threading.Event()
    cloud.ingest_gate = (started, release)

    worker = threading.Thread(target=service.run_once, daemon=True)
    worker.start()
    assert started.wait(timeout=5.0)
    try:
        # Local API writes use a new request-scoped connection and must not
        # wait on any SQLite transaction while the worker is in HTTP.
        writer = app.test_client()
        local_start = time.monotonic()
        complete_response = writer.post(
            "/api/programmes/gsoc-academy/activities/w01-d02.exercise/complete"
        )
        elapsed = time.monotonic() - local_start
        assert complete_response.status_code == 200
        assert elapsed < 2.0
        rows = _events(db_path)
        assert len(rows) == 2
        assert rows[0]["status"] == "pending"
        assert rows[1]["status"] == "pending"
    finally:
        release.set()
    worker.join(timeout=5.0)
    assert not worker.is_alive()
    rows = {row["id"]: row for row in _events(db_path)}
    assert rows[first_event["id"]]["status"] == "synced"
    second_pending = [
        row for row in rows.values() if row["id"] != first_event["id"]
    ][0]
    assert second_pending["status"] == "pending"
    assert service.run_once()["synced"] == 1
    assert all(row["status"] == "synced" for row in _events(db_path))
    assert len(cloud.events) == 2


def test_restart_rehydrates_vault_and_syncs_preserved_pending_events(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    cloud = FakeCloud()
    user_id = cloud.add_user("learner@example.test", "secret-pass")
    partner_id = cloud.add_user("partner@example.test", "partner-pass")
    cloud.add_connection(user_id, partner_id)
    store = FakeCredentialStore()
    clock = FakeClock()
    db_path = tmp_path / "restart.sqlite3"
    app1, client1, _, _, _, _ = _make_sync_app(
        pack, tmp_path, cloud=cloud, store=store, clock=clock, db_path=db_path
    )
    _login(client1, "learner@example.test")
    _share(client1)
    _complete(client1)
    event_id = _events(db_path)[0]["id"]
    cloud.fail_network = True
    assert _service(app1).run_once()["synced"] == 0
    assert _events(db_path)[0]["status"] == "pending"

    cloud.fail_network = False
    clock.advance(6.0)
    app2, client2, _, _, _, _ = _make_sync_app(
        pack, tmp_path, cloud=cloud, store=store, clock=clock, db_path=db_path
    )
    result = _service(app2).run_once()
    assert result["synced"] == 1
    row = _events(db_path)[0]
    assert row["id"] == event_id
    assert row["status"] == "synced"
    assert cloud.event_ids() == [event_id]
    assert cloud.refresh_calls == 1
    assert user_id in store.tokens


def test_logout_preserves_pending_events_and_relogin_syncs(
    make_content_pack, tmp_path: Path
) -> None:
    setup = _setup_synced_user(make_content_pack, tmp_path)
    app = setup["app"]
    client = setup["client"]
    cloud = setup["cloud"]
    clock = setup["clock"]
    store = setup["store"]
    db_path = setup["db_path"]
    service = setup["service"]
    user_id = setup["user_id"]
    _share(client)
    _complete(client)
    event_id = _events(db_path)[0]["id"]

    csrf = _csrf(client)
    logout = client.post("/api/account/logout", headers={"X-CSRF-Token": csrf})
    assert logout.status_code == 200
    assert user_id not in store.tokens
    row = _events(db_path)[0]
    assert row["id"] == event_id
    assert row["status"] == "pending"
    assert row["attempt_count"] == 0
    assert cloud.event_ids() == []

    result = service.run_once()
    assert result["synced"] == 0
    row = _events(db_path)[0]
    assert row["status"] == "pending"
    assert row["last_error"] == "sign_in_required"
    assert row["acked_at"] is None
    status = client.get("/api/sync/status").get_json()
    assert status["state"] == "auth_required"
    assert status["pending"] == 1
    assert status["synced"] == 0

    _login(client, "learner@example.test")
    clock.advance(6.0)
    assert service.run_once()["synced"] == 1
    assert _events(db_path)[0]["id"] == event_id
    assert _events(db_path)[0]["status"] == "synced"
    assert cloud.event_ids() == [event_id]


def test_two_user_isolation_and_account_switch_preserve_pending(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    cloud = FakeCloud()
    user_a = cloud.add_user("a@example.test", "pass-a")
    user_b = cloud.add_user("b@example.test", "pass-b")
    cloud.add_connection(user_a, user_b)
    app_a, client_a, db_a, _, store_a, clock_a = _make_sync_app(
        pack, tmp_path / "a", cloud=cloud
    )
    app_b, client_b, db_b, _, store_b, clock_b = _make_sync_app(
        pack, tmp_path / "b", cloud=cloud
    )
    _login(client_a, "a@example.test", "pass-a")
    _login(client_b, "b@example.test", "pass-b")
    _share(client_a)
    _share(client_b)
    from academy.content import load_programme

    programme = load_programme(pack)

    def queue_completion(path, day):
        with closing(connect(path)) as connection:
            outbox.enqueue_activity_event(
                connection, programme_id=programme.id, week=1, day=day,
                activity=programme.weeks[0].days[day - 1].activities[0],
                event_type="activity_completed", revision=1,
                occurred_at="2026-12-24T10:00:00Z",
            )
            connection.commit()

    queue_completion(db_a, 1)
    queue_completion(db_b, 1)
    event_a = _events(db_a)[0]["id"]
    event_b = _events(db_b)[0]["id"]

    assert _service(app_a).run_once()["synced"] == 1
    assert cloud.event_ids() == [event_a]
    assert cloud.events[event_a]["user_id"] == user_a
    assert _events(db_b)[0]["status"] == "pending"

    assert _service(app_b).run_once()["synced"] == 1
    assert set(cloud.event_ids()) == {event_a, event_b}
    assert cloud.events[event_b]["user_id"] == user_b
    assert len(cloud.programmes) == 2
    assert {row["owner_id"] for row in cloud.programmes.values()} == {
        user_a,
        user_b,
    }

    # Signing in as B must leave the pending event alone.
    queue_completion(db_a, 2)
    pending_a = [row for row in _events(db_a) if row["status"] == "pending"]
    assert len(pending_a) == 1
    switched = client_a.post(
        "/api/account/login",
        json={"email": "b@example.test", "password": "pass-b"},
        headers={"X-CSRF-Token": _csrf(client_a)},
    )
    assert switched.status_code == 200
    assert switched.get_json()["account"]["user_id"] == user_b
    row_after = [row for row in _events(db_a) if row["id"] == pending_a[0]["id"]]
    assert row_after[0]["status"] == "pending"
    assert row_after[0]["acked_at"] is None


def test_sync_status_manual_endpoint_csrf_and_default_disabled(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    disabled_app = create_app(
        {
            "DATABASE": str(tmp_path / "disabled.sqlite3"),
            "CONTENT_DIR": str(pack),
            "TESTING": True,
        }
    )
    disabled_client = disabled_app.test_client()
    status = disabled_client.get("/api/sync/status")
    assert status.status_code == 200
    payload = status.get_json()
    assert payload["enabled"] is False
    assert payload["state"] == "disabled"
    assert payload["pending"] == 0
    assert payload["synced"] == 0
    assert payload["failed"] == 0
    assert payload["last_sync_at"] is None
    assert payload["last_error"] is None

    no_csrf = disabled_client.post("/api/sync/now")
    assert no_csrf.status_code == 403
    assert no_csrf.get_json()["error"]["code"] == "csrf_failed"
    disabled_csrf = _csrf(disabled_client)
    disabled_now = disabled_client.post(
        "/api/sync/now", headers={"X-CSRF-Token": disabled_csrf}
    )
    assert disabled_now.status_code == 200
    data = disabled_now.get_json()
    assert data["accepted"] is False
    assert data["mode"] == "disabled"
    assert data["status"]["state"] == "disabled"

    setup = _setup_synced_user(make_content_pack, tmp_path / "enabled")
    client = setup["client"]
    cloud = setup["cloud"]
    store = setup["store"]
    user_id = setup["user_id"]
    _share(client)
    _complete(client)
    csrf = _csrf(client)
    status_response = client.get("/api/sync/status")
    assert status_response.status_code == 200
    status_raw = status_response.get_data(as_text=True)
    status_data = status_response.get_json()
    assert status_data["enabled"] is True
    assert status_data["bound"] is True
    assert status_data["pending"] == 1
    assert status_data["state"] == "pending"
    for secret in (
        PUBLIC_KEY,
        BASE_URL,
        *cloud.issued_access_tokens,
        *cloud.issued_refresh_tokens,
    ):
        assert secret not in status_raw
    for secret in cloud.issued_access_tokens | cloud.issued_refresh_tokens:
        assert secret.encode("utf-8") not in setup["db_path"].read_bytes()

    missing_csrf = client.post("/api/sync/now")
    assert missing_csrf.status_code == 403
    assert missing_csrf.get_json()["error"]["code"] == "csrf_failed"
    manual = client.post("/api/sync/now", headers={"X-CSRF-Token": csrf})
    assert manual.status_code == 200
    result = manual.get_json()
    assert result["accepted"] is True
    assert result["mode"] == "inline"
    assert result["result"]["synced"] == 1
    assert result["status"]["pending"] == 0
    assert result["status"]["synced"] == 1
    assert cloud.event_ids() == [_events(setup["db_path"])[0]["id"]]
    assert user_id in store.tokens


def test_background_worker_startup_and_event_wake_syncs_automatically(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    cloud = FakeCloud()
    user_id = cloud.add_user("learner@example.test", "secret-pass")
    partner_id = cloud.add_user("partner@example.test", "partner-pass")
    cloud.add_connection(user_id, partner_id)
    app, client, db_path, cloud, store, clock = _make_sync_app(
        pack,
        tmp_path,
        cloud=cloud,
        extra={
            "SYNC_BACKGROUND": True,
            "SYNC_POLL_SECONDS": 0.05,
        },
    )
    service = _service(app)
    try:
        _login(client, "learner@example.test")
        _share(client)
        _complete(client)
        deadline = time.monotonic() + 4.0
        while time.monotonic() < deadline:
            if cloud.event_ids():
                break
            time.sleep(0.05)
        assert cloud.event_ids() == [_events(db_path)[0]["id"]]
        deadline = time.monotonic() + 4.0
        while time.monotonic() < deadline:
            if _events(db_path)[0]["status"] == "synced":
                break
            time.sleep(0.05)
        assert _events(db_path)[0]["status"] == "synced"
        assert service._thread is not None and service._thread.is_alive()
    finally:
        service.stop()


def test_sync_ui_status_panel_and_storage_hygiene() -> None:
    settings_js = (
        Path(__file__).resolve().parent.parent
        / "academy"
        / "static"
        / "js"
        / "settings.js"
    ).read_text(encoding="utf-8")
    assert 'A.api.get("/api/sync/status")' in settings_js
    assert 'A.api.post("/api/sync/now")' in settings_js
    assert 'id="sync-now"' in settings_js
    assert "Last successful sync" in settings_js
    assert "Pending events" in settings_js
    assert "Sharing not active" in settings_js
    for forbidden in (
        "access_token",
        "refresh_token",
        "sessionStorage",
        "document.cookie",
        "supabase.co",
        "sb_publishable",
        "sb_secret",
    ):
        assert forbidden not in settings_js


def test_assigned_legacy_queue_and_connection_visibility(make_content_pack, tmp_path):
    from academy.content import load_programme

    setup = _setup_synced_user(make_content_pack, tmp_path)
    cloud, client = setup["cloud"], setup["client"]
    cid = setup["connection_id"]
    programme = load_programme(setup["pack"])
    pid = _mapped_id(client, programme.id)
    with closing(connect(setup["db_path"])) as connection:
        _share(client, programme.id)
        outbox.enqueue_activity_event(
            connection, programme_id=programme.id, week=1, day=1,
            activity=programme.weeks[0].days[0].activities[0],
            event_type="activity_completed", revision=1, occurred_at="2026-12-24T10:00:00Z",
        )
        connection.commit()
        status = "/api/internal/outbox?programme_id=" + pid
        assert client.get(status).get_json()["by_status"]["pending"] == 1
        url = f"/api/shared/programmes/{pid}/visibility"
        headers = {"X-CSRF-Token": _csrf(client)}
        response = client.put(url, headers=headers, json={"connection_id": cid, "shared": True})
        assert response.status_code == 200, response.get_json()
        assert cloud.visibility[pid, cid] is True
        assert setup["service"].run_once()["synced"] == 1
        assert client.get(status).get_json()["by_status"]["synced"] == 1
        response = client.put(url, headers=headers, json={"connection_id": cid, "shared": False})
        assert response.status_code == 200
        assert cloud.visibility[pid, cid] is False
        assert not outbox.is_programme_shared(connection, programme.id)
