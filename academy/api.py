"""JSON API for programme retrieval, scheduling, learning progress and quizzes.

Curriculum routes require an explicit assigned programme. Unscoped aliases
return a selection error for authenticated callers.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Any

from flask import Blueprint, current_app, jsonify, request, send_file, session

from . import account, db, learning, outbox, programmes, quiz, revised_gsoc, sync
from .auth_client import AuthApiError
from .sync.client import SyncPermissionError
from .cloud import (
    check_question_bank_answer as cloud_check_question_bank_answer,
    cloud_list_assigned_programmes,
    get_question_bank,
    get_quiz as cloud_get_quiz,
    list_curriculum,
    list_programmes as cloud_list_programmes,
    list_question_banks,
    list_quiz_attempts as cloud_list_quiz_attempts,
    quiz_history_summary,
    read_start_date as cloud_read_start_date,
    set_start_date as cloud_set_start_date,
    submit_quiz_attempt as cloud_submit_quiz_attempt,
    upsert_activity_progress,
    _require_assigned_programme as require_assigned_programme,
)
from .content import (
    Activity,
    ContentValidationError,
    Day,
    Programme,
    Week,
    load_week_resources,
)
from .migrations import DEFAULT_PROGRAMME_ID

api = Blueprint("api", __name__, url_prefix="/api")


class ApiError(Exception):
    """An expected API error with a stable code and HTTP status."""

    def __init__(self, status_code: int, code: str, message: str):
        super().__init__(message)
        self.status_code = status_code
        self.code = code


@api.errorhandler(ApiError)
def handle_api_error(error: ApiError):
    return (
        jsonify({"error": {"code": error.code, "message": str(error)}}),
        error.status_code,
    )


@api.errorhandler(account.AccountError)
def handle_account_error(error: account.AccountError):
    return (
        jsonify({"error": {"code": error.code, "message": error.message}}),
        error.status_code,
    )


@api.errorhandler(Exception)
def handle_unexpected_error(error: Exception):
    if request.endpoint in {f"{api.name}.admin_assign_assignment", f"{api.name}.admin_remove_assignment_endpoint"}:
        return jsonify({"error": {
            "code": "assignment_unavailable",
            "message": "Could not update curriculum assignments.",
        }}), 502
    return (
        jsonify({"error": {"code": "internal_error", "message": str(error)}}),
        500,
    )


@api.before_request
def enforce_account_csrf():
    path = request.path
    account_paths = (
        path == "/api/account/session"
        or path == "/api/account/login"
        or path == "/api/health"
    )
    if not account_paths:
        user_id = session.get(account.SESSION_USER_KEY)
        if not isinstance(user_id, str) or not user_id:
            return (
                jsonify({
                    "error": {
                        "code": "sign_in_required",
                        "message": "Sign in to use LUMORA.",
                    }
                }),
                401,
            )
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return None
    path = request.path
    protected = (
        path == "/api/account"
        or path.startswith("/api/account/")
        or path == "/api/sync"
        or path.startswith("/api/sync/")
        or path == "/api/shared"
        or path.startswith("/api/shared/")
        or request.endpoint == "api.update_programme_visibility"
    )
    if protected:
        if not account.csrf_header_valid():
            return (
                jsonify(
                    {
                        "error": {
                            "code": "csrf_failed",
                            "message": "Refresh this page and try again. The local "
                            "session security token was missing or out of date.",
                        }
                    }
                ),
                403,
            )
    return None


def _get_owned_programme(programme_id: str) -> Programme:
    owner_row = db.get_db().execute(
        "SELECT id FROM programmes WHERE id = ?",
        (programme_id,),
    ).fetchone()
    if owner_row is None:
        raise ApiError(404, "programme_not_found", "No curriculum is assigned to this account.")
    return programmes.load_registered_programme(current_app, programme_id)


def _get_programme(programme_id: str = DEFAULT_PROGRAMME_ID) -> Programme:
    try:
        return programmes.load_registered_programme(current_app, programme_id)
    except programmes.ProgrammeNotFoundError as exc:
        raise ApiError(404, "programme_not_found", str(exc)) from exc
    except ContentValidationError as exc:
        raise ApiError(
            503,
            "content_unavailable",
            "The curriculum content could not be loaded.",
        ) from exc


def _programme_id(value: str | None) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ApiError(400, "programme_selection_required", "Select a curriculum to continue.")
    return value.strip()


def _assigned_metadata(user_id: str, programme_id: str | None) -> dict[str, Any]:
    programme = require_assigned_programme(user_id, _programme_id(programme_id))
    if programme is None:
        raise ApiError(404, "programme_not_found", "No curriculum is assigned to this account.")
    return programme


def _local_assignment(value: str | None) -> tuple[str, str]:
    """Resolve a local key or cloud UUID only inside the bound learner's queue."""
    programme_id = _programme_id(value)
    user_id = _cloud_user()
    if account.get_service().get_binding() != user_id:
        raise ApiError(403, "account_mismatch", "This queue is not bound to this account.")
    rows = db.get_db().execute(
        "SELECT id, cloud_programme_id FROM programmes WHERE id = ? OR cloud_programme_id = ?",
        (programme_id, programme_id),
    ).fetchall()
    if len(rows) != 1:
        raise ApiError(404, "programme_not_found", "No matching local curriculum.")
    cloud_id = rows[0]["cloud_programme_id"]
    if not cloud_id:
        raise ApiError(409, "cloud_programme_not_ready", "A cloud programme mapping is required.")
    _assigned_metadata(user_id, cloud_id)
    return rows[0]["id"], cloud_id


def _programme_content_root(programme_id: str) -> Path:
    if programme_id == DEFAULT_PROGRAMME_ID:
        return Path(current_app.config["CONTENT_DIR"]).resolve()
    row = db.get_db().execute(
        "SELECT content_dir FROM programmes WHERE id = ?", (programme_id,)
    ).fetchone()
    if row is None:
        raise ApiError(
            404, "programme_not_found", f"Unknown programme '{programme_id}'"
        )
    return Path(row["content_dir"]).resolve()


def _read_markdown(
    relative_path: str, programme_id: str = DEFAULT_PROGRAMME_ID
) -> str:
    root = _programme_content_root(programme_id)
    relative = PurePosixPath(relative_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ApiError(503, "content_unavailable", "Invalid content path.")
    full_path = (root / Path(*relative.parts)).resolve()
    if not full_path.is_relative_to(root):
        raise ApiError(503, "content_unavailable", "Invalid content path.")
    try:
        return full_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise ApiError(
            503,
            "content_unavailable",
            "The activity content file could not be read.",
        ) from exc


def _require_start_date(programme_id: str = DEFAULT_PROGRAMME_ID) -> date:
    start_date = learning.get_start_date(db.get_db(), programme_id)
    if start_date is None:
        raise ApiError(
            409,
            "start_date_not_set",
            "Set the programme start date before requesting a schedule.",
        )
    return start_date


def _request_date(programme: dict[str, Any]) -> date:
    raw = request.args.get("date")
    if raw is None:
        if programme.get("client_key") == "iitm-mad1-dbms-endterm-2027-01-10":
            return datetime.now(timezone(timedelta(hours=5, minutes=30))).date()
        return date.today()
    try:
        return learning.parse_iso_date(raw, field="date")
    except ValueError as exc:
        raise ApiError(400, "invalid_date", str(exc)) from exc


def _json_object() -> dict[str, object]:
    if not request.is_json:
        raise ApiError(400, "invalid_json", "Request body must be a JSON object.")
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ApiError(400, "invalid_json", "Request body must be a JSON object.")
    return data


def _submission_key(data: dict[str, object]) -> str | None:
    body_key: str | None = None
    if "submission_id" in data:
        value = data["submission_id"]
        if (
            not isinstance(value, str)
            or not value.strip()
            or len(value.strip()) > 200
        ):
            raise ApiError(
                400,
                "invalid_request",
                "'submission_id' must be a non-empty string of at most 200 "
                "characters.",
            )
        body_key = value.strip()

    header_key = request.headers.get("Idempotency-Key")
    if header_key is not None:
        header_key = header_key.strip()
        if not header_key or len(header_key) > 200:
            raise ApiError(
                400,
                "invalid_request",
                "Idempotency-Key must be a non-empty string of at most 200 "
                "characters.",
            )
        if body_key is not None and body_key != header_key:
            raise ApiError(
                400,
                "invalid_request",
                "'submission_id' and Idempotency-Key must match when both are "
                "provided.",
            )
        return header_key
    return body_key


def _wake_cloud_sync(*, manual: bool = False) -> None:
    """Wake the background sync worker without blocking the local request."""
    try:
        service = current_app.extensions.get("academy_sync")
    except RuntimeError:
        service = None
    if service is not None:
        try:
            service.wake(manual=manual)
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Cloud-only data routing.  Every learner endpoint now requires a signed-in
# session, so data is served from Supabase via the user's JWT and RLS/RPC.
# ---------------------------------------------------------------------------


def _cloud_user() -> str:
    user_id = session.get(account.SESSION_USER_KEY)
    if not isinstance(user_id, str) or not user_id:
        raise account.AccountError(401, "not_signed_in", "Sign in to use LUMORA.")
    return user_id


def _cloud_curriculum(
    user_id: str, programme_id: str
) -> dict[str, Any] | None:
    """Fetch the curriculum for a programme the learner is assigned to.

    Validates the assignment before loading any learner-specific data.
    Returns None when the learner is not assigned to ``programme_id``.
    """
    programme = require_assigned_programme(user_id, programme_id)
    if programme is None:
        return None
    revised = revised_gsoc.applies(user_id, programme)
    summary = request.args.get("view") == "summary" or request.endpoint in {
        "api.get_quiz", "api.submit_quiz_attempt", "api.list_quiz_attempts",
    }
    curriculum = list_curriculum(
        user_id, programme, include_bodies=not (revised or summary),
        activity_key=(request.view_args or {}).get("activity_id"),
    )
    if revised:
        return revised_gsoc.present(curriculum, include_bodies=not summary)
    return curriculum


def _assigned_curriculum(programme_id: str | None) -> tuple[str, dict[str, Any]]:
    user_id = _cloud_user()
    curriculum = _cloud_curriculum(user_id, _programme_id(programme_id))
    if curriculum is None:
        raise ApiError(404, "programme_not_found", "No curriculum is assigned to this account.")
    return user_id, curriculum


def _cloud_week_map(weeks: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(week["id"]): week for week in weeks}


def _cloud_quiz_map(quizzes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    return {str(quiz["activity_id"]): quiz for quiz in quizzes}


def _cloud_completed_map(progress: list[dict[str, Any]]) -> dict[str, str]:
    return {
        str(row["activity_id"]): row["completed_at"]
        for row in progress
        if row.get("completed") and row.get("completed_at")
    }


def _cloud_activity_payload(
    activity: dict[str, Any],
    week: dict[str, Any] | None,
    quiz_map: dict[str, dict[str, Any]],
    completed_map: dict[str, str],
) -> dict[str, Any]:
    week_number = week["week_number"] if week else None
    day_number = activity.get("day_number")
    completed_at = completed_map.get(activity["id"])
    quiz_row = quiz_map.get(activity["id"])
    quiz_payload = None
    if quiz_row is not None:
        quiz_payload = {
            "id": quiz_row.get("quiz_key") or str(quiz_row["id"]),
            "title": quiz_row["title"],
            "pass_percentage": quiz_row["pass_percentage"],
            "question_count": None,
        }
    week_status = week["status"] if week else "outline"
    available = week_status == "ready"
    return {
        "id": activity["activity_key"],
        "type": activity["activity_type"],
        "title": activity["title"],
        "minutes": activity.get("estimated_minutes") or 0,
        "week": week_number,
        "day": day_number,
        "available": available,
        "completed": completed_at is not None,
        "completed_at": completed_at,
        "file": None,
        "content": activity.get("body_markdown") if available else None,
        "guided_practice": week.get("guided_practice", False) if week else False,
        "quiz": quiz_payload,
        "project_id": None,
        "milestone_id": None,
        "day_title": activity.get("day_title"),
        "day_goal": activity.get("day_goal"),
    }


def _cloud_day_payload(
    day_number: int,
    week: dict[str, Any],
    activities: list[dict[str, Any]],
    quiz_map: dict[str, dict[str, Any]],
    completed_map: dict[str, str],
) -> dict[str, Any]:
    activity_payloads = [
        _cloud_activity_payload(activity, week, quiz_map, completed_map)
        for activity in activities
    ]
    total = len(activity_payloads)
    available = sum(1 for item in activity_payloads if item["available"])
    completed = sum(1 for item in activity_payloads if item["completed"])
    day_title = ""
    day_goal = ""
    if activity_payloads:
        day_title = activity_payloads[0].get("day_title") or ""
        day_goal = activity_payloads[0].get("day_goal") or ""
    return {
        "day": day_number,
        "week": week["week_number"],
        "week_status": week["status"],
        "title": day_title or f"Day {day_number}",
        "goal": day_goal,
        "planned_minutes": sum(item["minutes"] for item in activity_payloads),
        "activities": activity_payloads,
        "progress": {
            "completed": completed,
            "available": available,
            "total": total,
            "percent": round(completed * 100 / total) if total else 0,
        },
    }


def _cloud_programme_payload(
    programme: dict[str, Any],
    weeks: list[dict[str, Any]],
    activities_by_day: dict[int, list[dict[str, Any]]],
    quiz_map: dict[str, dict[str, Any]],
    completed_map: dict[str, str],
    start_date: date | None,
) -> dict[str, Any]:
    week_payloads = []
    for week in weeks:
        week_number = week["week_number"]
        week_days = sorted(
            (d for d in activities_by_day if True),
            key=lambda d: d,
        )
        days = []
        for day_number in week_days:
            day_acts = activities_by_day[day_number]
            week_days_sorted = sorted(activities_by_day.keys())
            # only include days belonging to this week
            pass
        # Rebuild days properly: group activities by day for this week only
        week_activity_keys = {
            a["activity_key"]
            for w in [week]
            for a in []
        }
        day_numbers = sorted(
            {
                a["day_number"]
                for a in activities_by_day.values()
                for a_list in a
                for a in a_list
            }
        )
        week_payloads.append(
            {
                "week": week_number,
                "title": week["title"],
                "theme": week.get("theme") or "",
                "objectives": list(week.get("objectives") or []),
                "status": week["status"],
                "is_ready": week["status"] == "ready",
                "days": [],
                "progress": {"completed": 0, "available": 0, "total": 0, "percent": 0},
            }
        )

    return {
        "id": programme.get("client_key") or str(programme["id"]),
        "title": programme["title"],
        "description": programme.get("description") or "",
        "total_weeks": len(weeks),
        "days_per_week": programme.get("days_per_week") or 7,
        "daily_minutes": programme.get("daily_minutes") or 90,
        "start_date": start_date.isoformat() if start_date else None,
        "weeks": week_payloads,
        "projects": [],
    }


def _cloud_activity_rows_by_week_day(
    activities: list[dict[str, Any]],
) -> dict[int, list[dict[str, Any]]]:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for activity in activities:
        grouped.setdefault(activity["day_number"], []).append(activity)
    return grouped


def _week_resources_markdown(
    week_number: int, week: dict[str, Any] | None = None
) -> str | None:
    if isinstance(week, dict):
        embedded = week.get("resources_markdown")
        if isinstance(embedded, str) and embedded.strip():
            return embedded
    content_dir = current_app.config.get("CONTENT_DIR")
    if not content_dir:
        return None
    return load_week_resources(content_dir, week_number)


def _cloud_organise_weeks(
    programme: dict[str, Any],
    weeks: list[dict[str, Any]],
    activities: list[dict[str, Any]],
    quiz_map: dict[str, dict[str, Any]],
    completed_map: dict[str, str],
) -> list[dict[str, Any]]:
    week_by_number = {week["week_number"]: week for week in weeks}
    days_by_number: dict[int, list[dict[str, Any]]] = _cloud_activity_rows_by_week_day(
        activities
    )
    week_payloads: list[dict[str, Any]] = []
    for week in sorted(weeks, key=lambda w: w["week_number"]):
        week_number = week["week_number"]
        first_day = (week_number - 1) * 7 + 1
        day_numbers = sorted(
            d
            for d in days_by_number
            if first_day <= d <= first_day + 6
        )
        days = [
            _cloud_day_payload(d, week, days_by_number[d], quiz_map, completed_map)
            for d in day_numbers
        ]
        all_activities = [
            item
            for day in days
            for item in day["activities"]
        ]
        completed = sum(1 for item in all_activities if item["completed"])
        available = sum(1 for item in all_activities if item["available"])
        total = len(all_activities)
        week_payloads.append(
            {
                "week": week_number,
                "title": week["title"],
                "theme": week.get("theme") or "",
                "objectives": list(week.get("objectives") or []),
                "status": week["status"],
                "is_ready": week["status"] == "ready",
                "day_start": days[0]["day"] if days else first_day,
                "day_end": days[-1]["day"] if days else first_day + 6,
                "resources_markdown": (_week_resources_markdown(week_number, week)
                                       if programme.get("client_key") == DEFAULT_PROGRAMME_ID else None),
                "days": days,
                "progress": {
                    "completed": completed,
                    "available": available,
                    "total": total,
                    "percent": round(completed * 100 / total) if total else 0,
                },
            }
        )
    return week_payloads


def _cloud_routes_available() -> bool:
    """True when cloud data layer can be used (configured and signed in)."""
    return account.get_service()._client is not None and _cloud_user() is not None


def _group_questions_by_week(questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Group question payloads by week number for the frontend week cards."""
    weeks_map: dict[int, dict[str, Any]] = {}
    for q in questions:
        week_raw = q.get("week")
        if week_raw is None:
            continue
        try:
            week_num = int(week_raw)
        except (TypeError, ValueError):
            continue
        if week_num not in weeks_map:
            weeks_map[week_num] = {"week": week_num, "count": 0}
        weeks_map[week_num]["count"] += 1
    return sorted(weeks_map.values(), key=lambda w: w["week"])


def _activity_payload(
    programme: Programme,
    activity: Activity,
    completed: dict[str, str],
) -> dict[str, object]:
    available = learning.is_activity_available(programme, activity)
    completed_at = learning.activity_completed_at(programme, activity, completed)
    quiz_model = activity.quiz
    quiz_payload = None
    if quiz_model is not None:
        # Never expose quiz questions, answer keys or explanations here.
        quiz_payload = {
            "id": quiz_model.id,
            "title": quiz_model.title,
            "pass_percentage": quiz_model.pass_percentage,
            "question_count": len(quiz_model.questions),
        }
    return {
        "id": activity.id,
        "type": activity.type,
        "title": activity.title,
        "minutes": activity.minutes,
        "week": activity.week,
        "day": activity.day,
        "available": available,
        "completed": completed_at is not None,
        "completed_at": completed_at,
        "file": activity.file,
        "quiz": quiz_payload,
        "project_id": activity.project_id,
        "milestone_id": activity.milestone_id,
    }


def _progress(activities: list[dict[str, object]]) -> dict[str, int]:
    total = len(activities)
    available = sum(1 for item in activities if item["available"])
    completed = sum(1 for item in activities if item["completed"])
    return {
        "completed": completed,
        "available": available,
        "total": total,
        "percent": learning.completion_percent(completed, total),
    }


def _day_payload(
    programme: Programme,
    week: Week,
    day: Day,
    completed: dict[str, str],
) -> dict[str, object]:
    activities = [
        _activity_payload(programme, activity, completed)
        for activity in day.activities
    ]
    return {
        "day": day.day,
        "week": week.week,
        "week_status": week.status,
        "title": day.title,
        "goal": day.goal,
        "planned_minutes": day.planned_minutes,
        "activities": activities,
        "progress": _progress(activities),
    }


def _week_payload(
    programme: Programme,
    week: Week,
    completed: dict[str, str],
) -> dict[str, object]:
    days = [
        _day_payload(programme, week, day, completed) for day in week.days
    ]
    all_activities = [
        activity
        for day in days
        for activity in day["activities"]  # type: ignore[union-attr]
    ]
    return {
        "week": week.week,
        "title": week.title,
        "theme": week.theme,
        "objectives": list(week.objectives),
        "status": week.status,
        "is_ready": week.is_ready,
        "resources_markdown": _week_resources_markdown(week.week),
        "days": days,
        "progress": _progress(all_activities),
    }


def _programme_payload(
    programme: Programme,
    start_date: date | None,
    completed: dict[str, str],
) -> dict[str, object]:
    weeks: list[dict[str, object]] = []
    for week in programme.weeks:
        activities = [
            _activity_payload(programme, activity, completed)
            for day in week.days
            for activity in day.activities
        ]
        weeks.append(
            {
                "week": week.week,
                "title": week.title,
                "theme": week.theme,
                "status": week.status,
                "is_ready": week.is_ready,
                "objectives": list(week.objectives),
                "day_start": week.days[0].day,
                "day_end": week.days[-1].day,
                "progress": _progress(activities),
            }
        )

    projects = [
        {
            "id": project["id"],
            "title": project["title"],
            "progress": project["progress"],
        }
        for project in learning.project_progress(programme, completed)
    ]
    return {
        "id": programme.id,
        "title": programme.title,
        "description": programme.description,
        "total_weeks": programme.total_weeks,
        "days_per_week": programme.days_per_week,
        "daily_minutes": programme.daily_minutes,
        "start_date": start_date.isoformat() if start_date else None,
        "weeks": weeks,
        "projects": projects,
    }


@api.get("/programmes")
def list_programmes():
    user_id = _cloud_user()
    entries = cloud_list_assigned_programmes(user_id)
    entries = [revised_gsoc.metadata(p) if revised_gsoc.applies(user_id, p) else p for p in entries]
    return jsonify({"count": len(entries), "programmes": entries})


@api.get("/programmes/<programme_id>")
def get_programme_metadata(programme_id: str):
    user_id = _cloud_user()
    programme = _assigned_metadata(user_id, programme_id)
    if revised_gsoc.applies(user_id, programme):
        programme = revised_gsoc.metadata(programme)
    return jsonify(programme)


@api.get("/programmes/<programme_id>/materials")
def course_materials(programme_id: str):
    user_id = _cloud_user()
    if not revised_gsoc.applies(user_id, _assigned_metadata(user_id, programme_id)):
        raise ApiError(404, "materials_not_found", "No materials available.")
    return send_file(revised_gsoc.PACK, as_attachment=True)


@api.put("/visibility")
@api.put("/programmes/visibility")
@api.put("/programmes/<programme_id>/visibility")
def update_programme_visibility(programme_id: str | None = None):
    programme_id, _ = _local_assignment(programme_id)
    data = _json_object()
    unknown = sorted(set(data) - {"shared"})
    if unknown:
        raise ApiError(
            400,
            "invalid_request",
            f"Unknown field(s): {', '.join(unknown)}",
        )
    if "shared" not in data or not isinstance(data["shared"], bool):
        raise ApiError(
            400,
            "invalid_request",
            "'shared' must be true or false.",
        )
    try:
        shared = outbox.set_programme_shared(
            db.get_db(), programme_id, data["shared"]
        )
    except LookupError as exc:
        raise ApiError(404, "programme_not_found", str(exc)) from exc
    if shared:
        _wake_cloud_sync()
    return jsonify({"id": programme_id, "shared": shared})


@api.get("/internal/outbox")
def get_outbox_status():
    ids = request.args.getlist("programme_id")
    if len(ids) > 1:
        raise ApiError(400, "invalid_request", "Specify exactly one programme_id.")
    programme_id, _ = _local_assignment(ids[0] if ids else None)
    summary = outbox.outbox_summary(
        db.get_db(), programme_id=programme_id
    )
    return jsonify(summary)


@api.get("/programme")
@api.get("/programmes/<programme_id>/programme")
def get_programme(programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    programme = curriculum["programme"]
    weeks = curriculum["weeks"]
    activities = curriculum["activities"]
    progress = curriculum["progress"]
    quizzes = curriculum["quizzes"]
    quiz_map = _cloud_quiz_map(quizzes)
    completed_map = _cloud_completed_map(progress)
    start_date = read_start_date_cloud(user_id, programme["id"])
    weeks_payload = _cloud_organise_weeks(
        programme, weeks, activities, quiz_map, completed_map
    )
    on_date = _request_date(programme)
    history = {}
    if request.args.get("history") == "scores":
        try:
            history["quiz_history"] = quiz_history_summary(user_id, quizzes)
        except account.AccountError as exc:
            if exc.status_code in (401, 403):
                raise
            # A history outage should not hide the rest of the learner's progress.
            history["quiz_history"] = None
    if request.args.get("view") == "summary":
        for week in weeks_payload:
            week.pop("resources_markdown", None)
    return jsonify(
        {
            **history,
            "date": on_date.isoformat(),
            "scheduled_day": learning.scheduled_day_number(start_date, on_date) if start_date else None,
            "id": programme.get("client_key") or str(programme["id"]),
            "programme_id": str(programme["id"]),
            "title": programme["title"],
            "description": programme.get("description") or "",
            "total_weeks": len(weeks),
            "total_days": programme.get("total_days"),
            "days_per_week": programme.get("days_per_week") or 7,
            "daily_minutes": programme.get("daily_minutes") or 90,
            "start_date": start_date.isoformat() if start_date else None,
            "weeks": weeks_payload,
            "projects": _project_list(programme)["projects"],
        }
    )


def read_start_date_cloud(user_id: str, programme_id: str) -> date | None:
    return cloud_read_start_date(user_id, programme_id)


@api.get("/weeks/<int:week_number>")
@api.get("/programmes/<programme_id>/weeks/<int:week_number>")
def get_week(week_number: int, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    weeks = curriculum["weeks"]
    activities = curriculum["activities"]
    progress = curriculum["progress"]
    quizzes = curriculum["quizzes"]
    quiz_map = _cloud_quiz_map(quizzes)
    completed_map = _cloud_completed_map(progress)
    week = next((w for w in weeks if w["week_number"] == week_number), None)
    if week is None:
        raise ApiError(404, "week_not_found", f"Unknown week '{week_number}'")
    weeks_payload = _cloud_organise_weeks(
        curriculum["programme"], weeks, activities, quiz_map, completed_map
    )
    week_payload = next((w for w in weeks_payload if w["week"] == week_number), None)
    if week_payload is None:
        raise ApiError(404, "week_not_found", f"Unknown week '{week_number}'")
    return jsonify({**week_payload, "total_weeks": len(weeks),
                    **_project_list(curriculum["programme"])})


@api.get("/days/<int:day_number>")
@api.get("/programmes/<programme_id>/days/<int:day_number>")
def get_day(day_number: int, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    weeks = curriculum["weeks"]
    activities = curriculum["activities"]
    progress = curriculum["progress"]
    quizzes = curriculum["quizzes"]
    quiz_map = _cloud_quiz_map(quizzes)
    completed_map = _cloud_completed_map(progress)
    weeks_payload = _cloud_organise_weeks(
        curriculum["programme"], weeks, activities, quiz_map, completed_map
    )
    day_payload = None
    found_week = None
    for wp in weeks_payload:
        for day in wp["days"]:
            if day["day"] == day_number:
                day_payload = day
                found_week = wp
                break
        if day_payload is not None:
            break
    if day_payload is None:
        raise ApiError(404, "day_not_found", f"Unknown day '{day_number}'")
    return jsonify(day_payload)


@api.get("/activities/<activity_id>")
@api.get("/programmes/<programme_id>/activities/<activity_id>")
def get_activity(activity_id: str, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    activities = curriculum["activities"]
    weeks = curriculum["weeks"]
    progress = curriculum["progress"]
    quizzes = curriculum["quizzes"]
    quiz_map = _cloud_quiz_map(quizzes)
    completed_map = _cloud_completed_map(progress)
    week_by_id = _cloud_week_map(weeks)
    activity = next(
        (a for a in activities if a["activity_key"] == activity_id), None
    )
    if activity is None:
        raise ApiError(
            404, "activity_not_found", f"Unknown activity '{activity_id}'"
        )
    week = week_by_id.get(str(activity["week_id"]))
    payload = _cloud_activity_payload(activity, week, quiz_map, completed_map)
    if week and request.args.get("context") == "week":
        siblings = [dict(row, body_markdown=None) for row in activities if row["week_id"] == week["id"]]
        payload["week_context"] = _cloud_organise_weeks(
            curriculum["programme"], [week], siblings, quiz_map, completed_map
        )[0]
    return jsonify(payload)


@api.get("/settings/start-date")
@api.get("/programmes/<programme_id>/settings/start-date")
def read_start_date(programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    start_date = cloud_read_start_date(user_id, curriculum["programme"]["id"])
    return jsonify({"start_date": start_date.isoformat() if start_date else None})


@api.put("/settings/start-date")
@api.put("/programmes/<programme_id>/settings/start-date")
def update_start_date(programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    data = _json_object()
    unknown = sorted(set(data) - {"start_date"})
    if unknown:
        raise ApiError(
            400,
            "invalid_request",
            f"Unknown field(s): {', '.join(unknown)}",
        )
    if "start_date" not in data:
        raise ApiError(400, "invalid_request", "'start_date' is required.")
    try:
        start_date = cloud_set_start_date(
            user_id, curriculum["programme"]["id"], learning.parse_iso_date(data["start_date"])
        )
    except ValueError as exc:
        raise ApiError(400, "invalid_start_date", str(exc)) from exc
    return jsonify({"start_date": start_date.isoformat()})


@api.get("/today")
@api.get("/programmes/<programme_id>/today")
def get_today(programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    programme = curriculum["programme"]
    start_date = read_start_date_cloud(user_id, programme["id"])
    if start_date is None:
        raise ApiError(409, "start_date_not_set", "Set the programme start date before requesting a schedule.")
    on_date = _request_date(programme)
    day_number = learning.scheduled_day_number(start_date, on_date)
    weeks_payload = _cloud_organise_weeks(
        programme, curriculum["weeks"], curriculum["activities"],
        _cloud_quiz_map(curriculum["quizzes"]),
        _cloud_completed_map(curriculum["progress"]),
    )
    day_payload = None
    found = None
    if 1 <= day_number:
        for wp in weeks_payload:
            for day in wp["days"]:
                if day["day"] == day_number:
                    found = day
                    break
            if found is not None:
                break
    if found is not None:
        day_payload = found
    status = "active" if day_payload is not None else ("before_start" if day_number < 1 else "after_end")
    return jsonify(
        {
            "date": on_date.isoformat(),
            "start_date": start_date.isoformat(),
            "status": status,
            "day_number": day_number if 1 <= day_number else None,
            "day": day_payload,
        }
    )


@api.get("/catch-up")
@api.get("/programmes/<programme_id>/catch-up")
def get_catch_up(programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    programme = curriculum["programme"]
    start_date = read_start_date_cloud(user_id, programme["id"])
    if start_date is None:
        raise ApiError(409, "start_date_not_set", "Set the programme start date before requesting catch-up.")
    on_date = _request_date(programme)
    current_day = learning.scheduled_day_number(start_date, on_date)
    through_day = min(max(current_day - 1, 0), programme.get("total_days") or 7 * len(curriculum["weeks"]))
    quiz_map = _cloud_quiz_map(curriculum["quizzes"])
    completed_map = _cloud_completed_map(curriculum["progress"])
    week_by_number = {w["week_number"]: w for w in curriculum["weeks"]}
    activities_by_day: dict[int, list[dict[str, Any]]] = {}
    for activity in curriculum["activities"]:
        activities_by_day.setdefault(activity["day_number"], []).append(activity)
    items = []
    for day_number in range(1, through_day + 1):
        week_number = ((day_number - 1) // 7) + 1
        week = week_by_number.get(week_number)
        if week is None or week["status"] != "ready":
            continue
        for activity in activities_by_day.get(day_number, []):
            activity_id = activity["id"]
            if activity_id in completed_map:
                continue
            items.append(
                {
                    "day_title": activity.get("day_title") or f"Day {day_number}",
                    **_cloud_activity_payload(activity, week, quiz_map, completed_map),
                }
            )
    return jsonify(
        {
            "date": on_date.isoformat(),
            "start_date": start_date.isoformat(),
            "through_day": through_day,
            "count": len(items),
            "activities": items,
        }
    )


@api.post("/activities/<activity_id>/complete")
@api.post("/programmes/<programme_id>/activities/<activity_id>/complete")
def complete_activity(activity_id: str, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    activities = curriculum["activities"]
    weeks = curriculum["weeks"]
    progress = curriculum["progress"]
    week_by_id = _cloud_week_map(weeks)
    activity = next((a for a in activities if a["activity_key"] == activity_id), None)
    if activity is None:
        raise ApiError(404, "activity_not_found", f"Unknown activity '{activity_id}'")
    week = week_by_id.get(str(activity["week_id"]))
    if week is None or week["status"] != "ready":
        raise ApiError(409, "activity_not_available", "Activities in outline weeks cannot be completed.")
    if activity["activity_type"] == "quiz":
        raise ApiError(409, "quiz_submission_required", "Quiz activities are completed by submitting the quiz.")
    completed_at = learning.utc_now_iso()
    upsert_activity_progress(
        user_id, activity["id"], True, completed_at
    )
    payload = _cloud_activity_payload(activity, week, _cloud_quiz_map(curriculum["quizzes"]), {activity["id"]: completed_at})
    return jsonify(payload)


@api.delete("/activities/<activity_id>/complete")
@api.delete("/programmes/<programme_id>/activities/<activity_id>/complete")
def undo_activity(activity_id: str, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    activities = curriculum["activities"]
    weeks = curriculum["weeks"]
    week_by_id = _cloud_week_map(weeks)
    activity = next((a for a in activities if a["activity_key"] == activity_id), None)
    if activity is None:
        raise ApiError(404, "activity_not_found", f"Unknown activity '{activity_id}'")
    week = week_by_id.get(str(activity["week_id"]))
    if week is None or week["status"] != "ready":
        raise ApiError(409, "activity_not_available", "Activities in outline weeks cannot be undone.")
    if activity["activity_type"] == "quiz":
        raise ApiError(409, "quiz_submission_required", "Quiz activity completion is managed by quiz attempts.")
    upsert_activity_progress(user_id, activity["id"], False, None)
    payload = _cloud_activity_payload(activity, week, _cloud_quiz_map(curriculum["quizzes"]), {})
    return jsonify(payload)


@api.get("/quizzes/<quiz_id>")
@api.get("/programmes/<programme_id>/quizzes/<quiz_id>")
def get_quiz(quiz_id: str, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    quizzes = curriculum["quizzes"]
    quiz_row = next(
        (q for q in quizzes if (q.get("quiz_key") or str(q["id"])) == quiz_id), None
    )
    if quiz_row is None:
        raise ApiError(404, "quiz_not_found", f"Unknown quiz '{quiz_id}'")
    endterm = quiz_row.get("content_version") == "endterm-2027-v1"
    quiz_result = cloud_get_quiz(user_id, str(quiz_row["id"]), endterm=endterm)
    activity = next((row for row in curriculum["activities"]
                     if row["id"] == quiz_row["activity_id"]), None)
    day = quiz_result.get("day") or (activity["day_number"] if activity else None)
    # Only public question fields belong in the pre-submission response.
    questions = []
    for item in quiz_result["questions"]:
        questions.append({
            "id": item["id"],
            "type": item["question_type"],
            "question_type": item["question_type"],
            "question_key": item.get("question_key", item["id"]),
            "prompt": item["prompt"],
            "points": item["points"],
            "options": [{"id": option["id"], "text": option["text"]}
                        for option in item.get("options") or []],
        })
    return jsonify({
        "id": quiz_id,
        "title": quiz_result["title"],
        "day": day,
        "week": (day - 1) // 7 + 1 if day else None,
        "minutes": quiz_result.get("minutes", 0),
        "max_score": sum(question["points"] for question in questions),
        "endterm": endterm,
        "activity_id": quiz_result["activity_id"],
        "pass_percentage": quiz_result["pass_percentage"],
        "questions": questions,
    })


def get_quiz_cloud(user_id: str, quiz_id: str) -> dict[str, Any]:
    return cloud_get_quiz(user_id, quiz_id)


@api.post("/quizzes/<quiz_id>/attempts")
@api.post("/programmes/<programme_id>/quizzes/<quiz_id>/attempts")
def submit_quiz_attempt(quiz_id: str, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    data = _json_object()
    unknown = sorted(set(data) - {"answers", "submission_id"})
    if unknown:
        raise ApiError(
            400,
            "invalid_request",
            f"Unknown field(s): {', '.join(unknown)}",
        )
    if "answers" not in data:
        raise ApiError(400, "invalid_request", "'answers' is required.")
    submission_key = _submission_key(data)

    quizzes = curriculum["quizzes"]
    quiz_row = next(
        (q for q in quizzes if (q.get("quiz_key") or str(q["id"])) == quiz_id), None
    )
    if quiz_row is None:
        raise ApiError(404, "quiz_not_found", f"Unknown quiz '{quiz_id}'")
    try:
        attempt = cloud_submit_quiz_attempt(
            user_id, str(quiz_row["id"]), data["answers"], submission_key,
            endterm=quiz_row.get("content_version") == "endterm-2027-v1",
        )
    except AuthApiError as exc:
        if exc.status_code == 409:
            raise ApiError(409, "idempotency_conflict", str(exc)) from exc
        raise ApiError(502, "quiz_submission_failed", str(exc)) from exc
    created = attempt.get("created", True)
    return jsonify(attempt), 201 if created else 200


@api.get("/quizzes/<quiz_id>/attempts")
@api.get("/programmes/<programme_id>/quizzes/<quiz_id>/attempts")
def list_quiz_attempts(quiz_id: str, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    quizzes = curriculum["quizzes"]
    quiz_row = next(
        (q for q in quizzes if (q.get("quiz_key") or str(q["id"])) == quiz_id), None
    )
    if quiz_row is None:
        raise ApiError(404, "quiz_not_found", f"Unknown quiz '{quiz_id}'")
    attempts = cloud_list_quiz_attempts(user_id, str(quiz_row["id"]))
    return jsonify(
        {"quiz_id": quiz_id, "count": len(attempts), "attempts": attempts}
    )


@api.get("/attempts/<path:attempt_id>")
@api.get("/programmes/<programme_id>/attempts/<path:attempt_id>")
def get_attempt(attempt_id: str, programme_id: str | None = None):
    _assigned_metadata(_cloud_user(), programme_id)
    raise ApiError(404, "attempt_not_found", "Attempt detail is only available through the quiz attempts list.")


@api.get("/projects")
@api.get("/programmes/<programme_id>/projects")
def list_projects(programme_id: str | None = None):
    programme = _assigned_metadata(_cloud_user(), programme_id)
    return jsonify(_project_list(programme))


def _project_list(programme):
    projects_raw = programme.get("projects") or []
    projects = []
    for project in projects_raw:
        projects.append(
            {
                "id": project.get("id", ""),
                "title": project.get("title", ""),
                "progress": {
                    "completed": 0,
                    "available": 0,
                    "total": 0,
                    "percent": 0,
                },
            }
        )
    return {"count": len(projects), "projects": projects}


@api.get("/projects/<project_id>")
@api.get("/programmes/<programme_id>/projects/<project_id>")
def get_project(project_id: str, programme_id: str | None = None):
    user_id, curriculum = _assigned_curriculum(programme_id)
    projects_raw = curriculum["programme"].get("projects") or []
    for project in projects_raw:
        if project.get("id") == project_id:
            return jsonify(
                {
                    "id": project.get("id", ""),
                    "title": project.get("title", ""),
                    "description": project.get("description", ""),
                    "progress": {
                        "completed": 0,
                        "available": 0,
                        "total": 0,
                        "percent": 0,
                    },
                }
            )
    raise ApiError(404, "project_not_found", f"Unknown project '{project_id}'")


# ---------------------------------------------------------------------------
# Small learner-facing question-bank resource registry
# ---------------------------------------------------------------------------


@api.get("/question-banks")
def list_question_banks_api():
    user_id = _cloud_user()
    banks = list_question_banks(user_id)
    return jsonify({"count": len(banks), "question_banks": banks})


@api.get("/question-banks/<bank_id>")
def get_question_bank_api(bank_id: str):
    user_id = _cloud_user()
    bank = get_question_bank(user_id, bank_id)
    if bank is None:
        raise ApiError(404, "question_bank_not_found", "Unknown question bank.")
    questions = bank.get("questions") or []
    question_payloads = []
    for q in questions:
        options = q.get("options") or []
        question_payloads.append(
            {
                "question_id": q.get("question_key") or str(q.get("id")),
                "type": q.get("question_type"),
                "prompt": q.get("prompt_markdown"),
                "options": [
                    {"id": o.get("id"), "text_md": o.get("text_md")}
                    for o in options
                ],
                "hint": q.get("hint_markdown"),
                "topics": q.get("topic_ids") or [],
                "week": q.get("week_number"),
                "difficulty": q.get("difficulty"),
            }
        )
    return jsonify(
        {
            "id": bank["id"],
            "title": bank["title"],
            "version": bank.get("source_version"),
            "source_path": None,
            "question_count": len(question_payloads),
            "questions": question_payloads,
            "weeks": _group_questions_by_week(question_payloads),
        }
    )


@api.post("/question-banks/check")
def check_question_bank_answer():
    data = _json_object()
    unknown = sorted(set(data) - {"bank_id", "question_id", "response"})
    if unknown:
        raise ApiError(400, "invalid_request", f"Unknown field(s): {', '.join(unknown)}")
    bank_id = data.get("bank_id")
    question_id = data.get("question_id")
    if not isinstance(bank_id, str) or not bank_id:
        raise ApiError(400, "invalid_request", "bank_id is required.")
    if not isinstance(question_id, str) or not question_id:
        raise ApiError(400, "invalid_request", "question_id is required.")
    response = data.get("response")
    try:
        result = check_question_bank_answer_cloud(
            _cloud_user(), bank_id, question_id, response
        )
    except AuthApiError as exc:
        if exc.status_code == 404:
            raise ApiError(404, "question_not_found", str(exc)) from exc
        raise ApiError(502, "check_failed", str(exc)) from exc
    return jsonify(result)


def check_question_bank_answer_cloud(
    user_id: str, bank_id: str, question_id: str, response: Any
) -> dict[str, Any]:
    return cloud_check_question_bank_answer(user_id, bank_id, question_id, response)

    answer = json.loads(question["answer_json"])
    response = data.get("response")
    correct = False

    if answer.get("type") == "options":
        expected = set(answer.get("option_ids", []))
        received = set(response if isinstance(response, list) else [])
        correct = received == expected
    elif answer.get("type") == "numeric":
        try:
            raw = str(response).strip().replace(",", "").replace("−", "-")
            value = float(raw)
            tolerance = float(answer.get("tolerance", 0))
            correct = abs(value - float(answer["value"])) <= tolerance
        except (TypeError, ValueError):
            correct = False
    elif answer.get("type") == "sql":
        reference = answer.get("reference_query")
        raw = str(response).strip() if isinstance(response, str) else ""
        if reference and raw:
            forbidden = ("insert", "update", "delete", "drop", "alter", "create", "replace", "pragma", "attach", "detach")
            normalized_raw = " ".join(raw.lower().split())
            normalized_reference = " ".join(str(reference).lower().split())
            if normalized_raw == normalized_reference:
                correct = True

    return jsonify({"correct": correct})


# ---------------------------------------------------------------------------
# Phase 4 account/session endpoints
# ---------------------------------------------------------------------------


@api.get("/account/session")
def account_session():
    return jsonify(account.session_response())


@api.post("/account/login")
def account_login():
    data = _json_object()
    unknown = sorted(set(data) - {"email", "password"})
    if unknown:
        raise ApiError(
            400, "invalid_request", f"Unknown field(s): {', '.join(unknown)}"
        )
    email = data.get("email")
    password = data.get("password")
    if (
        not isinstance(email, str)
        or not email.strip()
        or len(email.strip()) > 320
    ):
        raise ApiError(400, "invalid_request", "Enter your account email.")
    if not isinstance(password, str) or not password or len(password) > 1024:
        raise ApiError(400, "invalid_request", "Enter your account password.")
    return jsonify(account.login_response(email.strip(), password))


@api.post("/account/logout")
def account_logout():
    return jsonify(account.logout_response())


@api.patch("/account/profile")
def account_profile():
    data = _json_object()
    return jsonify(account.profile_response(data))


# ---------------------------------------------------------------------------
# Phase 6 shared dashboard and connection controls
# ---------------------------------------------------------------------------


def _signed_in_user_id() -> str:
    user_id = session.get(account.SESSION_USER_KEY)
    if not isinstance(user_id, str) or not user_id:
        raise account.AccountError(401, "not_signed_in", "Sign in to use shared learning.")
    return user_id


@api.get("/shared/dashboard")
def shared_dashboard():
    user_id = _signed_in_user_id()
    connection_id = request.args.get("connection_id")
    if connection_id is not None and (not connection_id.strip() or len(connection_id) > 64):
        raise ApiError(400, "invalid_request", "Invalid connection id.")
    return jsonify(account.get_service().get_shared_dashboard(
        user_id,
        connection_id=connection_id.strip() if connection_id else None,
    ))


@api.get("/shared/connections")
def shared_connections():
    user_id = _signed_in_user_id()
    client = account.api_client()
    from .sync.client import SyncApiClient
    sync_client = SyncApiClient(client)

    def operation(token: str):
        return sync_client.list_active_connections(token, user_id)

    return jsonify({"connections": account.sync_api_call(user_id, operation)})


@api.post("/shared/connections")
def shared_connection_request():
    user_id = _signed_in_user_id()
    data = _json_object()
    unknown = sorted(set(data) - {"partner_user_id"})
    if unknown:
        raise ApiError(400, "invalid_request", f"Unknown field(s): {', '.join(unknown)}")
    partner = data.get("partner_user_id")
    if not isinstance(partner, str) or not partner.strip():
        raise ApiError(400, "invalid_request", "partner_user_id is required.")
    return jsonify(account.request_connection(user_id, partner.strip()))


@api.post("/shared/connections/<connection_id>/respond")
def shared_connection_response(connection_id: str):
    user_id = _signed_in_user_id()
    data = _json_object()
    unknown = sorted(set(data) - {"accept"})
    if unknown:
        raise ApiError(400, "invalid_request", f"Unknown field(s): {', '.join(unknown)}")
    accept = data.get("accept")
    if not isinstance(accept, bool):
        raise ApiError(400, "invalid_request", "accept must be true or false.")
    return jsonify(account.respond_connection(user_id, connection_id, accept))


@api.post("/shared/connections/<connection_id>/revoke")
def shared_connection_revoke(connection_id: str):
    user_id = _signed_in_user_id()
    return jsonify(account.revoke_connection(user_id, connection_id))


@api.put("/shared/visibility")
@api.put("/shared/programmes/visibility")
@api.put("/shared/programmes/<programme_id>/visibility")
def shared_programme_visibility(programme_id: str | None = None):
    user_id = _signed_in_user_id()
    programme_id, cloud_id = _local_assignment(programme_id)
    data = _json_object()
    unknown = sorted(set(data) - {"connection_id", "shared"})
    if unknown:
        raise ApiError(400, "invalid_request", f"Unknown field(s): {', '.join(unknown)}")
    connection_id = data.get("connection_id")
    shared = data.get("shared")
    if not isinstance(connection_id, str) or not connection_id.strip():
        raise ApiError(400, "invalid_request", "connection_id is required.")
    if not isinstance(shared, bool):
        raise ApiError(400, "invalid_request", "shared must be true or false.")

    try:
        result = account.get_service().set_shared_visibility(
            user_id, programme_id=cloud_id, connection_id=connection_id.strip(), shared=shared
        )
    except SyncPermissionError as exc:
        raise ApiError(403, "sharing_denied", "Sharing was not authorized.") from exc
    outbox.set_programme_shared(db.get_db(), programme_id, shared)
    _wake_cloud_sync()
    return jsonify(result)


# ---------------------------------------------------------------------------
# Phase 5 outbound sync status and manual trigger
# ---------------------------------------------------------------------------


@api.get("/sync/status")
def sync_status():
    return jsonify(sync.get_service().status_payload())


@api.post("/sync/now")
def sync_now():
    service = sync.get_service()
    result = service.request_manual_sync()
    return jsonify(
        {
            "accepted": bool(result.get("accepted")),
            "mode": result.get("mode"),
            "result": result.get("result"),
            "status": service.status_payload(),
        }
    )


# ---------------------------------------------------------------------------
# Administrator-controlled learner curriculum assignments
# ---------------------------------------------------------------------------


def _admin_user_id() -> str:
    user_id = session.get(account.SESSION_USER_KEY)
    if not isinstance(user_id, str) or not user_id:
        raise account.AccountError(401, "not_signed_in", "Sign in to use this endpoint.")
    return user_id


@api.post("/admin/assignments")
def admin_assign_assignment():
    admin_user_id = _admin_user_id()
    data = _json_object()
    unknown = sorted(set(data) - {"owner_id", "programme_id"})
    if unknown:
        raise ApiError(
            400,
            "invalid_request",
            f"Unknown field(s): {', '.join(unknown)}",
        )
    owner_id = data.get("owner_id")
    programme_id = _programme_id(data.get("programme_id"))
    if not isinstance(owner_id, str) or not owner_id.strip():
        raise ApiError(400, "invalid_request", "'owner_id' is required.")
    result = account.admin_assign_programme(
        admin_user_id, owner_id.strip(), programme_id, current_app
    )
    return jsonify(result), 201


@api.delete("/admin/assignments")
def admin_remove_assignment_endpoint():
    admin_user_id = _admin_user_id()
    data = _json_object()
    unknown = sorted(set(data) - {"owner_id", "programme_id"})
    if unknown:
        raise ApiError(
            400,
            "invalid_request",
            f"Unknown field(s): {', '.join(unknown)}",
        )
    owner_id = data.get("owner_id")
    programme_id = _programme_id(data.get("programme_id"))
    if not isinstance(owner_id, str) or not owner_id.strip():
        raise ApiError(400, "invalid_request", "'owner_id' is required.")
    result = account.admin_remove_assignment(
        admin_user_id, owner_id.strip(), programme_id, current_app
    )
    return jsonify(result)
