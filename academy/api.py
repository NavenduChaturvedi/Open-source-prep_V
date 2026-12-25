"""JSON API for programme retrieval, scheduling, learning progress and quizzes.

Legacy ``/api/...`` routes always alias the built-in ``gsoc-academy``
programme.  Programme-scoped routes live under ``/api/programmes/<id>/...`` and
return the same payload shapes without exposing internal programme or sync
metadata.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path, PurePosixPath

from flask import Blueprint, current_app, jsonify, request, session

from . import account, db, learning, outbox, programmes, quiz, sync
from .content import (
    Activity,
    ContentValidationError,
    Day,
    Programme,
    Week,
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


@api.before_request
def enforce_account_csrf():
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


def _require_programme_known(programme_id: str) -> None:
    """Check registration without loading content.

    Legacy start-date and attempt endpoints worked without loading content;
    keep that behaviour for the built-in programme while still returning a
    clear 404 for an unknown scoped programme id.
    """
    if programme_id == DEFAULT_PROGRAMME_ID:
        return
    row = db.get_db().execute(
        "SELECT 1 FROM programmes WHERE id = ?", (programme_id,)
    ).fetchone()
    if row is None:
        raise ApiError(
            404, "programme_not_found", f"Unknown programme '{programme_id}'"
        )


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


def _request_date() -> date:
    raw = request.args.get("date")
    if raw is None:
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
    entries = programmes.list_programmes(current_app)
    return jsonify({"count": len(entries), "programmes": entries})


@api.get("/programmes/<programme_id>")
def get_programme_metadata(programme_id: str):
    for entry in programmes.list_programmes(current_app):
        if entry["id"] == programme_id:
            return jsonify(entry)
    raise ApiError(
        404, "programme_not_found", f"Unknown programme '{programme_id}'"
    )


@api.put("/programmes/<programme_id>/visibility")
def update_programme_visibility(programme_id: str):
    _require_programme_known(programme_id)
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
    programme_id = request.args.get("programme_id")
    if programme_id is not None:
        _require_programme_known(programme_id)
    summary = outbox.outbox_summary(
        db.get_db(), programme_id=programme_id
    )
    return jsonify(summary)


@api.get("/programme")
@api.get("/programmes/<programme_id>/programme")
def get_programme(programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    connection = db.get_db()
    start_date = learning.get_start_date(connection, programme.id)
    completed = learning.completed_activity_map(connection, programme.id)
    return jsonify(_programme_payload(programme, start_date, completed))


@api.get("/weeks/<int:week_number>")
@api.get("/programmes/<programme_id>/weeks/<int:week_number>")
def get_week(week_number: int, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    if week_number < 1 or week_number > len(programme.weeks):
        raise ApiError(404, "week_not_found", f"Unknown week '{week_number}'")
    week = programme.weeks[week_number - 1]
    completed = learning.completed_activity_map(db.get_db(), programme.id)
    return jsonify(_week_payload(programme, week, completed))


@api.get("/days/<int:day_number>")
@api.get("/programmes/<programme_id>/days/<int:day_number>")
def get_day(day_number: int, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    found = (
        programme.find_day(day_number)
        if 1 <= day_number <= programme.total_days
        else None
    )
    if found is None:
        raise ApiError(404, "day_not_found", f"Unknown day '{day_number}'")
    week, day = found
    completed = learning.completed_activity_map(db.get_db(), programme.id)
    return jsonify(_day_payload(programme, week, day, completed))


@api.get("/activities/<activity_id>")
@api.get("/programmes/<programme_id>/activities/<activity_id>")
def get_activity(activity_id: str, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    found = learning.find_activity(programme, activity_id)
    if found is None:
        raise ApiError(
            404, "activity_not_found", f"Unknown activity '{activity_id}'"
        )
    week, _day, activity = found
    completed = learning.completed_activity_map(db.get_db(), programme.id)
    payload = _activity_payload(programme, activity, completed)
    content = None
    if week.is_ready and activity.file is not None:
        content = _read_markdown(activity.file, programme.id)
    payload["content"] = content
    return jsonify(payload)


@api.get("/settings/start-date")
@api.get("/programmes/<programme_id>/settings/start-date")
def read_start_date(programme_id: str = DEFAULT_PROGRAMME_ID):
    _require_programme_known(programme_id)
    start_date = learning.get_start_date(db.get_db(), programme_id)
    return jsonify({"start_date": start_date.isoformat() if start_date else None})


@api.put("/settings/start-date")
@api.put("/programmes/<programme_id>/settings/start-date")
def update_start_date(programme_id: str = DEFAULT_PROGRAMME_ID):
    _require_programme_known(programme_id)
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
        start_date = learning.set_start_date(
            db.get_db(), data["start_date"], programme_id
        )
    except ValueError as exc:
        raise ApiError(400, "invalid_start_date", str(exc)) from exc
    return jsonify({"start_date": start_date.isoformat()})


@api.get("/today")
@api.get("/programmes/<programme_id>/today")
def get_today(programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    connection = db.get_db()
    start_date = _require_start_date(programme.id)
    on_date = _request_date()
    schedule = learning.resolve_schedule(programme, start_date, on_date)
    day_payload = None
    if schedule.day is not None and schedule.week is not None:
        completed = learning.completed_activity_map(connection, programme.id)
        day_payload = _day_payload(
            programme, schedule.week, schedule.day, completed
        )
    return jsonify(
        {
            "date": on_date.isoformat(),
            "start_date": start_date.isoformat(),
            "status": schedule.status,
            "day_number": schedule.day_number,
            "day": day_payload,
        }
    )


@api.get("/catch-up")
@api.get("/programmes/<programme_id>/catch-up")
def get_catch_up(programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    connection = db.get_db()
    start_date = _require_start_date(programme.id)
    on_date = _request_date()
    current_day = learning.scheduled_day_number(start_date, on_date)
    through_day = min(max(current_day - 1, 0), programme.total_days)
    items = learning.catch_up_activities(
        connection, programme, start_date, on_date
    )
    completed = learning.completed_activity_map(connection, programme.id)
    activities = [
        {
            "day_title": item.day.title,
            **_activity_payload(programme, item.activity, completed),
        }
        for item in items
    ]
    return jsonify(
        {
            "date": on_date.isoformat(),
            "start_date": start_date.isoformat(),
            "through_day": through_day,
            "count": len(activities),
            "activities": activities,
        }
    )


@api.post("/activities/<activity_id>/complete")
@api.post("/programmes/<programme_id>/activities/<activity_id>/complete")
def complete_activity(activity_id: str, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    connection = db.get_db()
    try:
        _week, _day, activity, completed_at, _created = learning.complete_activity(
            connection, programme, activity_id
        )
    except learning.ActivityNotFoundError as exc:
        raise ApiError(404, "activity_not_found", str(exc)) from exc
    except learning.QuizActivityRequiresSubmissionError as exc:
        raise ApiError(409, "quiz_submission_required", str(exc)) from exc
    except learning.ActivityNotCompletableError as exc:
        raise ApiError(409, "activity_not_available", str(exc)) from exc
    if _created:
        _wake_cloud_sync()
    payload = _activity_payload(
        programme, activity, {activity.id: completed_at}
    )
    return jsonify(payload)


@api.delete("/activities/<activity_id>/complete")
@api.delete("/programmes/<programme_id>/activities/<activity_id>/complete")
def undo_activity(activity_id: str, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    connection = db.get_db()
    try:
        _week, _day, activity, _removed = learning.undo_activity(
            connection, programme, activity_id
        )
    except learning.ActivityNotFoundError as exc:
        raise ApiError(404, "activity_not_found", str(exc)) from exc
    except learning.QuizActivityRequiresSubmissionError as exc:
        raise ApiError(409, "quiz_submission_required", str(exc)) from exc
    except learning.ActivityNotCompletableError as exc:
        raise ApiError(409, "activity_not_available", str(exc)) from exc
    if _removed:
        _wake_cloud_sync()
    return jsonify(_activity_payload(programme, activity, {}))


@api.get("/quizzes/<quiz_id>")
@api.get("/programmes/<programme_id>/quizzes/<quiz_id>")
def get_quiz(quiz_id: str, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    found = quiz.find_ready_quiz(programme, quiz_id)
    if found is None:
        raise ApiError(404, "quiz_not_found", f"Unknown quiz '{quiz_id}'")
    week, day, activity, quiz_model = found
    return jsonify(quiz.quiz_taking_payload(week, day, activity, quiz_model))


@api.post("/quizzes/<quiz_id>/attempts")
@api.post("/programmes/<programme_id>/quizzes/<quiz_id>/attempts")
def submit_quiz_attempt(quiz_id: str, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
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

    try:
        attempt, created = quiz.submit_attempt(
            db.get_db(),
            programme,
            quiz_id,
            data["answers"],
            submission_key=submission_key,
        )
    except quiz.QuizNotFoundError as exc:
        raise ApiError(404, "quiz_not_found", str(exc)) from exc
    except quiz.AnswerValidationError as exc:
        raise ApiError(400, "invalid_answers", str(exc)) from exc
    except quiz.IdempotencyConflictError as exc:
        raise ApiError(409, "idempotency_conflict", str(exc)) from exc
    if created:
        _wake_cloud_sync()
    return jsonify(attempt), 201 if created else 200


@api.get("/quizzes/<quiz_id>/attempts")
@api.get("/programmes/<programme_id>/quizzes/<quiz_id>/attempts")
def list_quiz_attempts(quiz_id: str, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    if quiz.find_ready_quiz(programme, quiz_id) is None:
        raise ApiError(404, "quiz_not_found", f"Unknown quiz '{quiz_id}'")
    attempts = quiz.list_attempts(db.get_db(), quiz_id, programme.id)
    return jsonify(
        {"quiz_id": quiz_id, "count": len(attempts), "attempts": attempts}
    )


@api.get("/attempts/<int:attempt_id>")
@api.get("/programmes/<programme_id>/attempts/<int:attempt_id>")
def get_attempt(attempt_id: int, programme_id: str = DEFAULT_PROGRAMME_ID):
    _require_programme_known(programme_id)
    attempt = quiz.get_attempt(db.get_db(), attempt_id, programme_id)
    if attempt is None:
        raise ApiError(
            404, "attempt_not_found", f"Unknown attempt '{attempt_id}'"
        )
    return jsonify(attempt)


@api.get("/projects")
@api.get("/programmes/<programme_id>/projects")
def list_projects(programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    completed = learning.completed_activity_map(db.get_db(), programme.id)
    projects = learning.project_progress(programme, completed)
    return jsonify({"count": len(projects), "projects": projects})


@api.get("/projects/<project_id>")
@api.get("/programmes/<programme_id>/projects/<project_id>")
def get_project(project_id: str, programme_id: str = DEFAULT_PROGRAMME_ID):
    programme = _get_programme(programme_id)
    completed = learning.completed_activity_map(db.get_db(), programme.id)
    for project in learning.project_progress(programme, completed):
        if project["id"] == project_id:
            return jsonify(project)
    raise ApiError(404, "project_not_found", f"Unknown project '{project_id}'")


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


def _get_cloud_programme_id(programme_id: str) -> str:
    row = db.get_db().execute(
        "SELECT cloud_programme_id FROM programmes WHERE id = ?",
        (programme_id,),
    ).fetchone()
    cloud_id = row["cloud_programme_id"] if row is not None else None
    if not isinstance(cloud_id, str) or not cloud_id:
        raise ApiError(
            409,
            "cloud_programme_not_ready",
            "Share this programme after it has been uploaded to the cloud.",
        )
    return cloud_id


@api.get("/shared/dashboard")
def shared_dashboard():
    user_id = _signed_in_user_id()
    connection_id = request.args.get("connection_id")
    if connection_id is not None and (not connection_id.strip() or len(connection_id) > 64):
        raise ApiError(400, "invalid_request", "Invalid connection id.")
    return jsonify(account.get_shared_dashboard(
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


@api.put("/shared/programmes/<programme_id>/visibility")
def shared_programme_visibility(programme_id: str):
    user_id = _signed_in_user_id()
    _require_programme_known(programme_id)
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

    # Update local preference first so the worker and UI remain consistent,
    # then confirm server visibility. The server remains authoritative.
    outbox.set_programme_shared(db.get_db(), programme_id, shared)
    result = account.set_shared_visibility(
        user_id,
        programme_id=_get_cloud_programme_id(programme_id),
        connection_id=connection_id.strip(),
        shared=shared,
    )
    if sync and hasattr(sync, "get_service"):
        try:
            sync.get_service().wake()
        except Exception:
            pass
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
