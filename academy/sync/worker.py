"""Outbound asynchronous sync worker for explicitly shared programmes.

The worker only uploads allowlisted outbox event summaries for programmes
marked ``shared = 1`` locally, and additionally asks the deployed server-side
RPC/RLS checks to confirm an active mutually consented connection and
visibility before ingestion.  It never deletes local outbox rows and marks an
event synced only after the server acknowledges its exact event ID.
"""

from __future__ import annotations

import random
import sqlite3
import threading
import time
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Sequence

from flask import Flask

from .. import db, outbox
from ..account import AccountError
from ..auth_client import AuthProtocolError
from ..ids import uuid7
from .client import (
    SyncApiClient,
    SyncPermissionError,
    build_event_envelope,
)

SYNC_STATE_LAST_SYNC_AT = "last_sync_at"
SYNC_STATE_LAST_ERROR_CODE = "last_sync_error_code"
SYNC_STATE_LAST_ERROR_MESSAGE = "last_sync_error_message"

DEFAULT_BATCH_SIZE = 50
DEFAULT_LEASE_SECONDS = 120.0
DEFAULT_BACKOFF_BASE_SECONDS = 5.0
DEFAULT_BACKOFF_CAP_SECONDS = 3600.0
DEFAULT_BLOCKED_RETRY_SECONDS = 60.0
DEFAULT_POLL_SECONDS = 15.0

NOT_SHARED_MESSAGE = (
    "No active shared learning connection is available for this programme. "
    "Pending events stay on this device until sharing is restored."
)
INCOMPLETE_ACK_MESSAGE = (
    "The cloud sync service returned an incomplete acknowledgement. "
    "Pending events were kept for a later retry."
)
WORKER_ERROR_MESSAGE = (
    "The background sync worker could not complete a sync pass. "
    "Local learning is unaffected and pending events were kept."
)

_TRANSIENT_CODES = {
    "auth_network_error",
    "auth_service_unavailable",
    "auth_rate_limited",
    "sync_request_failed",
    "sync_unavailable",
    "sync_protocol_error",
    "auth_protocol_error",
    "credential_storage_unavailable",
    "auth_not_configured",
    "session_storage_unavailable",
}
_AUTH_CODES = {"sign_in_required", "not_signed_in"}
_PERMISSION_CODES = {"cloud_permission_denied", "sync_permission_denied"}
_OFFLINE_CODES = {
    "auth_network_error",
    "auth_service_unavailable",
    "auth_rate_limited",
}


def _iso_from_ts(ts: float) -> str:
    """Return a consistent UTC timestamp string (lexicographically sortable)."""
    return (
        datetime.fromtimestamp(float(ts), tz=timezone.utc)
        .strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    )


def _parse_timestamp(value: Any) -> float | None:
    if not isinstance(value, str) or not value.strip():
        return None
    raw = value.strip()
    if raw.endswith("Z"):
        raw = raw[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(raw)
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.timestamp()


def _classify_account_error(error: BaseException) -> str:
    code = str(getattr(error, "code", "") or "")
    if code in _AUTH_CODES:
        return "auth"
    if code in _PERMISSION_CODES:
        return "permission"
    if code in _TRANSIENT_CODES:
        return "transient"
    if isinstance(error, AccountError):
        if 400 <= error.status_code < 500 and error.status_code not in {408, 425, 429}:
            return "permission" if error.status_code in {401, 403} else "rejected"
        if error.status_code == 429 or error.status_code >= 500:
            return "transient"
    return "transient"


def _safe_error_message(error: BaseException) -> str:
    if isinstance(error, AccountError):
        return error.message
    message = str(error)
    if message and len(message) <= 240:
        return message
    return "The cloud sync request could not be completed."


class SyncService:
    """Single-worker outbound sync service with short SQLite transactions."""

    def __init__(self, app: Flask) -> None:
        self.app = app
        testing = bool(app.config.get("TESTING"))
        self.enabled = bool(
            app.config.get("SYNC_ENABLED", not testing)
        )
        self.background = bool(
            app.config.get(
                "SYNC_BACKGROUND",
                self.enabled and not testing,
            )
        )
        self._clock: Callable[[], float] = (
            app.config.get("SYNC_CLOCK") or time.time
        )
        self._random: Callable[[], float] = (
            app.config.get("SYNC_RANDOM") or random.random
        )
        self.batch_size = max(
            1, min(int(app.config.get("SYNC_BATCH_SIZE", DEFAULT_BATCH_SIZE)), 200)
        )
        self.lease_seconds = max(
            1.0,
            float(
                app.config.get(
                    "SYNC_LEASE_SECONDS", DEFAULT_LEASE_SECONDS
                )
            ),
        )
        self.backoff_base = max(
            0.1,
            float(
                app.config.get(
                    "SYNC_BACKOFF_BASE_SECONDS",
                    DEFAULT_BACKOFF_BASE_SECONDS,
                )
            ),
        )
        self.backoff_cap = max(
            self.backoff_base,
            float(
                app.config.get(
                    "SYNC_BACKOFF_CAP_SECONDS",
                    DEFAULT_BACKOFF_CAP_SECONDS,
                )
            ),
        )
        self.blocked_retry_seconds = max(
            0.1,
            float(
                app.config.get(
                    "SYNC_BLOCKED_RETRY_SECONDS",
                    DEFAULT_BLOCKED_RETRY_SECONDS,
                )
            ),
        )
        self.jitter_enabled = bool(app.config.get("SYNC_JITTER", True))
        self.poll_seconds = max(
            0.05,
            float(
                app.config.get(
                    "SYNC_POLL_SECONDS", DEFAULT_POLL_SECONDS
                )
            ),
        )
        self._pass_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._running = False
        self._pending_manual = False
        self._wake_event = threading.Event()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    # --------------------------------------------------------------- lifecycle
    def start(self) -> None:
        if not self.enabled or not self.background:
            return
        with self._state_lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._thread_main,
                name="academy-sync",
                daemon=True,
            )
            self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._wake_event.set()
        thread = self._thread
        if (
            thread is not None
            and thread.is_alive()
            and thread is not threading.current_thread()
        ):
            thread.join(timeout=2.0)

    def wake(self, *, manual: bool = False) -> bool:
        if not self.enabled:
            return False
        with self._state_lock:
            if manual:
                self._pending_manual = True
        self._wake_event.set()
        return True

    def request_manual_sync(self) -> dict[str, Any]:
        """Wake the background worker, or run one pass inline when no thread."""
        if not self.enabled:
            return {"accepted": False, "mode": "disabled", "result": None}
        thread = self._thread
        if thread is not None and thread.is_alive():
            self.wake(manual=True)
            return {"accepted": True, "mode": "queued", "result": None}
        result = self.run_once(manual=True)
        return {"accepted": True, "mode": "inline", "result": result}

    def _thread_main(self) -> None:
        # Startup trigger: sync pending events once the app is initialized.
        self._wake_event.set()
        while not self._stop_event.is_set():
            triggered = self._wake_event.wait(timeout=self._wait_timeout())
            if self._stop_event.is_set():
                break
            with self._state_lock:
                if triggered:
                    self._wake_event.clear()
                manual = self._pending_manual
                self._pending_manual = False
            try:
                self.run_once(manual=manual)
            except Exception:
                try:
                    self._record_error(
                        "sync_worker_error", WORKER_ERROR_MESSAGE
                    )
                except Exception:
                    pass

    def _wait_timeout(self) -> float:
        timeout = self.poll_seconds
        try:
            bound = self._bound_user_id()
            if not bound:
                return timeout
            connection = self._connect()
            try:
                row = connection.execute(
                    """
                    SELECT MIN(e.next_attempt_at) AS next_attempt
                    FROM outbox_events e
                    JOIN programmes p ON p.id = e.programme_id
                    WHERE p.shared = 1
                      AND e.status IN ('pending', 'blocked')
                      AND e.next_attempt_at IS NOT NULL
                    """
                ).fetchone()
            finally:
                connection.close()
            due = _parse_timestamp(row["next_attempt"] if row else None)
            if due is not None:
                timeout = min(timeout, max(0.2, due - self._now()))
        except Exception:
            pass
        return max(0.05, timeout)

    # ----------------------------------------------------------------- helpers
    def _now(self) -> float:
        return float(self._clock())

    def _now_iso(self) -> str:
        return _iso_from_ts(self._now())

    def _connect(self) -> sqlite3.Connection:
        return db.connect(self.app.config["DATABASE"])

    @staticmethod
    def _sync_get(connection: sqlite3.Connection, key: str) -> str | None:
        row = connection.execute(
            "SELECT value FROM sync_state WHERE key = ?", (key,)
        ).fetchone()
        return str(row["value"]) if row is not None else None

    @staticmethod
    def _sync_set(
        connection: sqlite3.Connection, key: str, value: str
    ) -> None:
        connection.execute(
            "INSERT INTO sync_state (key, value) VALUES (?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
            (key, value),
        )

    @staticmethod
    def _sync_delete_many(
        connection: sqlite3.Connection, keys: Sequence[str]
    ) -> None:
        connection.executemany(
            "DELETE FROM sync_state WHERE key = ?",
            [(key,) for key in keys],
        )

    def _bound_user_id(self) -> str | None:
        connection = self._connect()
        try:
            return self._sync_get(connection, "cloud_user_id")
        finally:
            connection.close()

    def _record_error(self, code: str, message: str) -> None:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            self._sync_set(connection, SYNC_STATE_LAST_ERROR_CODE, code)
            self._sync_set(connection, SYNC_STATE_LAST_ERROR_MESSAGE, message)
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _clear_error(self) -> None:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            self._sync_delete_many(
                connection,
                (
                    SYNC_STATE_LAST_ERROR_CODE,
                    SYNC_STATE_LAST_ERROR_MESSAGE,
                ),
            )
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    # ------------------------------------------------------------- transaction
    def _reset_due_for_manual(self) -> None:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """
                UPDATE outbox_events
                SET next_attempt_at = NULL
                WHERE status IN ('pending', 'blocked')
                  AND next_attempt_at IS NOT NULL
                  AND programme_id IN (
                      SELECT id FROM programmes WHERE shared = 1
                  )
                """
            )
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _claim_batch(self) -> list[dict[str, Any]]:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            now = self._now()
            now_iso = _iso_from_ts(now)
            rows = connection.execute(
                """
                SELECT e.seq, e.id, e.programme_id, e.event_type,
                       e.activity_ref, e.activity_type, e.revision,
                       e.estimated_minutes, e.occurred_at, e.summary_json,
                       e.attempt_ref, e.status, e.attempt_count,
                       e.next_attempt_at,
                       p.title AS programme_title,
                       p.total_days AS programme_total_days,
                       p.total_activities AS programme_total_activities,
                       p.cloud_programme_id, p.shared AS programme_shared
                FROM outbox_events e
                JOIN programmes p ON p.id = e.programme_id
                WHERE p.shared = 1
                  AND e.status IN ('pending', 'blocked')
                  AND (
                      e.next_attempt_at IS NULL
                      OR e.next_attempt_at <= ?
                  )
                ORDER BY e.seq ASC
                LIMIT ?
                """,
                (now_iso, self.batch_size),
            ).fetchall()
            if not rows:
                connection.commit()
                return []
            lease_until = _iso_from_ts(now + self.lease_seconds)
            ids = [row["id"] for row in rows]
            placeholders = ",".join("?" for _ in ids)
            connection.execute(
                f"UPDATE outbox_events SET next_attempt_at = ? "
                f"WHERE id IN ({placeholders}) "
                "AND status IN ('pending', 'blocked')",
                [lease_until, *ids],
            )
            connection.commit()
            return [dict(row) for row in rows]
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _load_programme_local(
        self, programme_id: str
    ) -> dict[str, Any] | None:
        connection = self._connect()
        try:
            row = connection.execute(
                """
                SELECT id, title, total_days, total_activities,
                       cloud_programme_id, shared
                FROM programmes WHERE id = ?
                """,
                (programme_id,),
            ).fetchone()
        finally:
            connection.close()
        return dict(row) if row is not None else None

    def _is_programme_locally_shared(self, programme_id: str) -> bool:
        connection = self._connect()
        try:
            row = connection.execute(
                "SELECT shared FROM programmes WHERE id = ?",
                (programme_id,),
            ).fetchone()
            return row is not None and int(row["shared"]) == 1
        finally:
            connection.close()

    def _allocate_cloud_programme_id(
        self, programme_id: str
    ) -> str | None:
        candidate = uuid7()
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT cloud_programme_id FROM programmes WHERE id = ?",
                (programme_id,),
            ).fetchone()
            if row is None:
                connection.commit()
                return None
            existing = row["cloud_programme_id"]
            if isinstance(existing, str) and existing:
                connection.commit()
                return existing
            connection.execute(
                "UPDATE programmes SET cloud_programme_id = ? "
                "WHERE id = ? AND cloud_programme_id IS NULL",
                (candidate, programme_id),
            )
            connection.commit()
            return candidate
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _persist_cloud_programme_id(
        self, programme_id: str, cloud_programme_id: str
    ) -> None:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                "SELECT cloud_programme_id FROM programmes WHERE id = ?",
                (programme_id,),
            ).fetchone()
            if row is not None and row["cloud_programme_id"] != cloud_programme_id:
                try:
                    connection.execute(
                        "UPDATE programmes SET cloud_programme_id = ? "
                        "WHERE id = ?",
                        (cloud_programme_id, programme_id),
                    )
                except sqlite3.IntegrityError:
                    pass
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    # ---------------------------------------------------------- receipt updates
    def _mark_rows_synced(self, rows: Sequence[Mapping[str, Any]]) -> None:
        if not rows:
            return
        now_iso = self._now_iso()
        updates = [(now_iso, row["id"]) for row in rows]
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.executemany(
                """
                UPDATE outbox_events
                SET status = 'synced', acked_at = ?, next_attempt_at = NULL,
                    last_error = NULL, attempt_count = attempt_count + 1
                WHERE id = ? AND status <> 'synced'
                """,
                updates,
            )
            self._sync_set(connection, SYNC_STATE_LAST_SYNC_AT, now_iso)
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _mark_rows_blocked(
        self, rows: Sequence[Mapping[str, Any]], *, error_code: str
    ) -> None:
        if not rows:
            return
        retry_at = _iso_from_ts(self._now() + self.blocked_retry_seconds)
        updates = [(retry_at, error_code, row["id"]) for row in rows]
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.executemany(
                """
                UPDATE outbox_events
                SET status = 'blocked', next_attempt_at = ?, last_error = ?,
                    attempt_count = attempt_count + 1, acked_at = NULL
                WHERE id = ? AND status <> 'synced'
                """,
                updates,
            )
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _mark_rows_failed(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        error_code: str,
    ) -> None:
        if not rows:
            return
        updates = [(error_code, row["id"]) for row in rows]
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.executemany(
                """
                UPDATE outbox_events
                SET status = 'failed', next_attempt_at = NULL,
                    last_error = ?, attempt_count = attempt_count + 1,
                    acked_at = NULL
                WHERE id = ? AND status <> 'synced'
                """,
                updates,
            )
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _compute_backoff(
        self, attempt_number: int, *, retry_after: float | None = None
    ) -> float:
        if retry_after is not None:
            try:
                value = float(retry_after)
            except (TypeError, ValueError):
                value = self.backoff_base
            return min(max(value, 0.5), 86400.0)
        exponent = max(0, min(int(attempt_number) - 1, 20))
        delay = min(self.backoff_cap, self.backoff_base * (2 ** exponent))
        if self.jitter_enabled:
            delay += self._random() * delay * 0.2
        return min(delay, self.backoff_cap * 1.2)

    def _mark_rows_retry(
        self,
        rows: Sequence[Mapping[str, Any]],
        *,
        error_code: str,
        retry_after: float | None = None,
    ) -> None:
        if not rows:
            return
        now = self._now()
        updates = []
        for row in rows:
            attempt_number = int(row["attempt_count"]) + 1
            delay = self._compute_backoff(
                attempt_number, retry_after=retry_after
            )
            retry_at = _iso_from_ts(now + delay)
            updates.append((retry_at, error_code, row["id"]))
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.executemany(
                """
                UPDATE outbox_events
                SET status = CASE
                        WHEN status = 'blocked' THEN 'blocked'
                        ELSE 'pending'
                    END,
                    next_attempt_at = ?, last_error = ?,
                    attempt_count = attempt_count + 1, acked_at = NULL
                WHERE id = ? AND status <> 'synced'
                """,
                updates,
            )
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    def _release_rows(self, rows: Sequence[Mapping[str, Any]]) -> None:
        if not rows:
            return
        updates = [(row["id"],) for row in rows]
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            connection.executemany(
                """
                UPDATE outbox_events
                SET next_attempt_at = NULL
                WHERE id = ? AND status IN ('pending', 'blocked')
                """,
                updates,
            )
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.close()

    # ------------------------------------------------------------------ cycle
    def _handle_account_failure(
        self,
        rows: Sequence[Mapping[str, Any]],
        error: BaseException,
        finalized: set[str],
    ) -> tuple[dict[str, Any], bool]:
        classification = _classify_account_error(error)
        code = str(getattr(error, "code", "") or "sync_error")
        message = _safe_error_message(error)
        retry_after = getattr(error, "retry_after", None)
        if classification == "rejected":
            self._mark_rows_failed(rows, error_code=code)
            finalized.update(str(row["id"]) for row in rows)
            return (
                {
                    "code": code,
                    "message": message,
                    "retry_after": retry_after,
                },
                True,
            )
        if classification == "permission":
            # A revoked device/account permission stops this cycle but keeps
            # the local queue intact for an explicit sign-in/permission fix.
            self._mark_rows_retry(
                rows, error_code=code, retry_after=retry_after
            )
            finalized.update(str(row["id"]) for row in rows)
            return (
                {
                    "code": code,
                    "message": message,
                    "retry_after": retry_after,
                },
                True,
            )
        if classification == "auth":
            self._mark_rows_retry(
                rows, error_code=code, retry_after=retry_after
            )
            finalized.update(str(row["id"]) for row in rows)
            return (
                {
                    "code": code,
                    "message": message,
                    "retry_after": retry_after,
                },
                True,
            )
        self._mark_rows_retry(
            rows, error_code=code, retry_after=retry_after
        )
        finalized.update(str(row["id"]) for row in rows)
        return (
            {
                "code": code,
                "message": message,
                "retry_after": retry_after,
            },
            True,
        )

    def _ingest_rows(
        self,
        *,
        account_service: Any,
        sync_client: SyncApiClient,
        user_id: str,
        rows: Sequence[Mapping[str, Any]],
        cloud_programme_id: str,
        finalized: set[str],
    ) -> tuple[dict[str, Any] | None, bool, bool, bool]:
        """Send one batch. Returns (error, blocked, had_response, stop)."""
        envelopes: list[dict[str, Any]] = []
        valid_rows: list[Mapping[str, Any]] = []
        for row in rows:
            try:
                envelopes.append(
                    build_event_envelope(
                        {**row, "cloud_programme_id": cloud_programme_id}
                    )
                )
                valid_rows.append(row)
            except AuthProtocolError:
                self._mark_rows_failed([row], error_code="invalid_local_event")
                finalized.add(str(row["id"]))
        if not envelopes:
            return None, False, False, False

        try:
            results = account_service.sync_api_call(
                user_id,
                lambda token: sync_client.ingest_activity_events(
                    token, envelopes
                ),
            )
        except AccountError as exc:
            code = str(getattr(exc, "code", "") or "")
            if code == "sync_request_failed" and len(valid_rows) > 1:
                # Isolate one rejected item so valid events still sync.
                cycle_error: dict[str, Any] | None = None
                blocked = False
                had_response = False
                for row in valid_rows:
                    err, blk, response, stop = self._ingest_rows(
                        account_service=account_service,
                        sync_client=sync_client,
                        user_id=user_id,
                        rows=[row],
                        cloud_programme_id=cloud_programme_id,
                        finalized=finalized,
                    )
                    if err is not None and cycle_error is None:
                        cycle_error = err
                    blocked = blocked or blk
                    had_response = had_response or response
                    if stop:
                        return cycle_error, blocked, had_response, True
                return cycle_error, blocked, had_response, False
            if code == "sync_request_failed":
                # A single-event HTTP 400/409/422 is a server-side validation
                # rejection (quarantine) rather than a transient retry loop.
                self._mark_rows_failed(valid_rows, error_code=code)
                finalized.update(str(row["id"]) for row in valid_rows)
                return None, False, False, False
            error, stop = self._handle_account_failure(
                valid_rows, exc, finalized
            )
            return error, False, False, stop
        except SyncPermissionError as exc:
            self._mark_rows_blocked(valid_rows, error_code="not_shared")
            finalized.update(str(row["id"]) for row in valid_rows)
            return (
                {
                    "code": "not_shared",
                    "message": str(exc),
                    "retry_after": None,
                },
                True,
                False,
                False,
            )
        except BaseException as exc:
            error, stop = self._handle_account_failure(
                valid_rows, exc, finalized
            )
            return error, False, False, stop

        by_id: dict[str, str] = {}
        for item in results:
            event_id = item["id"]
            if event_id in by_id:
                by_id[event_id] = "__duplicate_result__"
            else:
                by_id[event_id] = item["status"]

        synced_rows: list[Mapping[str, Any]] = []
        blocked_rows: list[Mapping[str, Any]] = []
        failed_groups: dict[str, list[Mapping[str, Any]]] = {
            "invalid": [],
            "conflict": [],
            "not_owner": [],
        }
        retry_rows: list[Mapping[str, Any]] = []
        for row in valid_rows:
            status = by_id.get(str(row["id"]))
            if status in {"accepted", "duplicate"}:
                synced_rows.append(row)
            elif status == "not_shared":
                blocked_rows.append(row)
            elif status in failed_groups:
                failed_groups[status].append(row)
            else:
                retry_rows.append(row)

        if synced_rows:
            self._mark_rows_synced(synced_rows)
            finalized.update(str(row["id"]) for row in synced_rows)
        if blocked_rows:
            self._mark_rows_blocked(blocked_rows, error_code="not_shared")
            finalized.update(str(row["id"]) for row in blocked_rows)
        for status, subset in failed_groups.items():
            if subset:
                self._mark_rows_failed(subset, error_code=status)
                finalized.update(str(row["id"]) for row in subset)

        error: dict[str, Any] | None = None
        if retry_rows:
            self._mark_rows_retry(
                retry_rows, error_code="sync_invalid_response"
            )
            finalized.update(str(row["id"]) for row in retry_rows)
            error = {
                "code": "sync_protocol_error",
                "message": INCOMPLETE_ACK_MESSAGE,
                "retry_after": None,
            }
        blocked_flag = bool(blocked_rows)
        return error, blocked_flag, True, False

    def _run_cycle(self, *, manual: bool) -> dict[str, Any]:
        user_id = self._bound_user_id()
        if not user_id:
            return {"ran": False, "reason": "not_bound"}
        if manual:
            self._reset_due_for_manual()
        rows = self._claim_batch()
        if not rows:
            return {"ran": True, "claimed": 0, "synced": 0}

        account_service = self.app.extensions.get("academy_account")
        if account_service is None:
            try:
                self._mark_rows_retry(
                    rows, error_code="auth_not_configured"
                )
            finally:
                self._record_error(
                    "auth_not_configured",
                    "Cloud sync is not configured in this workspace. "
                    "Local learning still works.",
                )
            return {"ran": True, "claimed": len(rows), "synced": 0}
        try:
            auth_client = account_service.api_client()
        except AccountError as exc:
            finalized: set[str] = set()
            error, _stop = self._handle_account_failure(
                rows, exc, finalized
            )
            self._record_error(error["code"], error["message"])
            return {"ran": True, "claimed": len(rows), "synced": 0}

        sync_client = SyncApiClient(auth_client)
        finalized = set()
        cycle_error: dict[str, Any] | None = None
        blocked_in_cycle = False
        had_ingest_response = False

        try:
            active_connections = account_service.sync_api_call(
                user_id,
                lambda token: sync_client.list_active_connections(
                    token, user_id
                ),
            )
        except BaseException as exc:
            error, _stop = self._handle_account_failure(rows, exc, finalized)
            cycle_error = error
            active_connections = []

        if cycle_error is None and not active_connections:
            self._mark_rows_blocked(rows, error_code="not_shared")
            finalized.update(str(row["id"]) for row in rows)
            blocked_in_cycle = True
        elif cycle_error is None:
            connection_id = active_connections[0]["id"]
            grouped: dict[str, list[dict[str, Any]]] = {}
            for row in rows:
                grouped.setdefault(str(row["programme_id"]), []).append(row)

            for programme_id, group_rows in grouped.items():
                if cycle_error is not None:
                    break
                programme = self._load_programme_local(programme_id)
                if programme is None or int(programme["shared"]) != 1:
                    self._release_rows(group_rows)
                    finalized.update(str(row["id"]) for row in group_rows)
                    continue
                cloud_id = self._allocate_cloud_programme_id(programme_id)
                if cloud_id is None:
                    self._release_rows(group_rows)
                    finalized.update(str(row["id"]) for row in group_rows)
                    continue
                try:
                    ensured_id = account_service.sync_api_call(
                        user_id,
                        lambda token, cid=cloud_id, prog=programme: (
                            sync_client.ensure_cloud_programme(
                                token,
                                user_id,
                                cloud_programme_id=cid,
                                local_programme_id=programme_id,
                                title=str(prog["title"]),
                                total_days=prog["total_days"],
                                total_activities=int(
                                    prog["total_activities"] or 0
                                ),
                            )
                        ),
                    )
                except BaseException as exc:
                    error, stop = self._handle_account_failure(
                        group_rows, exc, finalized
                    )
                    cycle_error = error
                    if stop:
                        break
                    continue
                if ensured_id != cloud_id:
                    self._persist_cloud_programme_id(
                        programme_id, ensured_id
                    )
                    cloud_id = ensured_id
                if not self._is_programme_locally_shared(programme_id):
                    self._release_rows(group_rows)
                    finalized.update(
                        str(row["id"]) for row in group_rows
                    )
                    continue
                try:
                    account_service.sync_api_call(
                        user_id,
                        lambda token, cid=cloud_id: (
                            sync_client.set_programme_visibility(
                                token,
                                programme_id=cid,
                                connection_id=connection_id,
                                shared=True,
                            )
                        ),
                    )
                except SyncPermissionError:
                    self._mark_rows_blocked(
                        group_rows, error_code="not_shared"
                    )
                    finalized.update(
                        str(row["id"]) for row in group_rows
                    )
                    blocked_in_cycle = True
                    continue
                except BaseException as exc:
                    error, stop = self._handle_account_failure(
                        group_rows, exc, finalized
                    )
                    cycle_error = error
                    if stop:
                        break
                    continue

                # Recheck local sharing after remote metadata/visibility calls
                # so a concurrent local opt-out is not uploaded.
                if not self._is_programme_locally_shared(programme_id):
                    self._release_rows(group_rows)
                    finalized.update(
                        str(row["id"]) for row in group_rows
                    )
                    continue

                error, blocked, response, stop = self._ingest_rows(
                    account_service=account_service,
                    sync_client=sync_client,
                    user_id=user_id,
                    rows=group_rows,
                    cloud_programme_id=cloud_id,
                    finalized=finalized,
                )
                if error is not None and cycle_error is None:
                    cycle_error = error
                blocked_in_cycle = blocked_in_cycle or blocked
                had_ingest_response = had_ingest_response or response
                if stop:
                    break

        unfinalized = [
            row for row in rows if str(row["id"]) not in finalized
        ]
        if unfinalized:
            if cycle_error is not None:
                self._mark_rows_retry(
                    unfinalized,
                    error_code=str(cycle_error.get("code") or "sync_error"),
                    retry_after=cycle_error.get("retry_after"),
                )
            else:
                self._release_rows(unfinalized)
            finalized.update(str(row["id"]) for row in unfinalized)

        if cycle_error is not None:
            self._record_error(
                str(cycle_error.get("code") or "sync_error"),
                str(
                    cycle_error.get("message")
                    or "The cloud sync request could not be completed."
                ),
            )
        elif blocked_in_cycle:
            self._record_error("not_shared", NOT_SHARED_MESSAGE)
        elif had_ingest_response:
            self._clear_error()

        connection = self._connect()
        try:
            synced_count = sum(
                1
                for row in rows
                if self._outbox_status(connection, str(row["id"]))
                == "synced"
            )
        finally:
            connection.close()
        return {
            "ran": True,
            "claimed": len(rows),
            "synced": synced_count,
        }

    @staticmethod
    def _outbox_status(
        connection: sqlite3.Connection, event_id: str
    ) -> str | None:
        row = connection.execute(
            "SELECT status FROM outbox_events WHERE id = ?", (event_id,)
        ).fetchone()
        return str(row["status"]) if row is not None else None

    def run_once(self, *, manual: bool = False) -> dict[str, Any]:
        if not self.enabled:
            return {"ran": False, "reason": "disabled"}
        if not self._pass_lock.acquire(blocking=False):
            return {"ran": False, "reason": "busy"}
        with self._state_lock:
            self._running = True
        try:
            return self._run_cycle(manual=manual)
        except Exception:
            self._record_error("sync_worker_error", WORKER_ERROR_MESSAGE)
            return {"ran": False, "reason": "error"}
        finally:
            with self._state_lock:
                self._running = False
            self._pass_lock.release()

    # ----------------------------------------------------------------- status
    def status_payload(self) -> dict[str, Any]:
        connection = self._connect()
        try:
            summary = outbox.outbox_summary(connection)
            last_sync_at = self._sync_get(connection, SYNC_STATE_LAST_SYNC_AT)
            error_code = self._sync_get(
                connection, SYNC_STATE_LAST_ERROR_CODE
            )
            error_message = self._sync_get(
                connection, SYNC_STATE_LAST_ERROR_MESSAGE
            )
            bound = self._sync_get(connection, "cloud_user_id")
            next_row = connection.execute(
                """
                SELECT MIN(e.next_attempt_at) AS next_attempt
                FROM outbox_events e
                JOIN programmes p ON p.id = e.programme_id
                WHERE p.shared = 1
                  AND e.status IN ('pending', 'blocked')
                  AND e.next_attempt_at IS NOT NULL
                """
            ).fetchone()
        finally:
            connection.close()
        by_status = dict(summary["by_status"])
        with self._state_lock:
            running = self._running
        last_error = (
            {
                "code": error_code,
                "message": error_message
                or "The last cloud sync attempt did not complete.",
            }
            if error_code
            else None
        )
        if not self.enabled:
            state = "disabled"
        elif running:
            state = "syncing"
        elif last_error is not None:
            code = last_error["code"]
            if code in _AUTH_CODES | {
                "auth_not_configured",
                "credential_storage_unavailable",
                "session_storage_unavailable",
            }:
                state = "auth_required"
            elif code in _OFFLINE_CODES:
                state = "offline"
            elif code == "not_shared":
                state = "blocked"
            elif code in _PERMISSION_CODES:
                state = "permission_required"
            else:
                state = "error"
        elif by_status.get("failed", 0) > 0:
            state = "error"
        elif by_status.get("blocked", 0) > 0:
            state = "blocked"
        elif by_status.get("pending", 0) > 0:
            state = "pending"
        else:
            state = "idle"
        next_attempt_at = (
            str(next_row["next_attempt"])
            if next_row is not None and next_row["next_attempt"]
            else None
        )
        return {
            "enabled": self.enabled,
            "running": running,
            "state": state,
            "bound": bool(bound),
            "pending": int(by_status.get("pending", 0)),
            "blocked": int(by_status.get("blocked", 0)),
            "failed": int(by_status.get("failed", 0)),
            "synced": int(by_status.get("synced", 0)),
            "total": int(summary["total"]),
            "by_status": by_status,
            "last_sync_at": last_sync_at,
            "last_error": last_error,
            "next_attempt_at": next_attempt_at,
        }


def init_app(app: Flask) -> SyncService:
    service = SyncService(app)
    app.extensions["academy_sync"] = service
    if service.enabled and service.background:
        import atexit

        atexit.register(service.stop)
    service.start()
    return service


def get_service() -> SyncService:
    from flask import current_app

    service = current_app.extensions.get("academy_sync")
    if not isinstance(service, SyncService):
        raise RuntimeError("Sync service is not initialised.")
    return service


__all__ = [
    "SyncService",
    "get_service",
    "init_app",
]
