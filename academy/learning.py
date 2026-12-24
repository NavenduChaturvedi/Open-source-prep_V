"""Learning schedule and progress logic for GSoC Academy.

The curriculum stays in files; this module reads and writes only learner state
(the start date and manually completed activities) through SQLite.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass
from datetime import date, datetime, timezone

from .content import Activity, DAYS_PER_WEEK, Day, Programme, TOTAL_DAYS, Week

START_DATE_KEY = "start_date"
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class LearningError(Exception):
    """Base class for learning-state errors."""


class StartDateNotSetError(LearningError):
    """Raised when a schedule operation needs a start date that is not set."""


class ActivityNotFoundError(LearningError):
    """Raised when an activity ID is not part of the programme."""


class ActivityNotCompletableError(LearningError):
    """Raised when an activity cannot be completed or undone manually."""


class QuizActivityRequiresSubmissionError(ActivityNotCompletableError):
    """Raised when manual completion or undo is attempted for a quiz activity."""


@dataclass(frozen=True)
class ScheduleInfo:
    status: str
    day_number: int | None
    week: Week | None
    day: Day | None


@dataclass(frozen=True)
class CatchUpItem:
    week: Week
    day: Day
    activity: Activity


def parse_iso_date(value: object, *, field: str = "date") -> date:
    """Parse a strict YYYY-MM-DD date value."""
    if not isinstance(value, str) or not _DATE_PATTERN.fullmatch(value):
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be a valid date in YYYY-MM-DD format") from exc


def utc_now_iso() -> str:
    """Return the current UTC time as an ISO 8601 string."""
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def get_start_date(connection: sqlite3.Connection) -> date | None:
    """Return the stored start date, or None if it has not been set."""
    row = connection.execute(
        "SELECT value FROM settings WHERE key = ?", (START_DATE_KEY,)
    ).fetchone()
    if row is None:
        return None
    return parse_iso_date(row["value"], field="start_date")


def set_start_date(connection: sqlite3.Connection, value: object) -> date:
    """Validate and store the programme start date."""
    start_date = parse_iso_date(value, field="start_date")
    connection.execute(
        """
        INSERT INTO settings (key, value) VALUES (?, ?)
        ON CONFLICT(key) DO UPDATE SET value = excluded.value
        """,
        (START_DATE_KEY, start_date.isoformat()),
    )
    connection.commit()
    return start_date


def completed_activity_map(connection: sqlite3.Connection) -> dict[str, str]:
    """Return a mapping of completed activity IDs to completion timestamps."""
    rows = connection.execute(
        "SELECT activity_id, completed_at FROM activity_progress"
    ).fetchall()
    return {row["activity_id"]: row["completed_at"] for row in rows}


def find_activity(
    programme: Programme, activity_id: str
) -> tuple[Week, Day, Activity] | None:
    """Find an activity together with its enclosing week and day."""
    for week in programme.weeks:
        for day in week.days:
            for activity in day.activities:
                if activity.id == activity_id:
                    return week, day, activity
    return None


def is_activity_available(programme: Programme, activity: Activity) -> bool:
    """Only activities in ready weeks can be completed."""
    for week in programme.weeks:
        if week.week == activity.week:
            return week.is_ready
    return False


def activity_completed_at(
    programme: Programme,
    activity: Activity,
    completed: dict[str, str],
) -> str | None:
    """Return the completion timestamp for an available activity, if any."""
    if not is_activity_available(programme, activity):
        return None
    return completed.get(activity.id)


def complete_activity(
    connection: sqlite3.Connection,
    programme: Programme,
    activity_id: str,
    *,
    completed_at: str | None = None,
) -> tuple[Week, Day, Activity, str, bool]:
    """Mark a ready-week activity complete.

    Returns the activity context, its completion timestamp, and whether this
    call created a new completion record. Re-completing keeps the first time.
    """
    found = find_activity(programme, activity_id)
    if found is None:
        raise ActivityNotFoundError(f"Unknown activity '{activity_id}'")
    week, day, activity = found
    if not week.is_ready:
        raise ActivityNotCompletableError(
            "Activities in outline weeks are planned only and cannot be completed."
        )
    if activity.type == "quiz":
        raise QuizActivityRequiresSubmissionError(
            "Quiz activities are completed by submitting the quiz and cannot "
            "be completed manually."
        )

    timestamp = completed_at or utc_now_iso()
    cursor = connection.execute(
        "INSERT OR IGNORE INTO activity_progress (activity_id, completed_at) "
        "VALUES (?, ?)",
        (activity.id, timestamp),
    )
    connection.commit()
    row = connection.execute(
        "SELECT completed_at FROM activity_progress WHERE activity_id = ?",
        (activity.id,),
    ).fetchone()
    return week, day, activity, row["completed_at"], cursor.rowcount > 0


def undo_activity(
    connection: sqlite3.Connection,
    programme: Programme,
    activity_id: str,
) -> tuple[Week, Day, Activity, bool]:
    """Remove an activity's completion record.

    Returns the activity context and whether a completion record was removed.
    """
    found = find_activity(programme, activity_id)
    if found is None:
        raise ActivityNotFoundError(f"Unknown activity '{activity_id}'")
    week, day, activity = found
    if not week.is_ready:
        raise ActivityNotCompletableError(
            "Activities in outline weeks have no progress to undo."
        )
    if activity.type == "quiz":
        raise QuizActivityRequiresSubmissionError(
            "Quiz activity completion is managed by quiz attempts and cannot "
            "be undone manually."
        )

    cursor = connection.execute(
        "DELETE FROM activity_progress WHERE activity_id = ?", (activity.id,)
    )
    connection.commit()
    return week, day, activity, cursor.rowcount > 0


def scheduled_day_number(start_date: date, on_date: date) -> int:
    """Return the 1-based programme day for a calendar date."""
    return (on_date - start_date).days + 1


def resolve_schedule(
    programme: Programme, start_date: date, on_date: date
) -> ScheduleInfo:
    """Resolve a calendar date to its programme day or boundary status."""
    day_number = scheduled_day_number(start_date, on_date)
    if day_number < 1:
        return ScheduleInfo("before_start", None, None, None)
    if day_number > TOTAL_DAYS:
        return ScheduleInfo("after_end", None, None, None)
    week = programme.weeks[(day_number - 1) // DAYS_PER_WEEK]
    day = week.days[(day_number - 1) % DAYS_PER_WEEK]
    return ScheduleInfo("active", day_number, week, day)


def catch_up_activities(
    connection: sqlite3.Connection,
    programme: Programme,
    start_date: date,
    on_date: date,
) -> list[CatchUpItem]:
    """List incomplete ready-week activities scheduled before a calendar date."""
    current_day = scheduled_day_number(start_date, on_date)
    through_day = min(max(current_day - 1, 0), TOTAL_DAYS)
    if through_day == 0:
        return []

    completed = completed_activity_map(connection)
    items: list[CatchUpItem] = []
    for day_number in range(1, through_day + 1):
        week = programme.weeks[(day_number - 1) // DAYS_PER_WEEK]
        if not week.is_ready:
            continue
        day = week.days[(day_number - 1) % DAYS_PER_WEEK]
        for activity in day.activities:
            if activity.id not in completed:
                items.append(CatchUpItem(week=week, day=day, activity=activity))
    return items


def completion_percent(completed: int, total: int) -> int:
    """Return a rounded percentage, or zero when there is nothing to count."""
    if total <= 0:
        return 0
    return round(completed * 100 / total)


def project_progress(
    programme: Programme,
    completed: dict[str, str],
) -> list[dict[str, object]]:
    """Group milestones by project and compute milestone completion progress."""
    scheduled: dict[tuple[str, str], tuple[Week, Day, Activity]] = {}
    for week in programme.weeks:
        for day in week.days:
            for activity in day.activities:
                if (
                    activity.type == "project_milestone"
                    and activity.project_id is not None
                    and activity.milestone_id is not None
                ):
                    scheduled[(activity.project_id, activity.milestone_id)] = (
                        week,
                        day,
                        activity,
                    )

    results: list[dict[str, object]] = []
    for project in programme.projects:
        milestones: list[dict[str, object]] = []
        completed_count = 0
        available_count = 0
        for milestone in project.milestones:
            entry = scheduled.get((project.id, milestone.id))
            if entry is None:
                continue
            week, day, activity = entry
            available = week.is_ready
            completed_at = completed.get(activity.id) if available else None
            if available:
                available_count += 1
            if completed_at is not None:
                completed_count += 1
            milestones.append(
                {
                    "id": milestone.id,
                    "title": milestone.title,
                    "activity_id": activity.id,
                    "week": week.week,
                    "day": day.day,
                    "week_status": week.status,
                    "available": available,
                    "completed": completed_at is not None,
                    "completed_at": completed_at,
                }
            )

        total_count = len(milestones)
        results.append(
            {
                "id": project.id,
                "title": project.title,
                "description": project.description,
                "technologies": list(project.technologies),
                "difficulty": project.difficulty,
                "learning_outcomes": list(project.learning_outcomes),
                "deliverables": list(project.deliverables),
                "brief_file": project.brief_file,
                "milestones": milestones,
                "progress": {
                    "completed": completed_count,
                    "available": available_count,
                    "total": total_count,
                    "percent": completion_percent(completed_count, total_count),
                },
            }
        )
    return results
