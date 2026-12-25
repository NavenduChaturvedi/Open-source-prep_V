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

    # === FLOWS ===



