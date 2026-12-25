#!/usr/bin/env python3
"""Repeatable Phase 3 remote verification for two manually provisioned users.

The script signs in as two existing Supabase Auth users using only the
publishable/anon API key, then exercises RLS, RPCs, sharing, revocation,
forged ownership and idempotent event ingestion through the Data API.

Safety:
  * Refuses non-HTTPS remote URLs and secret/service-role API keys.
  * Requires --confirm-remote-test before making any network request.
  * Does not create users, change Auth settings or call admin endpoints.
  * Removes the test programmes it created (which cascades its events and
    visibility rows) and revokes any active test-user connection on exit,
    unless --keep-test-data is passed.
  * Revoked connection rows remain attached to the dedicated test users because
    the Data API exposes no delete grant for them; remove the test users after
    verification as documented in supabase/README.md.

Required environment variables (SUPABASE_URL and SUPABASE_ANON_KEY may also be
read from the repository .env file):
  SUPABASE_URL
  SUPABASE_ANON_KEY
  PHASE3_TEST_USER_A_EMAIL
  PHASE3_TEST_USER_A_PASSWORD
  PHASE3_TEST_USER_B_EMAIL
  PHASE3_TEST_USER_B_PASSWORD

Usage:
  python supabase/tests/phase3_remote_verify.py --confirm-remote-test
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_ENV_FILE = REPO_ROOT / ".env"
REQUIRED_ENV = (
    "SUPABASE_URL",
    "SUPABASE_ANON_KEY",
    "PHASE3_TEST_USER_A_EMAIL",
    "PHASE3_TEST_USER_A_PASSWORD",
    "PHASE3_TEST_USER_B_EMAIL",
    "PHASE3_TEST_USER_B_PASSWORD",
)
ALLOWED_LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}


class ConfigError(Exception):
    """Invalid or missing local configuration."""


class VerificationError(Exception):
    """A remote security check or setup step failed."""


@dataclass(frozen=True)
class Config:
    base_url: str
    anon_key: str
    user_a_email: str
    user_a_password: str
    user_b_email: str
    user_b_password: str
    timeout: float


@dataclass
class ApiResult:
    status: int
    data: Any
    text: str

    @property
    def ok(self) -> bool:
        return 200 <= self.status < 300

    def error_summary(self) -> str:
        if isinstance(self.data, dict):
            parts: list[str] = []
            for key in ("code", "error_code", "error", "message", "msg", "error_description"):
                value = self.data.get(key)
                if value not in (None, ""):
                    parts.append(f"{key}={value}")
            if parts:
                return "; ".join(parts)[:500]
        snippet = " ".join(self.text.split())
        return snippet[:500] if snippet else "empty response body"


def read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :].lstrip()
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if not key or not key.replace("_", "").isalnum():
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        values[key] = value
    return values


def validate_base_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url or any(ch.isspace() for ch in url):
        raise ConfigError("SUPABASE_URL must be a non-empty URL")
    parsed = urllib.parse.urlsplit(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in ("https", "http"):
        raise ConfigError("SUPABASE_URL must use https:// (http:// is allowed only for loopback)")
    if not host:
        raise ConfigError("SUPABASE_URL has no hostname")
    if parsed.scheme == "http" and host not in ALLOWED_LOCAL_HOSTS:
        raise ConfigError("SUPABASE_URL must use https://; http:// is allowed only for localhost")
    if parsed.username is not None or parsed.password is not None:
        raise ConfigError("SUPABASE_URL must not contain credentials")
    if parsed.query or parsed.fragment:
        raise ConfigError("SUPABASE_URL must not contain a query string or fragment")
    if parsed.path not in ("", "/"):
        raise ConfigError("SUPABASE_URL must be the project origin without a path")
    return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")


def validate_anon_key(key: str) -> None:
    key = key.strip()
    if not key or any(ch.isspace() for ch in key):
        raise ConfigError("SUPABASE_ANON_KEY must be a single non-empty value")
    if key.startswith("sb_secret_"):
        raise ConfigError("SUPABASE_ANON_KEY is a secret key; use the publishable/anon key only")
    if key.startswith("sb_publishable_"):
        return
    parts = key.split(".")
    if len(parts) != 3:
        raise ConfigError("SUPABASE_ANON_KEY is not a recognized publishable or legacy anon key")
    try:
        payload_part = parts[1] + "=" * (-len(parts[1]) % 4)
        payload = json.loads(base64.urlsafe_b64decode(payload_part.encode("ascii")).decode("utf-8"))
    except Exception as exc:  # noqa: BLE001 - normalize malformed key errors
        raise ConfigError("SUPABASE_ANON_KEY JWT payload could not be decoded") from exc
    role = payload.get("role") if isinstance(payload, dict) else None
    if role == "anon":
        return
    if role == "service_role":
        raise ConfigError("SUPABASE_ANON_KEY is a service_role key; refusing to use it")
    raise ConfigError(f"SUPABASE_ANON_KEY has unsupported JWT role {role!r}; expected anon")


def load_config(env_file: Path | None, timeout: float) -> Config:
    if timeout <= 0 or timeout > 120:
        raise ConfigError("--timeout must be greater than 0 and at most 120 seconds")
    values: dict[str, str] = {}
    path = env_file if env_file is not None else DEFAULT_ENV_FILE
    if path.exists():
        try:
            values.update(read_env_file(path))
        except OSError as exc:
            raise ConfigError(f"could not read env file {path}: {exc}") from exc
    elif env_file is not None:
        raise ConfigError(f"env file not found: {path}")
    for key, value in os.environ.items():
        values[key] = value

    missing = [name for name in REQUIRED_ENV if not values.get(name, "").strip()]
    if missing:
        raise ConfigError("missing required environment variables: " + ", ".join(missing))

    base_url = validate_base_url(values["SUPABASE_URL"])
    anon_key = values["SUPABASE_ANON_KEY"].strip()
    validate_anon_key(anon_key)
    email_a = values["PHASE3_TEST_USER_A_EMAIL"].strip()
    email_b = values["PHASE3_TEST_USER_B_EMAIL"].strip()
    if email_a.casefold() == email_b.casefold():
        raise ConfigError("PHASE3_TEST_USER_A_EMAIL and PHASE3_TEST_USER_B_EMAIL must differ")
    password_a = values["PHASE3_TEST_USER_A_PASSWORD"]
    password_b = values["PHASE3_TEST_USER_B_PASSWORD"]
    if not password_a or not password_b:
        raise ConfigError("test user passwords must not be empty")
    return Config(
        base_url=base_url,
        anon_key=anon_key,
        user_a_email=email_a,
        user_a_password=password_a,
        user_b_email=email_b,
        user_b_password=password_b,
        timeout=timeout,
    )


def decode_body(raw: bytes) -> tuple[Any, str]:
    text = raw.decode("utf-8", errors="replace")
    if not text.strip():
        return None, text
    try:
        return json.loads(text), text
    except json.JSONDecodeError:
        return None, text


def http_request(
    method: str,
    url: str,
    *,
    headers: dict[str, str],
    timeout: float,
    body: Any | None = None,
) -> ApiResult:
    data: bytes | None = None
    request_headers = dict(headers)
    if body is not None:
        data = json.dumps(body, separators=(",", ":")).encode("utf-8")
        request_headers.setdefault("Content-Type", "application/json")
    request = urllib.request.Request(url, data=data, headers=request_headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read()
            parsed, text = decode_body(raw)
            return ApiResult(response.status, parsed, text)
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        parsed, text = decode_body(raw)
        return ApiResult(exc.code, parsed, text)
    except urllib.error.URLError as exc:
        path = urllib.parse.urlsplit(url).path
        raise VerificationError(f"network error during {method} {path}: {exc.reason}") from exc
    except TimeoutError as exc:
        path = urllib.parse.urlsplit(url).path
        raise VerificationError(f"request timed out during {method} {path}") from exc


def parse_uuid(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise VerificationError(f"{label}: expected a UUID string, got {type(value).__name__}")
    try:
        return str(uuid.UUID(value))
    except (ValueError, AttributeError) as exc:
        raise VerificationError(f"{label}: invalid UUID value") from exc


def completed_event(
    event_id: str,
    programme_id: str,
    *,
    title: str = "Exercise 1",
    week: int = 1,
    day: int = 1,
    revision: int = 1,
    estimated_minutes: int = 30,
    occurred_at: str = "2026-12-25T10:00:00Z",
    extra_top: dict[str, Any] | None = None,
    extra_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    summary: dict[str, Any] = {"title": title, "week": week, "day": day}
    if extra_summary:
        summary.update(extra_summary)
    item: dict[str, Any] = {
        "id": event_id,
        "programme_id": programme_id,
        "event_type": "activity_completed",
        "activity_ref": "w01-d01.exercise",
        "activity_type": "exercise",
        "revision": revision,
        "estimated_minutes": estimated_minutes,
        "occurred_at": occurred_at,
        "summary": summary,
    }
    if extra_top:
        item.update(extra_top)
    return item


def quiz_event(
    event_id: str,
    programme_id: str,
    attempt_ref: str,
    *,
    title: str = "Quiz 1",
    occurred_at: str = "2026-12-25T10:05:00Z",
    extra_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "title": title,
        "week": 1,
        "day": 1,
        "quiz_id": "quiz-w01",
        "attempt_ref": attempt_ref,
        "score": 6,
        "max_score": 6,
        "passed": True,
        "percentage": 100.0,
        "content_version": "sha256:test",
        "scoring_version": 1,
    }
    if extra_summary:
        summary.update(extra_summary)
    return {
        "id": event_id,
        "programme_id": programme_id,
        "event_type": "quiz_attempt_recorded",
        "activity_ref": "w01-d01.quiz",
        "activity_type": "quiz",
        "revision": 1,
        "estimated_minutes": 0,
        "occurred_at": occurred_at,
        "attempt_ref": attempt_ref,
        "summary": summary,
    }


def _eq(value: Any) -> str:
    return f"eq.{value}"


class RemoteVerifier:
    def __init__(self, config: Config, *, keep_test_data: bool) -> None:
        self.config = config
        self.keep_test_data = keep_test_data
        self.tokens: dict[str, str] = {}
        self.user_ids: dict[str, str] = {}
        self.tracked_programmes: list[tuple[str, str, str]] = []
        self.checks = 0
        self.run_id = uuid.uuid4().hex[:12]
        self.connection_id = ""
        self.programme_a_id = ""
        self.programme_b_id = ""
        self.event_a_id = ""
        self.quiz_a_id = ""

    # ------------------------------------------------------------------ setup
    def _check(self, label: str) -> None:
        self.checks += 1
        print(f"PASS  {label}", flush=True)

    def _require(self, condition: Any, message: str) -> None:
        if not condition:
            raise VerificationError(message)

    def _headers(self, token: str | None) -> dict[str, str]:
        headers = {"apikey": self.config.anon_key, "Accept": "application/json"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        return headers

    def _rest(
        self,
        method: str,
        path: str,
        token: str | None,
        *,
        query: list[tuple[str, str]] | None = None,
        body: Any | None = None,
        prefer: str | None = None,
    ) -> ApiResult:
        url = f"{self.config.base_url}/rest/v1/{path}"
        if query:
            url = f"{url}?{urllib.parse.urlencode(query)}"
        headers = self._headers(token)
        if prefer:
            headers["Prefer"] = prefer
        return http_request(
            method,
            url,
            headers=headers,
            timeout=self.config.timeout,
            body=body,
        )

    def _expect_ok(self, result: ApiResult, label: str) -> None:
        if not result.ok:
            raise VerificationError(
                f"{label}: HTTP {result.status} ({result.error_summary()})"
            )

    def _expect_denied(
        self,
        result: ApiResult,
        label: str,
        *,
        contains: str | None = None,
    ) -> None:
        if result.ok:
            raise VerificationError(
                f"{label}: expected denial but server returned HTTP {result.status}"
            )
        if contains is not None:
            haystack = f"{result.text} {result.error_summary()}".lower()
            if contains.lower() not in haystack:
                raise VerificationError(
                    f"{label}: expected {contains!r}, got HTTP {result.status} "
                    f"({result.error_summary()})"
                )

    def _rows_from_mutation(self, result: ApiResult, label: str) -> list[Any]:
        data = result.data
        if data is None:
            return []
        if not isinstance(data, list):
            raise VerificationError(f"{label}: expected a JSON row list")
        return data

    def _expect_empty(self, rows: list[Any], label: str) -> None:
        if rows:
            raise VerificationError(f"{label}: expected no rows, got {len(rows)}")

    def _get_rows(
        self,
        table: str,
        token: str | None,
        *,
        filters: list[tuple[str, str]] | None = None,
        select: str = "*",
    ) -> list[Any]:
        query = [("select", select)]
        if filters:
            query.extend(filters)
        result = self._rest("GET", table, token, query=query)
        self._expect_ok(result, f"GET {table}")
        if not isinstance(result.data, list):
            raise VerificationError(f"GET {table}: expected a JSON list response")
        return result.data

    def _insert(
        self,
        table: str,
        token: str,
        rows: list[dict[str, Any]],
        label: str,
    ) -> list[Any]:
        result = self._rest(
            "POST",
            table,
            token,
            body=rows,
            prefer="return=representation",
        )
        self._expect_ok(result, label)
        return self._rows_from_mutation(result, label)

    def _patch(
        self,
        table: str,
        token: str,
        filters: list[tuple[str, str]],
        body: dict[str, Any],
        label: str,
    ) -> list[Any]:
        result = self._rest(
            "PATCH",
            table,
            token,
            query=filters,
            body=body,
            prefer="return=representation",
        )
        self._expect_ok(result, label)
        return self._rows_from_mutation(result, label)

    def _rpc(
        self,
        name: str,
        token: str | None,
        args: dict[str, Any],
        label: str,
    ) -> Any:
        result = self._rest("POST", f"rpc/{name}", token, body=args)
        self._expect_ok(result, label)
        return result.data

    def _ingest(
        self,
        token: str,
        events: list[dict[str, Any]],
        label: str,
    ) -> Any:
        return self._rpc("ingest_activity_events", token, {"p_events": events}, label)

    def _expect_ingest(
        self,
        result: Any,
        expected: list[tuple[str, str]],
        label: str,
    ) -> None:
        if not isinstance(result, list) or len(result) != len(expected):
            raise VerificationError(
                f"{label}: expected {len(expected)} ingest result(s), got {result!r}"
            )
        for actual, (expected_id, expected_status) in zip(result, expected):
            if not isinstance(actual, dict):
                raise VerificationError(f"{label}: invalid ingest result shape")
            if actual.get("id") != expected_id or actual.get("status") != expected_status:
                raise VerificationError(
                    f"{label}: expected id={expected_id} status={expected_status}, "
                    f"got id={actual.get('id')} status={actual.get('status')}"
                )

    def _login(self, label: str, email: str, password: str) -> None:
        url = f"{self.config.base_url}/auth/v1/token?grant_type=password"
        result = http_request(
            "POST",
            url,
            headers={"apikey": self.config.anon_key, "Accept": "application/json"},
            timeout=self.config.timeout,
            body={"email": email, "password": password},
        )
        if not result.ok:
            raise VerificationError(
                f"login failed for test user {label}: HTTP {result.status} "
                f"({result.error_summary()})"
            )
        if not isinstance(result.data, dict):
            raise VerificationError(f"login response for test user {label} is not an object")
        token = result.data.get("access_token")
        user = result.data.get("user")
        if not isinstance(token, str) or not token:
            raise VerificationError(f"login response for test user {label} has no access token")
        if not isinstance(user, dict):
            raise VerificationError(f"login response for test user {label} has no user object")
        user_id = parse_uuid(user.get("id"), f"test user {label} id")
        self.tokens[label] = token
        self.user_ids[label] = user_id

    def _login_users(self) -> None:
        self._login("A", self.config.user_a_email, self.config.user_a_password)
        self._login("B", self.config.user_b_email, self.config.user_b_password)
        if self.user_ids["A"] == self.user_ids["B"]:
            raise VerificationError("test users A and B resolved to the same Auth user id")
        self._check("both test users authenticated with distinct identities")

    # --------------------------------------------------------------- cleanup
    def _cleanup(self) -> list[str]:
        errors: list[str] = []
        for programme_id, token, owner_label in list(self.tracked_programmes):
            try:
                result = self._rest(
                    "DELETE",
                    "programmes",
                    token,
                    query=[("id", _eq(programme_id))],
                )
                if not result.ok:
                    errors.append(
                        f"delete programme {programme_id} as {owner_label}: "
                        f"HTTP {result.status} ({result.error_summary()})"
                    )
            except Exception as exc:  # noqa: BLE001 - report all cleanup failures
                errors.append(f"delete programme {programme_id} as {owner_label}: {exc}")
        self.tracked_programmes.clear()

        token_a = self.tokens.get("A")
        user_a = self.user_ids.get("A")
        user_b = self.user_ids.get("B")
        if token_a and user_a and user_b:
            try:
                rows = self._get_rows(
                    "learning_connections",
                    token_a,
                    filters=[("revoked_at", "is.null")],
                )
                pair = {user_a, user_b}
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    if {row.get("user_a"), row.get("user_b")} != pair:
                        continue
                    connection_id = parse_uuid(row.get("id"), "active test connection id")
                    result = self._rest(
                        "POST",
                        "rpc/revoke_connection",
                        token_a,
                        body={"p_connection_id": connection_id},
                    )
                    if not result.ok:
                        errors.append(
                            f"revoke active test connection {connection_id}: "
                            f"HTTP {result.status} ({result.error_summary()})"
                        )
            except Exception as exc:  # noqa: BLE001 - report all cleanup failures
                errors.append(f"revoke active test connection: {exc}")
        return errors

    def _cleanup_best_effort(self) -> None:
        for error in self._cleanup():
            print(f"WARN  cleanup: {error}", file=sys.stderr)

    # ------------------------------------------------------------------- run
    def run(self) -> int:
        try:
            self._login_users()
            self._verify_profiles()
            self._verify_programmes_and_direct_dml()
            self._verify_connection_and_sharing()
            self._verify_revocation_and_new_request()
            self._verify_anon_denied()
        except BaseException:
            if not self.keep_test_data:
                self._cleanup_best_effort()
            raise
        if not self.keep_test_data:
            errors = self._cleanup()
            if errors:
                raise VerificationError("cleanup failed: " + "; ".join(errors))
        return self.checks

    # -------------------------------------------------------------- profiles
    def _ensure_profile(self, label: str, user_id: str, display_name: str) -> None:
        token = self.tokens[label]
        rows = self._get_rows(
            "profiles", token, filters=[("user_id", _eq(user_id))]
        )
        fields = {"display_name": display_name, "timezone": "UTC", "daily_goal_minutes": 90}
        if rows:
            updated = self._patch(
                "profiles",
                token,
                [("user_id", _eq(user_id))],
                fields,
                f"update profile for test user {label}",
            )
            self._require(
                len(updated) == 1 and isinstance(updated[0], dict),
                f"test user {label} could not update own profile",
            )
            row = updated[0]
        else:
            inserted = self._insert(
                "profiles",
                token,
                [{"user_id": user_id, **fields}],
                f"create profile for test user {label}",
            )
            self._require(
                len(inserted) == 1 and isinstance(inserted[0], dict),
                f"test user {label} could not create own profile",
            )
            row = inserted[0]
        self._require(
            row.get("user_id") == user_id and row.get("display_name") == display_name,
            f"profile for test user {label} has unexpected ownership or values",
        )

    def _verify_profiles(self) -> None:
        user_a = self.user_ids["A"]
        user_b = self.user_ids["B"]
        token_a = self.tokens["A"]
        self._ensure_profile("A", user_a, "Phase 3 Test A")
        self._ensure_profile("B", user_b, "Phase 3 Test B")
        self._check("each test user can create or update own profile")

        self._expect_empty(
            self._get_rows("profiles", token_a, filters=[("user_id", _eq(user_b))]),
            "A can read B profile",
        )
        self._expect_empty(
            self._get_rows("profiles", self.tokens["B"], filters=[("user_id", _eq(user_a))]),
            "B can read A profile",
        )
        self._check("profile reads are isolated to the owning user")

        hacked = self._patch(
            "profiles",
            token_a,
            [("user_id", _eq(user_b))],
            {"display_name": "Hacked by A"},
            "cross-user profile update",
        )
        self._expect_empty(hacked, "A modified B profile")
        b_rows = self._get_rows("profiles", self.tokens["B"], filters=[("user_id", _eq(user_b))])
        self._require(
            len(b_rows) == 1 and b_rows[0].get("display_name") == "Phase 3 Test B",
            "B profile changed after A cross-user update attempt",
        )

        forged_update = self._rest(
            "PATCH",
            "profiles",
            token_a,
            query=[("user_id", _eq(user_a))],
            body={"user_id": user_b},
            prefer="return=representation",
        )
        self._expect_denied(forged_update, "profile owner reassignment")

        invalid_tz = self._rest(
            "PATCH",
            "profiles",
            token_a,
            query=[("user_id", _eq(user_a))],
            body={"timezone": "Mars/Olympus"},
            prefer="return=representation",
        )
        self._expect_denied(invalid_tz, "invalid profile timezone")
        a_rows = self._get_rows("profiles", token_a, filters=[("user_id", _eq(user_a))])
        self._require(
            len(a_rows) == 1
            and a_rows[0].get("user_id") == user_a
            and a_rows[0].get("timezone") == "UTC",
            "A profile changed after denied ownership/timezone update",
        )
        self._check("profile ownership reassignment and invalid timezone are rejected")

    # ------------------------------------------- programmes and forged owners
    def _verify_programmes_and_direct_dml(self) -> None:
        token_a = self.tokens["A"]
        token_b = self.tokens["B"]
        user_a = self.user_ids["A"]
        user_b = self.user_ids["B"]

        forged_id = str(uuid.uuid4())
        forged = self._rest(
            "POST",
            "programmes",
            token_a,
            body=[
                {
                    "id": forged_id,
                    "owner_id": user_b,
                    "client_key": f"phase3-remote-forged-{self.run_id}",
                    "title": "Forged Owner Programme",
                    "total_days": 1,
                    "total_activities": 1,
                }
            ],
            prefer="return=representation",
        )
        self._expect_denied(forged, "forged programme owner_id insert")
        self._expect_empty(
            self._get_rows("programmes", token_a, filters=[("id", _eq(forged_id))]),
            "forged programme visible to A",
        )
        self._expect_empty(
            self._get_rows("programmes", token_b, filters=[("id", _eq(forged_id))]),
            "forged programme visible to B",
        )
        self._check("forged programme owner_id is rejected and no row is created")

        self.programme_a_id = str(uuid.uuid4())
        rows = self._insert(
            "programmes",
            token_a,
            [
                {
                    "id": self.programme_a_id,
                    "client_key": f"phase3-remote-{self.run_id}-a",
                    "title": "Phase 3 Test A Shared",
                    "total_days": 10,
                    "total_activities": 20,
                }
            ],
            "create A programme",
        )
        self.tracked_programmes.append((self.programme_a_id, token_a, "A"))
        self._require(
            len(rows) == 1
            and rows[0].get("id") == self.programme_a_id
            and rows[0].get("owner_id") == user_a,
            "A programme was not created with A as owner",
        )

        self.programme_b_id = str(uuid.uuid4())
        rows = self._insert(
            "programmes",
            token_b,
            [
                {
                    "id": self.programme_b_id,
                    "client_key": f"phase3-remote-{self.run_id}-b",
                    "title": "Phase 3 Test B Shared",
                    "total_days": 5,
                    "total_activities": 10,
                }
            ],
            "create B programme",
        )
        self.tracked_programmes.append((self.programme_b_id, token_b, "B"))
        self._require(
            len(rows) == 1
            and rows[0].get("id") == self.programme_b_id
            and rows[0].get("owner_id") == user_b,
            "B programme was not created with B as owner",
        )
        self._check("programme ownership is derived from auth.uid() for each user")

        self._expect_empty(
            self._get_rows("programmes", token_b, filters=[("id", _eq(self.programme_a_id))]),
            "B can read unshared A programme",
        )
        self._expect_empty(
            self._get_rows("programmes", token_a, filters=[("id", _eq(self.programme_b_id))]),
            "A can read unshared B programme",
        )

        changed = self._patch(
            "programmes",
            token_b,
            [("id", _eq(self.programme_a_id))],
            {"title": "Hacked by B"},
            "B update A programme",
        )
        self._expect_empty(changed, "B updated A programme")
        deleted = self._rest(
            "DELETE",
            "programmes",
            token_b,
            query=[("id", _eq(self.programme_a_id))],
            prefer="return=representation",
        )
        self._expect_ok(deleted, "B delete A programme")
        self._expect_empty(
            self._rows_from_mutation(deleted, "B delete A programme"),
            "B deleted A programme",
        )
        a_rows = self._get_rows("programmes", token_a, filters=[("id", _eq(self.programme_a_id))])
        self._require(
            len(a_rows) == 1 and a_rows[0].get("title") == "Phase 3 Test A Shared",
            "A programme changed after B update/delete attempts",
        )

        b_changed = self._patch(
            "programmes",
            token_a,
            [("id", _eq(self.programme_b_id))],
            {"title": "Hacked by A"},
            "A update B programme",
        )
        self._expect_empty(b_changed, "A updated B programme")
        b_rows = self._get_rows("programmes", token_b, filters=[("id", _eq(self.programme_b_id))])
        self._require(
            len(b_rows) == 1 and b_rows[0].get("title") == "Phase 3 Test B Shared",
            "B programme changed after A update attempt",
        )
        self._check("pre-sharing programme reads, updates and deletes are owner-isolated")

        owned_update = self._patch(
            "programmes",
            token_a,
            [("id", _eq(self.programme_a_id))],
            {"total_activities": 21},
            "A update own programme",
        )
        self._require(
            len(owned_update) == 1 and owned_update[0].get("total_activities") == 21,
            "owner could not update allowed programme column",
        )
        forged_owner_update = self._rest(
            "PATCH",
            "programmes",
            token_a,
            query=[("id", _eq(self.programme_a_id))],
            body={"owner_id": user_b},
            prefer="return=representation",
        )
        self._expect_denied(forged_owner_update, "programme owner reassignment")
        a_rows = self._get_rows("programmes", token_a, filters=[("id", _eq(self.programme_a_id))])
        self._require(
            len(a_rows) == 1 and a_rows[0].get("owner_id") == user_a,
            "A programme owner changed after forged update",
        )
        self._check("programme owner_id cannot be reassigned through direct update")

        low, high = sorted([user_a, user_b])
        consent_column = "user_a_consented_at" if user_a == low else "user_b_consented_at"
        direct_connection = self._rest(
            "POST",
            "learning_connections",
            token_a,
            body=[
                {
                    "user_a": low,
                    "user_b": high,
                    "requested_by": user_a,
                    consent_column: "2026-01-01T00:00:00Z",
                }
            ],
            prefer="return=representation",
        )
        self._expect_denied(direct_connection, "direct learning_connections insert")

        direct_event_id = str(uuid.uuid4())
        direct_event = completed_event(direct_event_id, self.programme_a_id)
        direct_event["user_id"] = user_a
        direct_event_insert = self._rest(
            "POST",
            "activity_events",
            token_a,
            body=[direct_event],
            prefer="return=representation",
        )
        self._expect_denied(direct_event_insert, "direct activity_events insert")
        self._expect_empty(
            self._get_rows("activity_events", token_a, filters=[("id", _eq(direct_event_id))]),
            "direct event insert stored a row",
        )
        self._check("direct connection and activity event inserts are denied")

    # ---------------------------------------------- consent, sharing, events
    def _verify_connection_and_sharing(self) -> None:
        token_a = self.tokens["A"]
        token_b = self.tokens["B"]
        user_a = self.user_ids["A"]
        user_b = self.user_ids["B"]
        pair = {user_a, user_b}

        active = self._get_rows(
            "learning_connections",
            token_a,
            filters=[("revoked_at", "is.null")],
        )
        for row in active:
            if isinstance(row, dict) and {row.get("user_a"), row.get("user_b")} == pair:
                stale_id = parse_uuid(row.get("id"), "stale connection id")
                self._rpc(
                    "revoke_connection",
                    token_a,
                    {"p_connection_id": stale_id},
                    "clear stale active test connection",
                )
        self._check("no stale active connection remains between the test users")

        connection_id = parse_uuid(
            self._rpc(
                "request_connection",
                token_a,
                {"p_partner_user_id": user_b},
                "request A->B connection",
            ),
            "request_connection result",
        )
        self.connection_id = connection_id

        rows_a = self._get_rows(
            "learning_connections", token_a, filters=[("id", _eq(connection_id))]
        )
        rows_b = self._get_rows(
            "learning_connections", token_b, filters=[("id", _eq(connection_id))]
        )
        self._require(
            len(rows_a) == 1 and len(rows_b) == 1,
            "pending connection is not visible to both members",
        )
        row = rows_a[0]
        self._require(
            isinstance(row, dict)
            and {row.get("user_a"), row.get("user_b")} == pair
            and row.get("requested_by") == user_a
            and row.get("revoked_at") is None,
            "pending connection has unexpected membership or requester",
        )
        requester_column = (
            "user_a_consented_at" if row.get("user_a") == user_a else "user_b_consented_at"
        )
        other_column = (
            "user_b_consented_at" if requester_column == "user_a_consented_at" else "user_a_consented_at"
        )
        self._require(
            row.get(requester_column) is not None and row.get(other_column) is None,
            "pending connection must record only requester consent",
        )
        self._check("explicit request creates a pending connection with only requester consent")

        own_accept = self._rest(
            "POST",
            "rpc/respond_connection",
            token_a,
            body={"p_connection_id": connection_id, "p_accept": True},
        )
        self._expect_denied(
            own_accept,
            "requester accepting own request",
            contains="cannot_respond_to_own_request",
        )
        rows_b = self._get_rows(
            "learning_connections", token_b, filters=[("id", _eq(connection_id))]
        )
        self._require(
            len(rows_b) == 1 and rows_b[0].get(other_column) is None,
            "own request acceptance attempt fabricated recipient consent",
        )
        self._check("requester cannot accept their own connection request")

        pending_share = self._rest(
            "POST",
            "rpc/set_programme_visibility",
            token_a,
            body={
                "p_programme_id": self.programme_a_id,
                "p_connection_id": connection_id,
                "p_shared": True,
            },
        )
        self._expect_denied(
            pending_share,
            "sharing before connection acceptance",
            contains="connection_not_active",
        )
        self._expect_empty(
            self._get_rows(
                "programme_visibility",
                token_a,
                filters=[
                    ("programme_id", _eq(self.programme_a_id)),
                    ("connection_id", _eq(connection_id)),
                ],
            ),
            "pending connection stored a visibility row",
        )

        pending_event_id = str(uuid.uuid4())
        pending_result = self._ingest(
            token_a,
            [completed_event(pending_event_id, self.programme_a_id)],
            "ingest while connection is pending",
        )
        self._expect_ingest(
            pending_result,
            [(pending_event_id, "not_shared")],
            "ingest while connection is pending",
        )
        self._expect_empty(
            self._get_rows("activity_events", token_a, filters=[("id", _eq(pending_event_id))]),
            "pending connection stored an event",
        )
        self._expect_empty(
            self._get_rows("programmes", token_b, filters=[("id", _eq(self.programme_a_id))]),
            "pending connection exposed A programme to B",
        )
        self._expect_empty(
            self._get_rows(
                "activity_events",
                token_b,
                filters=[("programme_id", _eq(self.programme_a_id))],
            ),
            "pending connection exposed A events to B",
        )
        self._check("pending connection blocks sharing, ingestion and partner access")

        response = self._rest(
            "POST",
            "rpc/respond_connection",
            token_b,
            body={"p_connection_id": connection_id, "p_accept": True},
        )
        self._expect_ok(response, "recipient accepts connection")
        accepted = self._get_rows(
            "learning_connections", token_a, filters=[("id", _eq(connection_id))]
        )
        self._require(
            len(accepted) == 1
            and isinstance(accepted[0], dict)
            and accepted[0].get("user_a_consented_at") is not None
            and accepted[0].get("user_b_consented_at") is not None
            and accepted[0].get("revoked_at") is None,
            "recipient acceptance did not produce mutual consent",
        )
        self._check("recipient acceptance records mutual consent")

        self._expect_empty(
            self._get_rows("programmes", token_b, filters=[("id", _eq(self.programme_a_id))]),
            "accepted connection alone exposed A programme to B",
        )
        self._expect_empty(
            self._get_rows(
                "activity_events",
                token_b,
                filters=[("programme_id", _eq(self.programme_a_id))],
            ),
            "accepted connection alone exposed A events to B",
        )
        self._check("accepted connection alone does not expose an unshared programme")

        self._rpc(
            "set_programme_visibility",
            token_a,
            {
                "p_programme_id": self.programme_a_id,
                "p_connection_id": connection_id,
                "p_shared": True,
            },
            "share A programme with B",
        )
        vis_a = self._get_rows(
            "programme_visibility",
            token_a,
            filters=[
                ("programme_id", _eq(self.programme_a_id)),
                ("connection_id", _eq(connection_id)),
            ],
        )
        vis_b = self._get_rows(
            "programme_visibility",
            token_b,
            filters=[
                ("programme_id", _eq(self.programme_a_id)),
                ("connection_id", _eq(connection_id)),
            ],
        )
        self._require(
            len(vis_a) == 1
            and vis_a[0].get("shared") is True
            and vis_a[0].get("updated_by") == user_a
            and len(vis_b) == 1
            and vis_b[0].get("shared") is True,
            "A-owned sharing row was not created/visible as expected",
        )
        b_view = self._get_rows(
            "programmes", token_b, filters=[("id", _eq(self.programme_a_id))]
        )
        self._require(
            len(b_view) == 1 and b_view[0].get("owner_id") == user_a,
            "B does not see shared A programme metadata",
        )
        self._check("owner can enable A->B sharing and partner sees metadata and visibility")

        non_owner_share = self._rest(
            "POST",
            "rpc/set_programme_visibility",
            token_b,
            body={
                "p_programme_id": self.programme_a_id,
                "p_connection_id": connection_id,
                "p_shared": False,
            },
        )
        self._expect_denied(
            non_owner_share,
            "non-owner changing A programme sharing",
            contains="programme_not_found",
        )
        direct_visibility = self._rest(
            "PATCH",
            "programme_visibility",
            token_a,
            query=[
                ("programme_id", _eq(self.programme_a_id)),
                ("connection_id", _eq(connection_id)),
            ],
            body={"shared": False},
            prefer="return=representation",
        )
        self._expect_denied(direct_visibility, "direct programme visibility update")
        self._require(
            len(
                self._get_rows(
                    "programme_visibility",
                    token_a,
                    filters=[
                        ("programme_id", _eq(self.programme_a_id)),
                        ("connection_id", _eq(connection_id)),
                    ],
                )
            )
            == 1,
            "visibility row disappeared after denied mutation",
        )
        self._check("non-owner and direct visibility mutations are denied")

        self.event_a_id = str(uuid.uuid4())
        first = self._ingest(
            token_a,
            [
                completed_event(
                    self.event_a_id,
                    self.programme_a_id,
                    title="Exercise 1",
                )
            ],
            "ingest first A event",
        )
        self._expect_ingest(first, [(self.event_a_id, "accepted")], "ingest first A event")
        self._check("valid allowlisted activity event is accepted")

        tampered = self._ingest(
            token_a,
            [
                completed_event(
                    self.event_a_id,
                    self.programme_a_id,
                    title="Tampered",
                    week=2,
                    day=2,
                    revision=99,
                    estimated_minutes=999,
                    occurred_at="2026-12-25T11:00:00Z",
                )
            ],
            "resubmit duplicate A event",
        )
        self._expect_ingest(
            tampered, [(self.event_a_id, "duplicate")], "resubmit duplicate A event"
        )
        original = self._get_rows(
            "activity_events", token_a, filters=[("id", _eq(self.event_a_id))]
        )
        self._require(
            len(original) == 1
            and original[0].get("revision") == 1
            and original[0].get("estimated_minutes") == 30
            and isinstance(original[0].get("summary"), dict)
            and original[0]["summary"].get("title") == "Exercise 1",
            "duplicate event overwrote the original row",
        )
        self._check("duplicate event ID is idempotent and leaves original row unchanged")

        attempt_ref = str(uuid.uuid4())
        self.quiz_a_id = str(uuid.uuid4())
        quiz_accepted = self._ingest(
            token_a,
            [quiz_event(self.quiz_a_id, self.programme_a_id, attempt_ref)],
            "ingest quiz event",
        )
        self._expect_ingest(
            quiz_accepted, [(self.quiz_a_id, "accepted")], "ingest quiz event"
        )
        quiz_same_id = self._ingest(
            token_a,
            [quiz_event(self.quiz_a_id, self.programme_a_id, attempt_ref)],
            "resubmit quiz event id",
        )
        self._expect_ingest(
            quiz_same_id, [(self.quiz_a_id, "duplicate")], "resubmit quiz event id"
        )
        fresh_quiz_event_id = str(uuid.uuid4())
        quiz_same_attempt = self._ingest(
            token_a,
            [quiz_event(fresh_quiz_event_id, self.programme_a_id, attempt_ref)],
            "resubmit quiz attempt_ref",
        )
        self._expect_ingest(
            quiz_same_attempt,
            [(fresh_quiz_event_id, "duplicate")],
            "resubmit quiz attempt_ref",
        )
        quiz_rows = self._get_rows(
            "activity_events", token_a, filters=[("programme_id", _eq(self.programme_a_id))]
        )
        self._require(
            len(quiz_rows) == 2
            and any(
                row.get("id") == self.quiz_a_id
                and row.get("attempt_ref") == attempt_ref
                and isinstance(row.get("summary"), dict)
                and row["summary"].get("attempt_ref") == attempt_ref
                for row in quiz_rows
                if isinstance(row, dict)
            ),
            "quiz attempt deduplication did not store exactly one event",
        )
        self._check("quiz attempts are deduplicated by event ID and attempt_ref")

        bad_notes_id = str(uuid.uuid4())
        bad_answers_id = str(uuid.uuid4())
        bad_user_id_id = str(uuid.uuid4())
        bad_attempt_ref = str(uuid.uuid4())
        bad_events = [
            completed_event(
                bad_notes_id,
                self.programme_a_id,
                extra_summary={"notes": "private notes must not be stored"},
            ),
            quiz_event(
                bad_answers_id,
                self.programme_a_id,
                bad_attempt_ref,
                extra_summary={"answers": {"q1": "secret answer"}},
            ),
            completed_event(
                bad_user_id_id,
                self.programme_a_id,
                extra_top={"user_id": user_b},
            ),
        ]
        rejected = self._ingest(token_a, bad_events, "reject sensitive event fields")
        self._expect_ingest(
            rejected,
            [
                (bad_notes_id, "invalid"),
                (bad_answers_id, "invalid"),
                (bad_user_id_id, "invalid"),
            ],
            "reject sensitive event fields",
        )
        for bad_id in (bad_notes_id, bad_answers_id, bad_user_id_id):
            self._expect_empty(
                self._get_rows("activity_events", token_a, filters=[("id", _eq(bad_id))]),
                "sensitive/forged event was stored",
            )
        self._require(
            len(
                self._get_rows(
                    "activity_events",
                    token_a,
                    filters=[("programme_id", _eq(self.programme_a_id))],
                )
            )
            == 2,
            "rejected payloads changed A event count",
        )
        self._check("notes, quiz answers and client-supplied user_id are rejected")

        not_owner_event_id = str(uuid.uuid4())
        not_owner = self._ingest(
            token_a,
            [completed_event(not_owner_event_id, self.programme_b_id)],
            "A ingesting into B programme",
        )
        self._expect_ingest(
            not_owner, [(not_owner_event_id, "not_owner")], "A ingesting into B programme"
        )
        self._expect_empty(
            self._get_rows("activity_events", token_b, filters=[("id", _eq(not_owner_event_id))]),
            "A forged event into B programme was stored",
        )
        self._check("A cannot ingest events into a B-owned programme")

        shared_events = self._get_rows(
            "activity_events",
            token_b,
            filters=[("programme_id", _eq(self.programme_a_id))],
        )
        self._require(
            len(shared_events) == 2
            and {row.get("id") for row in shared_events} == {self.event_a_id, self.quiz_a_id}
            and all(row.get("user_id") == user_a for row in shared_events),
            "B shared event read did not return exactly A allowed events",
        )
        for row in shared_events:
            summary = row.get("summary")
            self._require(
                isinstance(summary, dict)
                and "notes" not in summary
                and "answers" not in summary
                and "user_id" not in summary,
                "B shared event read exposed disallowed summary keys",
            )
        self._expect_empty(
            self._get_rows("profiles", token_b, filters=[("user_id", _eq(user_a))]),
            "sharing exposed A private profile to B",
        )
        self._check("partner reads shared programme metadata, visibility and allowlisted events only")

        self._expect_empty(
            self._get_rows("programmes", token_a, filters=[("id", _eq(self.programme_b_id))]),
            "A sees unshared B programme",
        )
        self._expect_empty(
            self._get_rows(
                "programme_visibility",
                token_a,
                filters=[
                    ("programme_id", _eq(self.programme_b_id)),
                    ("connection_id", _eq(connection_id)),
                ],
            ),
            "A sees visibility for unshared B programme",
        )
        unshared_b_event_id = str(uuid.uuid4())
        unshared_b_result = self._ingest(
            token_b,
            [completed_event(unshared_b_event_id, self.programme_b_id)],
            "B ingest before sharing",
        )
        self._expect_ingest(
            unshared_b_result,
            [(unshared_b_event_id, "not_shared")],
            "B ingest before sharing",
        )
        self._expect_empty(
            self._get_rows(
                "activity_events", token_b, filters=[("id", _eq(unshared_b_event_id))]
            ),
            "unshared B event was stored",
        )
        self._check("B cannot expose or ingest its unshared programme before enabling sharing")

        self._rpc(
            "set_programme_visibility",
            token_b,
            {
                "p_programme_id": self.programme_b_id,
                "p_connection_id": connection_id,
                "p_shared": True,
            },
            "share B programme with A",
        )
        b_vis_owner = self._get_rows(
            "programme_visibility",
            token_b,
            filters=[
                ("programme_id", _eq(self.programme_b_id)),
                ("connection_id", _eq(connection_id)),
            ],
        )
        b_vis_partner = self._get_rows(
            "programme_visibility",
            token_a,
            filters=[
                ("programme_id", _eq(self.programme_b_id)),
                ("connection_id", _eq(connection_id)),
            ],
        )
        self._require(
            len(b_vis_owner) == 1
            and b_vis_owner[0].get("shared") is True
            and b_vis_owner[0].get("updated_by") == user_b
            and len(b_vis_partner) == 1
            and b_vis_partner[0].get("shared") is True,
            "B->A visibility row was not created/visible as expected",
        )
        a_view_b = self._get_rows(
            "programmes", token_a, filters=[("id", _eq(self.programme_b_id))]
        )
        self._require(
            len(a_view_b) == 1 and a_view_b[0].get("owner_id") == user_b,
            "A cannot see shared B programme metadata",
        )
        self._check("B->A sharing is enabled independently of A->B sharing")

        self.event_b_id = str(uuid.uuid4())
        b_event_result = self._ingest(
            token_b,
            [
                completed_event(
                    self.event_b_id,
                    self.programme_b_id,
                    title="B Exercise",
                )
            ],
            "ingest B shared event",
        )
        self._expect_ingest(
            b_event_result, [(self.event_b_id, "accepted")], "ingest B shared event"
        )
        a_reads_b = self._get_rows(
            "activity_events",
            token_a,
            filters=[("programme_id", _eq(self.programme_b_id))],
        )
        self._require(
            len(a_reads_b) == 1
            and a_reads_b[0].get("id") == self.event_b_id
            and a_reads_b[0].get("user_id") == user_b,
            "A shared read of B events is incorrect",
        )
        self._check("A can read B shared programme events")

        collision = self._ingest(
            token_b,
            [
                completed_event(
                    self.event_a_id,
                    self.programme_b_id,
                    title="Collision",
                    revision=7,
                    occurred_at="2026-12-25T10:30:00Z",
                )
            ],
            "B reusing A event ID",
        )
        self._expect_ingest(
            collision,
            [(self.event_a_id, "conflict")],
            "B reusing A event ID",
        )
        original = self._get_rows(
            "activity_events", token_a, filters=[("id", _eq(self.event_a_id))]
        )
        self._require(
            len(original) == 1
            and original[0].get("user_id") == user_a
            and original[0].get("revision") == 1
            and isinstance(original[0].get("summary"), dict)
            and original[0]["summary"].get("title") == "Exercise 1",
            "foreign event ID collision changed the original event",
        )
        self._check("foreign event ID collision is rejected without overwriting original")

        self._rpc(
            "set_programme_visibility",
            token_b,
            {
                "p_programme_id": self.programme_b_id,
                "p_connection_id": connection_id,
                "p_shared": False,
            },
            "unshare B programme",
        )
        b_vis_owner = self._get_rows(
            "programme_visibility",
            token_b,
            filters=[
                ("programme_id", _eq(self.programme_b_id)),
                ("connection_id", _eq(connection_id)),
            ],
        )
        self._require(
            len(b_vis_owner) == 1 and b_vis_owner[0].get("shared") is False,
            "owner cannot see its own disabled B visibility row",
        )
        self._expect_empty(
            self._get_rows("programmes", token_a, filters=[("id", _eq(self.programme_b_id))]),
            "unshared B programme still visible to A",
        )
        self._expect_empty(
            self._get_rows(
                "programme_visibility",
                token_a,
                filters=[
                    ("programme_id", _eq(self.programme_b_id)),
                    ("connection_id", _eq(connection_id)),
                ],
            ),
            "unshared B visibility row still visible to A",
        )
        self._expect_empty(
            self._get_rows(
                "activity_events",
                token_a,
                filters=[("programme_id", _eq(self.programme_b_id))],
            ),
            "unshared B events still visible to A",
        )
        self._check("unsharing B programme hides metadata, visibility and events from A")

        b_own_events = self._get_rows(
            "activity_events",
            token_b,
            filters=[("programme_id", _eq(self.programme_b_id))],
        )
        self._require(
            len(b_own_events) == 1 and b_own_events[0].get("id") == self.event_b_id,
            "B owner lost own event history after unsharing",
        )
        blocked_b_id = str(uuid.uuid4())
        blocked_b_result = self._ingest(
            token_b,
            [completed_event(blocked_b_id, self.programme_b_id)],
            "B ingest after unsharing",
        )
        self._expect_ingest(
            blocked_b_result,
            [(blocked_b_id, "not_shared")],
            "B ingest after unsharing",
        )
        self._expect_empty(
            self._get_rows("activity_events", token_b, filters=[("id", _eq(blocked_b_id))]),
            "ingestion succeeded for unshared B programme",
        )
        self._check("unshared B programme blocks new ingestion and keeps owner history")

        a_share_still = self._get_rows(
            "programme_visibility",
            token_a,
            filters=[
                ("programme_id", _eq(self.programme_a_id)),
                ("connection_id", _eq(connection_id)),
            ],
        )
        b_still_sees_a = self._get_rows(
            "programmes", token_b, filters=[("id", _eq(self.programme_a_id))]
        )
        b_still_reads_a = self._get_rows(
            "activity_events",
            token_b,
            filters=[("programme_id", _eq(self.programme_a_id))],
        )
        self._require(
            len(a_share_still) == 1
            and a_share_still[0].get("shared") is True
            and len(b_still_sees_a) == 1
            and len(b_still_reads_a) == 2,
            "A->B sharing was affected by disabling B->A sharing",
        )
        self._check("A->B sharing remains active after B->A sharing is disabled")

    def _verify_revocation_and_new_request(self) -> None:
        token_a = self.tokens["A"]
        token_b = self.tokens["B"]
        user_a = self.user_ids["A"]
        user_b = self.user_ids["B"]
        pair = {user_a, user_b}
        connection_id = self.connection_id

        revoke = self._rest(
            "POST",
            "rpc/revoke_connection",
            token_b,
            body={"p_connection_id": connection_id},
        )
        self._expect_ok(revoke, "revoke connection")
        revoked_rows = self._get_rows(
            "learning_connections", token_a, filters=[("id", _eq(connection_id))]
        )
        self._require(
            len(revoked_rows) == 1
            and revoked_rows[0].get("revoked_at") is not None
            and revoked_rows[0].get("revoked_by") == user_b,
            "connection row was not marked revoked by the acting member",
        )
        self._check("either member can revoke an active connection")

        a_stale_share = self._get_rows(
            "programme_visibility",
            token_a,
            filters=[
                ("programme_id", _eq(self.programme_a_id)),
                ("connection_id", _eq(connection_id)),
            ],
        )
        self._require(
            len(a_stale_share) == 1 and a_stale_share[0].get("shared") is True,
            "owner lost its own sharing preference on revocation",
        )
        self._expect_empty(
            self._get_rows("programmes", token_b, filters=[("id", _eq(self.programme_a_id))]),
            "revoked partner still reads shared programme metadata",
        )
        self._expect_empty(
            self._get_rows(
                "programme_visibility",
                token_b,
                filters=[
                    ("programme_id", _eq(self.programme_a_id)),
                    ("connection_id", _eq(connection_id)),
                ],
            ),
            "revoked partner still reads sharing visibility row",
        )
        self._expect_empty(
            self._get_rows(
                "activity_events",
                token_b,
                filters=[("programme_id", _eq(self.programme_a_id))],
            ),
            "revoked partner still reads shared events",
        )
        self._check("revocation hides shared metadata, visibility and events despite shared=true")

        revoked_event_id = str(uuid.uuid4())
        blocked = self._ingest(
            token_a,
            [completed_event(revoked_event_id, self.programme_a_id)],
            "ingest queued event after revocation",
        )
        self._expect_ingest(
            blocked,
            [(revoked_event_id, "not_shared")],
            "ingest queued event after revocation",
        )
        self._expect_empty(
            self._get_rows("activity_events", token_a, filters=[("id", _eq(revoked_event_id))]),
            "queued event was stored after connection revocation",
        )
        self._check("revoked connection blocks ingestion of queued events")

        revoke_again = self._rest(
            "POST",
            "rpc/revoke_connection",
            token_b,
            body={"p_connection_id": connection_id},
        )
        self._expect_denied(
            revoke_again, "revoking an inactive connection", contains="connection_inactive"
        )
        unshare_after_revoke = self._rest(
            "POST",
            "rpc/set_programme_visibility",
            token_a,
            body={
                "p_programme_id": self.programme_a_id,
                "p_connection_id": connection_id,
                "p_shared": False,
            },
        )
        self._expect_denied(
            unshare_after_revoke,
            "changing sharing on a revoked connection",
            contains="connection_not_active",
        )
        self._check("revoked connection cannot be used or revoked again")

        a_prog = self._get_rows(
            "programmes", token_a, filters=[("id", _eq(self.programme_a_id))]
        )
        a_events = self._get_rows(
            "activity_events",
            token_a,
            filters=[("programme_id", _eq(self.programme_a_id))],
        )
        b_prog = self._get_rows(
            "programmes", token_b, filters=[("id", _eq(self.programme_b_id))]
        )
        b_events = self._get_rows(
            "activity_events",
            token_b,
            filters=[("programme_id", _eq(self.programme_b_id))],
        )
        self._require(
            len(a_prog) == 1
            and len(a_events) == 2
            and {row.get("id") for row in a_events} == {self.event_a_id, self.quiz_a_id}
            and len(b_prog) == 1
            and len(b_events) == 1
            and b_events[0].get("id") == self.event_b_id,
            "owners lost their own programme metadata or history after revocation",
        )
        self._check("owners retain own programme metadata and history after revocation")

        new_connection_id = parse_uuid(
            self._rpc(
                "request_connection",
                token_a,
                {"p_partner_user_id": user_b},
                "new request after revocation",
            ),
            "new request result",
        )
        self._require(
            new_connection_id != connection_id,
            "request after revocation reused the revoked connection id",
        )
        new_rows = self._get_rows(
            "learning_connections", token_a, filters=[("id", _eq(new_connection_id))]
        )
        self._require(
            len(new_rows) == 1
            and isinstance(new_rows[0], dict)
            and new_rows[0].get("requested_by") == user_a
            and new_rows[0].get("revoked_at") is None
            and {new_rows[0].get("user_a"), new_rows[0].get("user_b")} == pair,
            "new connection request after revocation is not pending",
        )
        new_row = new_rows[0]
        new_requester_col = (
            "user_a_consented_at"
            if new_row.get("user_a") == user_a
            else "user_b_consented_at"
        )
        new_other_col = (
            "user_b_consented_at"
            if new_requester_col == "user_a_consented_at"
            else "user_a_consented_at"
        )
        self._require(
            new_row.get(new_requester_col) is not None and new_row.get(new_other_col) is None,
            "new request after revocation fabricated recipient consent",
        )
        decline = self._rest(
            "POST",
            "rpc/respond_connection",
            token_b,
            body={"p_connection_id": new_connection_id, "p_accept": False},
        )
        self._expect_ok(decline, "recipient declines new request")
        declined_rows = self._get_rows(
            "learning_connections", token_b, filters=[("id", _eq(new_connection_id))]
        )
        self._require(
            len(declined_rows) == 1
            and declined_rows[0].get("revoked_at") is not None
            and declined_rows[0].get("revoked_by") == user_b,
            "declining a request did not revoke the new connection row",
        )
        active_after = self._get_rows(
            "learning_connections",
            token_a,
            filters=[("revoked_at", "is.null")],
        )
        self._require(
            not any(
                isinstance(row, dict) and {row.get("user_a"), row.get("user_b")} == pair
                for row in active_after
            ),
            "active connection still exists after decline",
        )
        self._check("new request after revocation is fresh and recipient decline revokes it")

        share_declined = self._rest(
            "POST",
            "rpc/set_programme_visibility",
            token_a,
            body={
                "p_programme_id": self.programme_a_id,
                "p_connection_id": new_connection_id,
                "p_shared": True,
            },
        )
        self._expect_denied(
            share_declined,
            "sharing on declined connection",
            contains="connection_not_active",
        )
        self._check("declined connection cannot be used for sharing")

    def _verify_anon_denied(self) -> None:
        table_read = self._rest("GET", "profiles", None, query=[("select", "*")])
        self._expect_denied(table_read, "anonymous profiles read")
        ingest_rpc = self._rest(
            "POST", "rpc/ingest_activity_events", None, body={"p_events": []}
        )
        self._expect_denied(ingest_rpc, "anonymous ingest RPC")
        connection_rpc = self._rest(
            "POST",
            "rpc/request_connection",
            None,
            body={"p_partner_user_id": self.user_ids["B"]},
        )
        self._expect_denied(connection_rpc, "anonymous connection RPC")
        self._check("publishable key without a user JWT cannot read tables or execute RPCs")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Verify the Phase 3 Supabase RLS/RPC foundation for two manually "
            "provisioned test users using only the publishable key."
        ),
        epilog=(
            "Required environment: SUPABASE_URL, SUPABASE_ANON_KEY, "
            "PHASE3_TEST_USER_A_EMAIL, PHASE3_TEST_USER_A_PASSWORD, "
            "PHASE3_TEST_USER_B_EMAIL, PHASE3_TEST_USER_B_PASSWORD. "
            "SUPABASE_URL and SUPABASE_ANON_KEY are read from the repository "
            ".env when present."
        ),
    )
    parser.add_argument(
        "--confirm-remote-test",
        action="store_true",
        help="confirm that the configured project and two test users are safe to test",
    )
    parser.add_argument(
        "--keep-test-data",
        action="store_true",
        help="do not delete test programmes or revoke test connections on exit",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=30.0,
        help="per-request timeout in seconds (default: 30)",
    )
    parser.add_argument(
        "--env-file",
        type=Path,
        default=None,
        help="optional env file path (default: repository .env when present)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.confirm_remote_test:
        print(
            "Refusing to contact a remote project without --confirm-remote-test. "
            "Run with --help for required environment variables.",
            file=sys.stderr,
        )
        return 2
    try:
        config = load_config(args.env_file, args.timeout)
    except ConfigError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    host = urllib.parse.urlsplit(config.base_url).netloc
    print(f"Target: {host}", flush=True)
    verifier = RemoteVerifier(config, keep_test_data=args.keep_test_data)
    try:
        checks = verifier.run()
    except VerificationError as exc:
        print(f"\nFAIL  {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return 130
    except Exception as exc:  # noqa: BLE001 - avoid dumping request credentials/tokens
        print(f"\nERROR  unexpected {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    if args.keep_test_data:
        print(
            "NOTE  --keep-test-data was set: test programmes and any active "
            "test connection were not removed."
        )
    print(f"\nPhase 3 remote verification passed ({checks} checks).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
