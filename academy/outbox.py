"""Minimal transactional outbox for explicitly shared programmes.

The outbox is a local queue only. Events describe meaningful learning actions
and never contain lesson content, notes, quiz answers, snapshots or other
learner-authored data. Reads and no-op actions must not call these helpers.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from .ids import uuid7

EVENT_TYPES = (
    "activity_completed",
    "activity_undone",
    "quiz_attempt_recorded",
)
OUTBOX_STATUSES = ("pending", "synced", "blocked", "failed")

_ACTIVITY_SUMMARY_KEYS = frozenset(
    {"title", "week", "day", "project_id", "milestone_id"}
)
_QUIZ_SUMMARY_KEYS = _ACTIVITY_SUMMARY_KEYS | frozenset(
    {
        "quiz_id",
        "attempt_ref",
        "score",
        "max_score",
        "passed",
        "percentage",
        "content_version",
        "scoring_version",
    }
)


class OutboxError(Exception):
    """Base class for local outbox errors."""


class EventSummaryError(OutboxError):
    """Raised when an event summary is not allowlisted or malformed."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def is_programme_shared(
    connection: sqlite3.Connection,
    programme_id: str,
) -> bool:
    """Return whether a programme is explicitly marked shared locally."""
    row = connection.execute(
        "SELECT shared FROM programmes WHERE id = ?", (programme_id,)
    ).fetchone()
    return row is not None and int(row["shared"]) == 1


def set_programme_shared(
    connection: sqlite3.Connection,
    programme_id: str,
    shared: bool,
) -> bool:
    """Set the local sharing intent for one programme.

    Programmes are private by default. Changing this setting is local only;
    no network request is made.
    """
    if not isinstance(shared, bool):
        raise ValueError("'shared' must be a boolean.")
    cursor = connection.execute(
        "UPDATE programmes SET shared = ?, updated_at = ? WHERE id = ?",
        (1 if shared else 0, _utc_now_iso(), programme_id),
    )
    if cursor.rowcount != 1:
        raise LookupError(f"Unknown programme '{programme_id}'")
    connection.commit()
    return shared


def _validate_summary(event_type: str, summary: dict[str, Any]) -> None:
    if event_type not in EVENT_TYPES:
        raise OutboxError(f"Unsupported event type '{event_type}'.")
    allowed = (
        _QUIZ_SUMMARY_KEYS
        if event_type == "quiz_attempt_recorded"
        else _ACTIVITY_SUMMARY_KEYS
    )
    unknown = sorted(set(summary) - allowed)
    if unknown:
        raise EventSummaryError(
            "Event summary contains non-allowlisted key(s): "
            + ", ".join(str(key) for key in unknown)
        )
    title = summary.get("title")
    if not isinstance(title, str) or not title or len(title) > 200:
        raise EventSummaryError("Event summary title must be 1-200 characters.")
    for key in ("week", "day"):
        if not isinstance(summary.get(key), int):
            raise EventSummaryError(f"Event summary '{key}' must be an integer.")
    for key in ("project_id", "milestone_id"):
        if key in summary and not isinstance(summary[key], str):
            raise EventSummaryError(
                f"Event summary '{key}' must be a string when present."
            )
    if event_type != "quiz_attempt_recorded":
        return

    for key in ("quiz_id", "attempt_ref", "content_version"):
        if not isinstance(summary.get(key), str) or not summary[key]:
            raise EventSummaryError(
                f"Quiz summary '{key}' must be a non-empty string."
            )
    for key in ("score", "max_score", "scoring_version"):
        if not isinstance(summary.get(key), int):
            raise EventSummaryError(f"Quiz summary '{key}' must be an integer.")
    if not isinstance(summary.get("passed"), bool):
        raise EventSummaryError("Quiz summary 'passed' must be a boolean.")
    if not isinstance(summary.get("percentage"), (int, float)):
        raise EventSummaryError("Quiz summary 'percentage' must be numeric.")


def _insert_event(
    connection: sqlite3.Connection,
    *,
    programme_id: str,
    event_type: str,
    activity_ref: str,
    activity_type: str,
    revision: int,
    estimated_minutes: int,
    occurred_at: str,
    summary: dict[str, Any],
    attempt_ref: str | None = None,
) -> str | None:
    if event_type not in EVENT_TYPES:
        raise OutboxError(f"Unsupported event type '{event_type}'.")
    if attempt_ref is not None and event_type != "quiz_attempt_recorded":
        raise OutboxError("Only quiz events may carry an attempt reference.")
    if event_type == "quiz_attempt_recorded" and not attempt_ref:
        raise OutboxError("Quiz events require an attempt reference.")
    if not isinstance(revision, int) or revision < 1:
        raise OutboxError("Event revision must be a positive integer.")
    if not isinstance(estimated_minutes, int) or estimated_minutes < 0:
        raise OutboxError("Event estimated_minutes must be non-negative.")
    _validate_summary(event_type, summary)

    # The visibility check happens inside the caller's transaction so toggling
    # a programme private cannot race an event write.
    if not is_programme_shared(connection, programme_id):
        return None

    event_id = uuid7()
    summary_json = json.dumps(
        summary,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )
    connection.execute(
        """
        INSERT INTO outbox_events (
            id, programme_id, event_type, activity_ref, activity_type,
            revision, estimated_minutes, occurred_at, summary_json,
            attempt_ref, status, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        (
            event_id,
            programme_id,
            event_type,
            activity_ref,
            activity_type,
            revision,
            estimated_minutes,
            occurred_at,
            summary_json,
            attempt_ref,
            occurred_at,
        ),
    )
    return event_id


def enqueue_activity_event(
    connection: sqlite3.Connection,
    *,
    programme_id: str,
    week: int,
    day: int,
    activity: Any,
    event_type: str,
    revision: int,
    occurred_at: str,
) -> str | None:
    """Queue a completion or undo event inside the caller's transaction."""
    if event_type not in {"activity_completed", "activity_undone"}:
        raise OutboxError(f"Unsupported activity event type '{event_type}'.")
    summary: dict[str, Any] = {
        "title": activity.title[:200],
        "week": week,
        "day": day,
    }
    if activity.project_id is not None:
        summary["project_id"] = activity.project_id
    if activity.milestone_id is not None:
        summary["milestone_id"] = activity.milestone_id
    return _insert_event(
        connection,
        programme_id=programme_id,
        event_type=event_type,
        activity_ref=activity.id,
        activity_type=activity.type,
        revision=revision,
        estimated_minutes=activity.minutes,
        occurred_at=occurred_at,
        summary=summary,
    )


def enqueue_quiz_attempt_event(
    connection: sqlite3.Connection,
    *,
    programme_id: str,
    week: int,
    day: int,
    activity: Any,
    quiz_id: str,
    attempt_ref: str,
    content_version: str,
    scoring_version: int,
    score: int,
    max_score: int,
    passed: bool,
    percentage: float,
    revision: int,
    estimated_minutes: int,
    occurred_at: str,
) -> str | None:
    """Queue one quiz-attempt summary event inside the caller's transaction."""
    summary: dict[str, Any] = {
        "title": activity.title[:200],
        "week": week,
        "day": day,
        "quiz_id": quiz_id,
        "attempt_ref": attempt_ref,
        "score": score,
        "max_score": max_score,
        "passed": passed,
        "percentage": percentage,
        "content_version": content_version,
        "scoring_version": scoring_version,
    }
    if activity.project_id is not None:
        summary["project_id"] = activity.project_id
    if activity.milestone_id is not None:
        summary["milestone_id"] = activity.milestone_id
    return _insert_event(
        connection,
        programme_id=programme_id,
        event_type="quiz_attempt_recorded",
        activity_ref=activity.id,
        activity_type=activity.type,
        revision=revision,
        estimated_minutes=estimated_minutes,
        occurred_at=occurred_at,
        summary=summary,
        attempt_ref=attempt_ref,
    )


def outbox_summary(
    connection: sqlite3.Connection,
    *,
    programme_id: str | None = None,
) -> dict[str, object]:
    """Return event counts grouped by type and status."""
    where = ""
    params: tuple[object, ...] = ()
    if programme_id is not None:
        where = "WHERE programme_id = ?"
        params = (programme_id,)

    by_status = {status: 0 for status in OUTBOX_STATUSES}
    for row in connection.execute(
        f"SELECT status, COUNT(*) AS count FROM outbox_events {where} GROUP BY status",
        params,
    ):
        if row["status"] in by_status:
            by_status[row["status"]] = int(row["count"])

    by_type = {event_type: 0 for event_type in EVENT_TYPES}
    for row in connection.execute(
        f"SELECT event_type, COUNT(*) AS count FROM outbox_events {where} "
        "GROUP BY event_type",
        params,
    ):
        if row["event_type"] in by_type:
            by_type[row["event_type"]] = int(row["count"])

    return {
        "total": sum(by_status.values()),
        "by_status": by_status,
        "by_type": by_type,
    }


def set_event_status(
    connection: sqlite3.Connection,
    event_id: str,
    status: str,
) -> None:
    """Set one outbox row to one of the four basic statuses."""
    if status not in OUTBOX_STATUSES:
        raise ValueError(f"Unsupported outbox status '{status}'.")
    timestamp = _utc_now_iso()
    cursor = connection.execute(
        """
        UPDATE outbox_events
        SET status = ?, acked_at = ?
        WHERE id = ?
        """,
        (status, timestamp if status == "synced" else None, event_id),
    )
    if cursor.rowcount != 1:
        raise LookupError(f"Unknown outbox event '{event_id}'")
    connection.commit()
