from __future__ import annotations

import json
import threading
import uuid
from pathlib import Path
from typing import Any

import httpx

from academy import create_app
from academy.cloud_import import build_import_payload
from academy.content import MARKDOWN_ACTIVITY_TYPES, QUESTION_TYPES, validate_content


CONTENT_DIR = Path(__file__).resolve().parent.parent / "content"

BASE_URL = "https://academy-test.supabase.co"
PUBLIC_KEY = "sb_publishable_test_key"
CURRICULUM_OWNER = "c2734f88-6b53-482a-8b51-6ecdef868dc9"
QUESTION_OWNER = "2e96642d-e75c-4114-9fa0-b969c9b68983"


class FakeCredentialStore:
    def __init__(self) -> None:
        self.tokens: dict[str, str] = {}

    def check_available(self) -> None:
        return None

    def set_refresh_token(self, user_id: str, token: str) -> None:
        self.tokens[user_id] = token

    def get_refresh_token(self, user_id: str) -> str | None:
        return self.tokens.get(user_id)

    def delete_refresh_token(self, user_id: str) -> None:
        self.tokens.pop(user_id, None)


class FakeCurriculumCloud:
    """Compact fake Supabase transport for shared-curriculum API tests."""

    def __init__(self) -> None:
        self.payload = build_import_payload(
            navendu_owner_id=QUESTION_OWNER,
            vaishnavi_owner_id=CURRICULUM_OWNER,
        )
        self.users: dict[str, dict[str, str]] = {}
        self.profiles: dict[str, dict[str, object]] = {}
        self.devices: dict[str, dict[str, dict[str, object]]] = {}
        self.access_tokens: dict[str, str] = {}
        self.refresh_tokens: dict[str, str] = {}
        self.progress: dict[str, dict[str, dict[str, object]]] = {}
        self.quiz_attempts: dict[str, dict[str, list[dict[str, object]]]] = {}
        self.assignments: dict[str, set[str]] = {}
        self.lock = threading.RLock()

    def add_user(self, email: str, password: str) -> str:
        user_id = str(uuid.uuid4())
        self.users[email] = {"id": user_id, "email": email, "password": password}
        self.progress[user_id] = {}
        self.quiz_attempts[user_id] = {}
        return user_id

    @staticmethod
    def _json(status: int, payload: object) -> httpx.Response:
        return httpx.Response(status, json=payload)

    def _issue_tokens_locked(self, email: str) -> dict[str, object]:
        user = self.users[email]
        access = "access_" + uuid.uuid4().hex
        refresh = "refresh_" + uuid.uuid4().hex
        self.access_tokens[access] = user["id"]
        self.refresh_tokens[refresh] = email
        return {
            "access_token": access,
            "refresh_token": refresh,
            "token_type": "bearer",
            "expires_in": 3600,
            "user": {"id": user["id"], "email": email},
        }

    def handle(self, request: httpx.Request) -> httpx.Response:
        path = request.url.path
        query = dict(request.url.params)
        body: dict[str, object] = {}
        if request.content:
            try:
                parsed = json.loads(request.content.decode("utf-8"))
                if isinstance(parsed, dict):
                    body = parsed
            except Exception:
                body = {}

        with self.lock:
            if path == "/auth/v1/token" and request.method == "POST":
                grant = query.get("grant_type")
                if grant == "password":
                    email = str(body.get("email", ""))
                    password = str(body.get("password", ""))
                    user = self.users.get(email)
                    if user is None or user["password"] != password:
                        return self._json(400, {"code": "invalid_credentials", "message": "Invalid login"})
                    return self._json(200, self._issue_tokens_locked(email))
                if grant == "refresh_token":
                    refresh = body.get("refresh_token")
                    email = self.refresh_tokens.get(str(refresh))
                    if email is None:
                        return self._json(400, {"code": "invalid_grant", "message": "Invalid Refresh Token"})
                    return self._json(200, self._issue_tokens_locked(email))
                return self._json(400, {"code": "unsupported_grant_type"})

            if path == "/auth/v1/logout":
                return httpx.Response(204)

            authorization = request.headers.get("Authorization", "")
            token = authorization[len("Bearer ") :] if authorization.startswith("Bearer ") else ""
            user_id = self.access_tokens.get(token)
            if user_id is None:
                return self._json(401, {"message": "JWT expired"})

            if path == "/rest/v1/profiles":
                if request.method == "GET":
                    profile = self.profiles.get(user_id)
                    return self._json(200, [dict(profile)] if profile else [])
                if request.method == "POST":
                    profile = {
                        "user_id": user_id,
                        "display_name": str(body.get("display_name") or "Learner").strip(),
                        "timezone": body.get("timezone", "Asia/Kolkata"),
                        "daily_goal_minutes": body.get("daily_goal_minutes", 90),
                    }
                    self.profiles[user_id] = profile
                    return self._json(201, [dict(profile)])

            if path == "/rest/v1/rpc/register_device" and request.method == "POST":
                device_id = str(body.get("p_device_id"))
                record = {
                    "id": device_id,
                    "name": str(body.get("p_name", "Test Device")),
                    "platform": str(body.get("p_platform", "windows")),
                    "client_version": body.get("p_client_version"),
                    "is_primary": True,
                    "created_at": "2026-12-28T00:00:00Z",
                    "last_seen_at": "2026-12-28T00:00:00Z",
                }
                self.devices.setdefault(user_id, {})[device_id] = record
                return self._json(200, record)

            if path == "/rest/v1/programmes" and request.method == "GET":
                return self._json(200, [dict(row) for row in self.payload["programmes"]])
            if path == "/rest/v1/learner_curriculum_assignments" and request.method == "GET":
                owner_id = query.get("owner_id", "")
                programme_id = query.get("programme_id", "")
                rows = []
                for pid in self.assignments.get(owner_id, set()):
                    if programme_id and pid != programme_id:
                        continue
                    rows.append({"owner_id": owner_id, "programme_id": pid})
                return self._json(200, rows)
            if path == "/rest/v1/rpc/get_learner_assigned_programmes" and request.method == "POST":
                programmes = []
                for pid in self.assignments.get(user_id, set()):
                    for row in self.payload["programmes"]:
                        if row["id"] == pid:
                            programmes.append(dict(row))
                            break
                for p in programmes:
                    p["assigned_at"] = "2026-12-29T00:00:00Z"
                return self._json(200, programmes)
            if path == "/rest/v1/programme_weeks" and request.method == "GET":
                return self._json(200, [dict(row) for row in self.payload["programme_weeks"]])
            if path == "/rest/v1/activities" and request.method == "GET":
                return self._json(200, [dict(row) for row in self.payload["activities"]])
            if path == "/rest/v1/activity_progress" and request.method == "GET":
                rows = [dict(row) for row in self.progress[user_id].values() if row.get("completed")]
                return self._json(200, rows)
            if path == "/rest/v1/curriculum_quizzes" and request.method == "GET":
                return self._json(200, [dict(row) for row in self.payload["curriculum_quizzes"]])
            if path == "/rest/v1/rpc/get_learner_start_date" and request.method == "POST":
                return self._json(200, None)

            if path == "/rest/v1/rpc/get_curriculum_quiz" and request.method == "POST":
                quiz_id = str(body.get("p_quiz_id", ""))
                quiz = next((row for row in self.payload["curriculum_quizzes"] if row["id"] == quiz_id), None)
                if quiz is None:
                    return self._json(404, {"message": "quiz_not_found"})
                questions = [{
                    "id": row["question_key"],
                    "question_key": row["question_key"],
                    "question_type": row["question_type"],
                    "prompt": row["prompt"],
                    "points": row["points"],
                    "options": row["options"],
                } for row in self.payload["curriculum_quiz_questions"] if row["quiz_id"] == quiz_id]
                return self._json(200, {
                    "id": quiz_id,
                    "title": quiz["title"],
                    "pass_percentage": quiz["pass_percentage"],
                    "activity_id": quiz["activity_id"],
                    "questions": questions,
                })

            if path == "/rest/v1/rpc/submit_curriculum_quiz_attempt" and request.method == "POST":
                quiz_id = str(body.get("p_quiz_id", ""))
                answers = body.get("p_answers")
                if not isinstance(answers, dict):
                    return self._json(400, {"message": "invalid_answers"})
                quiz = next((row for row in self.payload["curriculum_quizzes"] if row["id"] == quiz_id), None)
                if quiz is None:
                    return self._json(404, {"message": "quiz_not_found"})
                questions = [row for row in self.payload["curriculum_quiz_questions"] if row["quiz_id"] == quiz_id]
                score = sum(
                    int(row["points"])
                    for row in questions
                    if answers.get(row["question_key"]) == row["answer"].get("value")
                )
                max_score = sum(int(row["points"])
                                for row in questions)
                percentage = round(score * 100 / max_score, 2) if max_score else 0
                passed = score * 100 >= int(quiz["pass_percentage"]) * max_score
                attempt = {
                    "id": str(uuid.uuid4()),
                    "quiz_id": quiz_id,
                    "submitted_at": "2026-12-28T00:00:00Z",
                    "score": score,
                    "max_score": max_score,
                    "percentage": percentage,
                    "passed": passed,
                    "pass_percentage": quiz["pass_percentage"],
                    "questions": [],
                    "answers": answers,
                    "created": True,
                }
                self.quiz_attempts[user_id].setdefault(quiz_id, []).append(attempt)
                self.progress[user_id][quiz["activity_id"]] = {
                    "activity_id": quiz["activity_id"],
                    "completed": True,
                    "completed_at": "2026-12-28T00:00:00Z",
                }
                return self._json(200, attempt)

            if path == "/rest/v1/rpc/list_curriculum_quiz_attempts" and request.method == "POST":
                quiz_id = str(body.get("p_quiz_id", ""))
                attempts = self.quiz_attempts[user_id].get(quiz_id, [])
                return self._json(200, [dict(row) for row in reversed(attempts)])

            return self._json(404, {"message": "not found"})


def _load_programme():
    result = validate_content(CONTENT_DIR)
    assert result.ok, "\n".join(str(issue) for issue in result.errors)
    assert result.programme is not None
    return result


def test_real_curriculum_is_fully_integrated() -> None:
    result = _load_programme()
    programme = result.programme

    assert len(programme.weeks) == 12
    assert [week.week for week in programme.weeks] == list(range(1, 13))
    assert [week.status for week in programme.weeks] == ["ready"] * 10 + [
        "outline",
        "outline",
    ]
    assert [week.days[0].day for week in programme.weeks] == [
        1,
        8,
        15,
        22,
        29,
        36,
        43,
        50,
        57,
        64,
        71,
        78,
    ]
    assert [week.days[-1].day for week in programme.weeks] == [
        7,
        14,
        21,
        28,
        35,
        42,
        49,
        56,
        63,
        70,
        77,
        84,
    ]
    assert all(len(week.days) == 7 for week in programme.weeks)

    all_days = [day for week in programme.weeks for day in week.days]
    assert [day.day for day in all_days] == list(range(1, 85))

    activities = programme.activities
    activity_ids = [activity.id for activity in activities]
    assert len(activity_ids) == 233
    assert len(set(activity_ids)) == len(activity_ids)
    assert all(activity.minutes > 0 for activity in activities)

    ready_activities = [
        activity
        for week in programme.weeks
        if week.is_ready
        for day in week.days
        for activity in day.activities
    ]
    outline_activities = [
        activity
        for week in programme.weeks
        if not week.is_ready
        for day in week.days
        for activity in day.activities
    ]
    assert len(ready_activities) == 219
    assert len(outline_activities) == 14
    assert all(activity.type in MARKDOWN_ACTIVITY_TYPES for activity in outline_activities)
    assert all(activity.file is None and activity.quiz is None for activity in outline_activities)
    assert all(not activity.id.endswith("-outline") for activity in ready_activities)

    quiz_activities = [activity for activity in activities if activity.type == "quiz"]
    assert len(quiz_activities) == 10
    assert all(activity.week <= 10 for activity in quiz_activities)
    assert all(activity.quiz is not None for activity in quiz_activities)

    warnings = [str(issue) for issue in result.warnings]
    assert warnings == [
        "weeks/week-01/week.json.days[6]: Day 7 plans 100 minutes; target is 90.",
        "weeks/week-02/week.json.days[6]: Day 14 plans 100 minutes; target is 90.",
        "weeks/week-03/week.json.days[6]: Day 21 plans 100 minutes; target is 90.",
        "weeks/week-04/week.json.days[6]: Day 28 plans 100 minutes; target is 90.",
    ]


def test_week_10_canonical_structure() -> None:
    result = _load_programme()
    week = result.programme.weeks[9]
    assert [day.day for day in week.days] == list(range(64, 71))

    activities = [activity for day in week.days for activity in day.activities]
    assert len(activities) == 22
    assert sum(day.planned_minutes for day in week.days) == 630

    quiz_activity = next(activity for activity in activities if activity.type == "quiz")
    quiz = quiz_activity.quiz
    assert quiz is not None
    assert quiz.id == "gsoc-week-10-review"
    assert quiz.pass_percentage == 70
    assert len(quiz.questions) == 21
    assert [question.id for question in quiz.questions] == [
        f"w10-q{number:02d}" for number in range(1, 22)
    ]
    assert all(question.points == 1 for question in quiz.questions)

    week_dir = CONTENT_DIR / "weeks" / "week-10"
    for day_number in range(1, 8):
        lesson = week_dir / f"day-{day_number:02d}.md"
        assert lesson.is_file()
        assert "**Session target:** 90 minutes" in lesson.read_text(encoding="utf-8")
    assert (week_dir / "resources.md").is_file()


def test_real_ready_quizzes_are_compatible_with_the_quiz_engine() -> None:
    result = _load_programme()
    programme = result.programme

    quizzes = [
        activity.quiz
        for activity in programme.activities
        if activity.type == "quiz" and activity.quiz is not None
    ]
    assert [quiz.id for quiz in quizzes] == [
        f"gsoc-week-{week:02d}-review" for week in range(1, 11)
    ]
    assert len({quiz.id for quiz in quizzes}) == 10

    total_questions = 0
    for week_number, quiz in enumerate(quizzes, start=1):
        assert quiz.pass_percentage in range(1, 101)
        assert len(quiz.questions) == 21
        assert len({question.id for question in quiz.questions}) == len(quiz.questions)
        assert sum(question.points for question in quiz.questions) > 0
        for question in quiz.questions:
            assert question.type in QUESTION_TYPES
            assert question.points >= 1
            assert question.prompt.strip()
            assert question.explanation.strip()

            if question.type in {"single_choice", "multi_choice"}:
                option_ids = [option.id for option in question.options]
                assert len(option_ids) >= 2
                assert len(set(option_ids)) == len(option_ids)
                if question.type == "single_choice":
                    assert isinstance(question.answer, str)
                    assert question.answer in option_ids
                    assert not question.accepted_answers
                else:
                    assert isinstance(question.answer, tuple)
                    assert question.answer
                    assert len(set(question.answer)) == len(question.answer)
                    assert all(item in option_ids for item in question.answer)
                    assert not question.accepted_answers
            elif question.type == "true_false":
                assert isinstance(question.answer, bool)
                assert not question.options
                assert not question.accepted_answers
            else:
                assert question.answer is None
                assert not question.options
                assert question.accepted_answers

        if week_number in {5, 6}:
            assert {question.type for question in quiz.questions} == QUESTION_TYPES
        total_questions += len(quiz.questions)

    assert total_questions == 210

    question_types = {
        question.type
        for quiz in quizzes
        for question in quiz.questions
    }
    assert question_types == QUESTION_TYPES


def test_week_10_canonical_structure() -> None:
    result = _load_programme()
    week = result.programme.weeks[9]
    assert [day.day for day in week.days] == list(range(64, 71))

    activities = [activity for day in week.days for activity in day.activities]
    assert len(activities) == 22
    assert sum(day.planned_minutes for day in week.days) == 630

    quiz_activity = next(activity for activity in activities if activity.type == "quiz")
    quiz = quiz_activity.quiz
    assert quiz is not None
    assert quiz.id == "gsoc-week-10-review"
    assert quiz.pass_percentage == 70
    assert len(quiz.questions) == 21
    assert [question.id for question in quiz.questions] == [
        f"w10-q{number:02d}" for number in range(1, 22)
    ]
    assert all(question.points == 1 for question in quiz.questions)

    week_dir = CONTENT_DIR / "weeks" / "week-10"
    for day_number in range(1, 8):
        lesson = week_dir / f"day-{day_number:02d}.md"
        assert lesson.is_file()
        assert "**Session target:** 90 minutes" in lesson.read_text(encoding="utf-8")
    assert (week_dir / "resources.md").is_file()


def test_fake_curriculum_keeps_two_learners_independent() -> None:
    cloud = FakeCurriculumCloud()
    learner_a = cloud.add_user("learner-a@example.test", "password-a")
    learner_b = cloud.add_user("learner-b@example.test", "password-b")

    cloud.progress[learner_a]["w10-d07-quiz"] = {
        "activity_id": "w10-d07-quiz",
        "completed": True,
        "completed_at": "2026-12-28T00:00:00Z",
    }

    assert learner_a != learner_b
    assert "w10-d07-quiz" in cloud.progress[learner_a]
    assert "w10-d07-quiz" not in cloud.progress[learner_b]

    assert len(cloud.payload["programme_weeks"]) == 12
    assert len(cloud.payload["activities"]) == 233
    assert len(cloud.payload["curriculum_quizzes"]) == 10


def test_real_outline_weeks_are_non_completable_and_expose_no_content(
    tmp_path: Path,
) -> None:
    from unittest.mock import patch

    cloud = FakeCurriculumCloud()
    cloud.add_user("learner-a@example.test", "Test-password-A-123!")

    app = create_app(
        {
            "DATABASE": str(tmp_path / "curriculum.sqlite3"),
            "CONTENT_DIR": str(CONTENT_DIR),
            "TESTING": True,
            "DEVICE_NAME": "Curriculum Test PC",
            "CREDENTIAL_STORE": FakeCredentialStore(),
            "SUPABASE_URL": BASE_URL,
            "SUPABASE_ANON_KEY": PUBLIC_KEY,
            "AUTH_HTTP_TRANSPORT": httpx.MockTransport(cloud.handle),
            "SYNC_BACKGROUND": False,
        }
    )
    client = app.test_client()

    assert client.get("/api/programme").status_code == 401

    session = client.get("/api/account/session").get_json()
    login = client.post(
        "/api/account/login",
        json={"email": "learner-a@example.test", "password": "Test-password-A-123!"},
        headers={"X-CSRF-Token": session["csrf_token"]},
    )
    assert login.status_code == 200

    # A fake curriculum with 10 ready weeks and 2 outline weeks.
    _WEEK_IDS = [f"w{w:02d}-{uuid.uuid4().hex[:12]}" for w in range(1, 13)]
    _ACT_IDS = [f"a{w:02d}-d7-{uuid.uuid4().hex[:12]}" for w in range(1, 13)]
    _FAKE_OUTLINE_CURRICULUM = {
        "programme": {
            "id": "pppppppp-pppp-pppp-pppp-pppppppppppp",
            "client_key": "gsoc-academy",
            "title": "GSoC Academy",
            "description": "",
            "days_per_week": 7,
            "daily_minutes": 90,
        },
        "weeks": [
            {
                "id": _WEEK_IDS[w - 1],
                "week_number": w,
                "title": f"Week {w}",
                "theme": f"Theme {w}",
                "objectives": [],
                "status": "ready" if w <= 10 else "outline",
            }
            for w in range(1, 13)
        ],
        "activities": [
            {
                "id": _ACT_IDS[w - 1],
                "week_id": _WEEK_IDS[w - 1],
                "activity_key": f"w{w:02d}-d7-outline",
                "day_number": 7 * w,
                "title": f"Week {w} Day 49 activity",
                "activity_type": "exercise",
                "estimated_minutes": 90,
                "body_markdown": f"# Week {w}\n",
                "day_title": f"Day {7 * w}",
                "day_goal": f"Goal {7 * w}",
            }
            for w in range(1, 13)
        ],
        "progress": [],
        "quizzes": [],
    }

    def _fake_curriculum(user_id: str, programme_id: str) -> dict[str, Any] | None:
        return _FAKE_OUTLINE_CURRICULUM

    with patch("academy.api._cloud_curriculum", side_effect=_fake_curriculum):
        programme = client.get(
            f"/api/programmes/{_FAKE_OUTLINE_CURRICULUM['programme']['id']}/programme"
        )
        assert programme.status_code == 200
        weeks = programme.get_json()["weeks"]
        assert len(weeks) == 12
        for week in weeks[:10]:
            assert week["status"] == "ready"
            assert week["is_ready"] is True
        for week in weeks[10:]:
            assert week["status"] == "outline"
            assert week["is_ready"] is False

        for week_number in (11, 12):
            response = client.get(
                f"/api/programmes/{_FAKE_OUTLINE_CURRICULUM['programme']['id']}/weeks/{week_number}"
            )
            assert response.status_code == 200
            week_data = response.get_json()
            assert week_data["status"] == "outline"
            assert week_data["is_ready"] is False
            assert week_data["progress"]["available"] == 0

        outline_activity_id = "w11-d7-outline"
        activity = client.get(
            f"/api/programmes/{_FAKE_OUTLINE_CURRICULUM['programme']['id']}/activities/{outline_activity_id}"
        )
        assert activity.status_code == 200
        activity_data = activity.get_json()
        assert activity_data["available"] is False
        assert activity_data["content"] is None
        assert activity_data["file"] is None

        rejected = client.post(
            f"/api/programmes/{_FAKE_OUTLINE_CURRICULUM['programme']['id']}/activities/{outline_activity_id}/complete"
        )
        assert rejected.status_code == 409
        assert rejected.get_json()["error"]["code"] == "activity_not_available"

        for quiz_id in ("gsoc-week-11-review", "quiz-week-11", "gsoc-week-12-review"):
            missing = client.get(
                f"/api/programmes/{_FAKE_OUTLINE_CURRICULUM['programme']['id']}/quizzes/{quiz_id}"
            )
            assert missing.status_code == 404
            assert missing.get_json()["error"]["code"] == "quiz_not_found"
