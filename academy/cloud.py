"""Cloud-backed content and progress adapter for the original Flask frontend.

Signed-in requests use the user's Supabase JWT and PostgREST/RPC endpoints.
Runtime data is never fetched from or persisted to SQLite.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import date
from typing import Any

from flask import session

from . import account
from .auth_client import AuthApiError, AuthProtocolError


def signed_in_user_id() -> str | None:
    user_id = session.get(account.SESSION_USER_KEY)
    return user_id if isinstance(user_id, str) and user_id else None


def cloud_call(user_id: str, operation):
    """Execute a PostgREST operation with signed-in token refresh/401 retry."""
    return account.get_service().sync_api_call(user_id, operation)


def list_programmes(user_id: str) -> list[dict[str, Any]]:
    client = account.get_service().api_client()

    def operation(token: str):
        rows = client.api_request(
            token,
            "GET",
            "/rest/v1/programmes",
            params={
                "select": "id,client_key,title,description,total_days,total_activities,days_per_week,daily_minutes,projects",
                "order": "created_at.asc",
            },
        )
        if not isinstance(rows, list):
            raise AuthProtocolError()
        return rows

    return cloud_call(user_id, operation)


def get_cloud_programme(user_id: str, programme_id: str) -> dict[str, Any] | None:
    client = account.get_service().api_client()

    def operation(token: str):
        rows = client.api_request(
            token,
            "GET",
            "/rest/v1/programmes",
            params={
                "select": "id,client_key,title,description,total_days,total_activities,days_per_week,daily_minutes,projects",
                "id": f"eq.{programme_id}",
            },
        )
        if not isinstance(rows, list):
            raise AuthProtocolError()
        return rows[0] if rows else None

    return cloud_call(user_id, operation)


def _require_assigned_programme(
    user_id: str, programme_id: str
) -> dict[str, Any] | None:
    """Return the assigned programme row if the learner is assigned to it.

    Returns None when the learner has no assignment to ``programme_id``.
    RLS on ``learner_curriculum_assignments`` guarantees a learner can only
    see their own rows, so a returned row is proof of assignment.
    """
    client = account.get_service().api_client()

    def operation(token: str):
        rows = client.api_request(
            token,
            "GET",
            "/rest/v1/learner_curriculum_assignments",
            params={
                "select": "programme_id",
                "owner_id": f"eq.{user_id}",
                "programme_id": f"eq.{programme_id}",
            },
        )
        if not isinstance(rows, list):
            raise AuthProtocolError()
        return rows

    rows = cloud_call(user_id, operation)
    if not any(row.get("programme_id") == programme_id for row in rows):
        return None
    programme = get_cloud_programme(user_id, programme_id)
    return programme if programme and programme.get("id") == programme_id else None


def cloud_list_assigned_programmes(user_id: str) -> list[dict[str, Any]]:
    """Return all programmes assigned to the authenticated learner.

    Uses the security-definer RPC so the result is filtered to the caller's
    own assignments and joined with programme metadata.
    """
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/get_learner_assigned_programmes",
            json_body={},
        )
        if not isinstance(result, list):
            raise AuthProtocolError()
        return result

    return cloud_call(user_id, operation)


# Limit fan-out across concurrent page loads in each worker process.
_reads = ThreadPoolExecutor(max_workers=8, thread_name_prefix="curriculum")


def list_curriculum(
    user_id: str, programme: dict[str, Any], *,
    include_bodies: bool = True, activity_key: str | None = None,
) -> dict[str, Any]:
    """Read independent tables only after the caller has verified assignment."""
    client = account.get_service().api_client()
    scope = {"programme_id": f"eq.{programme['id']}"}
    fields = "id,week_id,activity_key,day_number,title,activity_type,estimated_minutes,day_title,day_goal"
    endterm = programme.get("client_key") == "iitm-mad1-dbms-endterm-2027-01-10"
    if endterm:
        fields += ",references_json"
    if include_bodies and not activity_key:
        fields += ",body_markdown"

    def operation(token: str):
        def read(table, columns, **params):
            rows = client.api_request(token, "GET", "/rest/v1/" + table,
                                      params={"select": columns, **params})
            if not isinstance(rows, list):
                raise AuthProtocolError()
            return rows

        jobs = [
            _reads.submit(read, "programme_weeks", "id,week_number,title,theme,objectives,status",
                          **scope, order="week_number.asc"),
            _reads.submit(read, "activities", fields, **scope, order="day_number.asc"),
            _reads.submit(read, "activity_progress", "activity_id,completed,completed_at",
                          owner_id=f"eq.{user_id}", completed="eq.true"),
            _reads.submit(read, "curriculum_quizzes",
                          "id,activity_id,quiz_key,title,pass_percentage,content_version", **scope),
        ]
        body_job = None
        if include_bodies and activity_key:
            body_job = _reads.submit(read, "activities", "activity_key,body_markdown",
                                     **scope, activity_key=f"eq.{activity_key}")
        weeks, activities, progress, quizzes = (job.result() for job in jobs)
        if body_job:
            bodies = {r["activity_key"]: r.get("body_markdown") for r in body_job.result()}
            for item in activities:
                if item["activity_key"] == activity_key:
                    item["body_markdown"] = bodies.get(activity_key)
        if endterm:
            activities.sort(key=lambda row: (row["day_number"], row["references_json"][0]["session_order"]))
        activity_ids = {row["id"] for row in activities}
        return {
            "programme": programme,
            "weeks": weeks,
            "activities": activities,
            "progress": [row for row in progress if row["activity_id"] in activity_ids],
            "quizzes": quizzes,
        }

    return cloud_call(user_id, operation)


def read_start_date(user_id: str, programme_id: str) -> date | None:
    client = account.get_service().api_client()

    def operation(token: str):
        value = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/get_learner_start_date",
            json_body={"p_programme_id": programme_id},
        )
        if value is None:
            return None
        if not isinstance(value, str):
            raise AuthProtocolError()
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise AuthProtocolError() from exc

    try:
        return cloud_call(user_id, operation)
    except AuthApiError:
        # Pre-migration projects do not yet have the RPC. Signed-out/local mode
        # remains authoritative until the migration is applied.
        return None


def set_start_date(user_id: str, programme_id: str, value: date) -> date:
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/set_learner_start_date",
            json_body={"p_programme_id": programme_id, "p_start_date": value.isoformat()},
        )
        if not isinstance(result, str):
            raise AuthProtocolError()
        return date.fromisoformat(result)

    return cloud_call(user_id, operation)


def list_question_banks(user_id: str) -> list[dict[str, Any]]:
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/list_question_banks",
            json_body={},
        )
        if isinstance(result, list):
            return result
        if isinstance(result, dict):
            return [result]
        raise AuthProtocolError()

    return cloud_call(user_id, operation)


def get_question_bank(user_id: str, bank_id: str) -> dict[str, Any]:
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/get_question_bank",
            json_body={"p_bank_id": bank_id},
        )
        if not isinstance(result, dict):
            raise AuthProtocolError()
        return result

    return cloud_call(user_id, operation)


def check_question_bank_answer(user_id: str, bank_id: str, question_id: str, response: Any) -> dict[str, Any]:
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/check_question_bank_answer",
            json_body={
                "p_bank_id": bank_id,
                "p_question_key": question_id,
                "p_response": response,
            },
        )
        if not isinstance(result, dict):
            raise AuthProtocolError()
        return result

    return cloud_call(user_id, operation)


def get_quiz(user_id: str, quiz_id: str, *, endterm: bool = False) -> dict[str, Any]:
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/get_endterm_quiz" if endterm else "/rest/v1/rpc/get_curriculum_quiz",
            json_body={"p_quiz_id": quiz_id},
        )
        if not isinstance(result, dict):
            raise AuthProtocolError()
        return result

    return cloud_call(user_id, operation)


def submit_quiz_attempt(user_id: str, quiz_id: str, answers: dict[str, Any], submission_key: str | None, *, endterm: bool = False) -> dict[str, Any]:
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/submit_endterm_quiz_attempt" if endterm else "/rest/v1/rpc/submit_curriculum_quiz_attempt",
            json_body={
                "p_quiz_id": quiz_id,
                "p_answers": answers,
                "p_submission_key": submission_key,
            },
        )
        if not isinstance(result, dict):
            raise AuthProtocolError()
        return result

    return cloud_call(user_id, operation)


def quiz_history_summary(user_id: str, quizzes: list[dict[str, Any]]) -> dict[str, list]:
    """Fetch only scorecard fields for quizzes in the verified programme."""
    client = account.get_service().api_client()
    keys = {str(q["id"]): q.get("quiz_key") or str(q["id"]) for q in quizzes}

    def operation(token: str):
        result = {key: [] for key in keys.values()}
        ids = list(keys)
        # Bound both the URL length and page size for large programmes.
        for index in range(0, len(ids), 50):
            batch = ids[index:index + 50]
            offset = 0
            while True:
                rows = client.api_request(token, "GET", "/rest/v1/curriculum_quiz_attempts", params={
                    "owner_id": f"eq.{user_id}",
                    "quiz_id": "in.(" + ",".join(batch) + ")",
                    "select": "quiz_id,submitted_at,score,max_score,percentage:result->percentage,passed:result->passed",
                    "order": "submitted_at.desc,id.desc",
                    "limit": "500", "offset": str(offset),
                })
                if not isinstance(rows, list):
                    raise AuthProtocolError()
                for row in rows:
                    if row["quiz_id"] in batch:
                        result[keys[row["quiz_id"]]].append({
                            field: row.get(field) for field in
                            ("submitted_at", "score", "max_score", "percentage", "passed")
                        })
                if len(rows) < 500:
                    break
                offset += len(rows)
        return result

    return cloud_call(user_id, operation)


def list_quiz_attempts(user_id: str, quiz_id: str) -> list[dict[str, Any]]:
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/rpc/list_curriculum_quiz_attempts",
            json_body={"p_quiz_id": quiz_id},
        )
        if not isinstance(result, list):
            raise AuthProtocolError()
        return result

    return cloud_call(user_id, operation)


def upsert_activity_progress(
    user_id: str, activity_id: str, completed: bool, completed_at: str | None
) -> dict[str, Any]:
    client = account.get_service().api_client()

    def operation(token: str):
        result = client.api_request(
            token,
            "POST",
            "/rest/v1/activity_progress",
            params={"on_conflict": "owner_id,activity_id"},
            json_body={
                "owner_id": user_id,
                "activity_id": activity_id,
                "completed": completed,
                "completed_at": completed_at,
            },
            prefer="resolution=merge-duplicates,return=representation",
        )
        if isinstance(result, list):
            return result[0] if result else {}
        if isinstance(result, dict):
            return result
        raise AuthProtocolError()

    return cloud_call(user_id, operation)

