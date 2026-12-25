"""Frontend page-shell and API-integration tests for Phase 3.

The browser UI is vanilla JavaScript that talks to the existing JSON API.
These tests exercise the same page routes, assets and API request sequences
the page scripts use, without touching the learner's real database.
"""

from __future__ import annotations

import shutil
import subprocess
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import quote

import pytest

from academy import create_app
from academy.db import connect
from support import add_project, install_quiz_activity, sample_quiz

ROOT = Path(__file__).resolve().parent.parent

CORRECT_ANSWERS = {
    "q1": "b",
    "q2": ["a", "c"],
    "q3": True,
    "q4": "git status",
}
FAILING_ANSWERS = {
    "q1": "a",
    "q2": ["a"],
    "q3": True,
    "q4": "git log",
}


def _build_frontend_app(make_content_pack, tmp_path: Path, *, db_name: str):
    """Create one ready week, one outline week quiz, a project and a DB."""
    pack = make_content_pack(ready_weeks=(1,))
    install_quiz_activity(
        pack,
        1,
        "weeks/week-01/quiz-w01.json",
        sample_quiz(),
        day_index=1,  # Day 2 of week 1
    )
    add_project(pack, milestone_days=(1, 8))  # Day 1 ready, Day 8 outline
    install_quiz_activity(
        pack,
        12,
        "weeks/week-12/quiz-w12.json",
        sample_quiz("quiz-w12"),
        day_index=0,  # Day 78, inside outline week 12
    )
    db_path = tmp_path / db_name
    app = create_app(
        {
            "DATABASE": str(db_path),
            "CONTENT_DIR": str(pack),
            "TESTING": True,
        }
    )
    return app, app.test_client(), pack, db_path


def _attempt_count(db_path: Path) -> int:
    connection = connect(db_path)
    try:
        return connection.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0]
    finally:
        connection.close()


def test_page_shells_and_static_assets_are_served(make_content_pack, tmp_path: Path) -> None:
    _app, client, _pack, _db = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-shells.sqlite3"
    )

    pages = {
        "/": [
            'data-page="dashboard"',
            'id="dashboard-root"',
            "js/app.js",
            "js/dashboard.js",
            "js/markdown.js",
            "css/app.css",
        ],
        "/curriculum": [
            'data-page="curriculum"',
            'id="curriculum-root"',
            'id="curriculum-summary"',
            "js/curriculum.js",
        ],
        "/weeks/1": [
            'data-page="week"',
            'data-week="1"',
            'id="week-root"',
            "js/week.js",
        ],
        "/weeks/11": [
            'data-page="week"',
            'data-week="11"',
            'id="week-root"',
            "js/week.js",
        ],
        "/activities/w01-d03.exercise": [
            'data-page="activity"',
            'data-activity-id="w01-d03.exercise"',
            'id="activity-root"',
            "js/activity.js",
        ],
        "/quizzes/quiz-w01": [
            'data-page="quiz"',
            'data-quiz-id="quiz-w01"',
            'id="quiz-root"',
            "js/quiz.js",
        ],
        "/quizzes/quiz-w12": [
            'data-page="quiz"',
            'data-quiz-id="quiz-w12"',
            'id="quiz-root"',
            "js/quiz.js",
        ],
        "/progress": [
            'data-page="progress"',
            'id="progress-root"',
            "js/progress.js",
        ],
        "/settings": [
            'data-page="settings"',
            'id="settings-root"',
            "js/settings.js",
        ],
    }

    for path, markers in pages.items():
        response = client.get(path)
        assert response.status_code == 200, path
        body = response.get_data(as_text=True)
        assert "<!doctype html>" in body.lower()
        for marker in markers:
            assert marker in body, (path, marker)
        assert 'class="skip-link"' in body
        assert 'id="main-content"' in body
        assert 'id="toast-region"' in body
        assert 'href="/curriculum"' in body
        assert 'href="/progress"' in body
        assert 'href="/settings"' in body
        assert "<script src=\"http" not in body
        assert "cdn." not in body.lower()

    assets = [
        "academy/static/favicon.svg",
        "academy/static/css/app.css",
        "academy/static/js/markdown.js",
        "academy/static/js/app.js",
        "academy/static/js/dashboard.js",
        "academy/static/js/curriculum.js",
        "academy/static/js/week.js",
        "academy/static/js/activity.js",
        "academy/static/js/quiz.js",
        "academy/static/js/progress.js",
        "academy/static/js/settings.js",
    ]
    for asset in assets:
        relative = asset.removeprefix("academy/static/")
        response = client.get(f"/static/{relative}")
        assert response.status_code == 200, asset
        assert len(response.get_data()) > 0, asset
        response.close()


def test_page_shells_escape_dynamic_route_values(make_content_pack, tmp_path: Path) -> None:
    _app, client, _pack, _db = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-escape.sqlite3"
    )
    payload = '"><svg onload=alert(1)>'

    for prefix in ("/activities/", "/quizzes/"):
        response = client.get(prefix + quote(payload, safe=""))
        assert response.status_code == 200
        body = response.get_data(as_text=True)
        assert "<svg onload=alert(1)>" not in body
        assert "&lt;svg onload=alert(1)&gt;" in body


def test_dashboard_loading_data_flow(make_content_pack, tmp_path: Path) -> None:
    _app, client, _pack, _db = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-dashboard.sqlite3"
    )

    # Before a start date, the dashboard shows programme stats, projects and
    # a preview of Day 1.
    assert client.get("/").status_code == 200
    programme = client.get("/api/programme").get_json()
    assert programme["start_date"] is None
    assert len(programme["weeks"]) == 12
    assert sum(1 for week in programme["weeks"] if week["status"] == "ready") == 1
    assert sum(1 for week in programme["weeks"] if week["status"] == "outline") == 11

    projects = client.get("/api/projects").get_json()
    assert projects["count"] == 1
    project = projects["projects"][0]
    assert project["id"] == "project-01"
    assert project["progress"] == {
        "completed": 0,
        "available": 1,
        "total": 2,
        "percent": 0,
    }
    assert [item["available"] for item in project["milestones"]] == [True, False]

    preview = client.get("/api/days/1").get_json()
    assert preview["week"] == 1
    assert preview["week_status"] == "ready"
    assert preview["activities"][0]["id"] == "w01-d01.m1"
    assert preview["progress"] == {
        "completed": 0,
        "available": 1,
        "total": 1,
        "percent": 0,
    }

    # With an active start date, today's schedule, upcoming days and
    # catch-up include real API data for the dashboard.
    start = (date.today() - timedelta(days=2)).isoformat()
    saved = client.put("/api/settings/start-date", json={"start_date": start})
    assert saved.status_code == 200
    assert saved.get_json() == {"start_date": start}

    updated = client.get("/api/programme").get_json()
    assert updated["start_date"] == start

    today = client.get("/api/today").get_json()
    assert today["status"] == "active"
    assert today["start_date"] == start
    assert today["day_number"] == 3
    assert today["day"]["week"] == 1
    assert today["day"]["day"] == 3
    assert today["day"]["week_status"] == "ready"
    assert today["day"]["activities"][0]["id"] == "w01-d03.exercise"

    catch_up = client.get("/api/catch-up").get_json()
    assert catch_up["through_day"] == 2
    assert catch_up["count"] == 2
    assert {item["id"] for item in catch_up["activities"]} == {
        "w01-d01.m1",
        "w01-d02.quiz",
    }
    assert all(item["completed"] is False for item in catch_up["activities"])

    for day_number in (4, 5):
        upcoming = client.get(f"/api/days/{day_number}").get_json()
        assert upcoming["day"] == day_number
        assert upcoming["week"] == 1
        assert upcoming["activities"][0]["available"] is True


def test_week_day_activity_navigation_and_outline_restrictions(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, _db = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-navigation.sqlite3"
    )

    week = client.get("/api/weeks/1").get_json()
    assert week["status"] == "ready"
    assert week["is_ready"] is True
    assert len(week["days"]) == 7
    assert [day["day"] for day in week["days"]] == list(range(1, 8))
    assert [activity["id"] for activity in week["days"][0]["activities"]] == [
        "w01-d01.m1"
    ]
    quiz_day = week["days"][1]
    assert quiz_day["day"] == 2
    quiz_activity = quiz_day["activities"][0]
    assert quiz_activity["id"] == "w01-d02.quiz"
    assert quiz_activity["type"] == "quiz"
    assert quiz_activity["available"] is True
    assert set(quiz_activity["quiz"]) == {
        "id",
        "title",
        "pass_percentage",
        "question_count",
    }
    assert quiz_activity["quiz"]["id"] == "quiz-w01"

    activity = client.get("/api/activities/w01-d03.exercise").get_json()
    assert activity["available"] is True
    assert activity["week"] == 1
    assert activity["day"] == 3
    assert "# w01-d03" in activity["content"]
    assert client.get("/activities/w01-d03.exercise").status_code == 200

    # Week 11 is an outline page: the shell exists, but every activity is
    # unavailable and cannot be completed.
    outline_week = client.get("/api/weeks/11").get_json()
    assert outline_week["status"] == "outline"
    assert outline_week["is_ready"] is False
    outline_activity = outline_week["days"][0]["activities"][0]
    assert outline_activity["available"] is False
    outline_detail = client.get(
        f"/api/activities/{outline_activity['id']}"
    ).get_json()
    assert outline_detail["available"] is False
    assert outline_detail["content"] is None
    assert client.get("/weeks/11").status_code == 200
    assert client.get(f"/activities/{outline_activity['id']}").status_code == 200
    rejected = client.post(f"/api/activities/{outline_activity['id']}/complete")
    assert rejected.status_code == 409
    assert rejected.get_json()["error"]["code"] == "activity_not_available"

    # A quiz placed in an outline week stays unavailable: the loader does not
    # even read its quiz file, so no quiz summary or quiz endpoint is exposed.
    outline_quiz_week = client.get("/api/weeks/12").get_json()
    outline_quiz_activity = outline_quiz_week["days"][0]["activities"][0]
    assert outline_quiz_activity["type"] == "quiz"
    assert outline_quiz_activity["available"] is False
    assert outline_quiz_activity["quiz"] is None
    assert "SECRET-EXPLANATION" not in outline_quiz_week.__repr__()
    for path in ("/api/quizzes/quiz-w12", "/api/quizzes/quiz-w12/attempts"):
        response = client.get(path)
        assert response.status_code == 404
        assert response.get_json()["error"]["code"] == "quiz_not_found"
    assert (
        client.post(
            "/api/quizzes/quiz-w12/attempts",
            json={"answers": CORRECT_ANSWERS},
        ).status_code
        == 404
    )
    # The shell still loads; the page script shows the API's error state.
    assert client.get("/quizzes/quiz-w12").status_code == 200

    assert client.get("/weeks/99").status_code == 200  # shell; API renders 404
    assert client.get("/api/weeks/99").status_code == 404
    assert client.get("/api/weeks/not-a-week").status_code == 404


def test_markdown_rendering_content_and_node_suite(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, pack, _db = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-markdown.sqlite3"
    )
    rich_markdown = (
        "# Day 3\n\n"
        "Paragraph with **bold**, `inline code` and <script>alert('x')</script>.\n\n"
        "## Steps\n\n"
        "- First item\n"
        "  - Nested item\n"
        "- [x] Completed task\n\n"
        "| Command | Purpose |\n"
        "| --- | --- |\n"
        "| `git status` | Show status |\n\n"
        "```python\n"
        "print('hello')\n"
        "```\n\n"
        "[Git](https://git-scm.com) and [unsafe](javascript:alert(1))\n"
    )
    markdown_path = pack / "weeks" / "week-01" / "w01-d03.md"
    markdown_path.write_text(rich_markdown, encoding="utf-8")

    response = client.get("/api/activities/w01-d03.exercise")
    activity = response.get_json()
    assert activity["available"] is True
    assert activity["content"] == rich_markdown
    assert activity["file"] == "weeks/week-01/w01-d03.md"
    assert "content" in activity
    # The API returns raw Markdown as JSON; escaping is the renderer's job.
    assert "<script>alert('x')</script>" in response.get_data(as_text=True)

    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is not installed; run tests/js/markdown.test.mjs with Node directly.")
    node_test = ROOT / "tests" / "js" / "markdown.test.mjs"
    assert node_test.is_file()
    result = subprocess.run(
        [node, "--test", str(node_test)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_activity_completion_and_undo_update_progress(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, _db = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-completion.sqlite3"
    )
    exercise_id = "w01-d03.exercise"
    milestone_id = "w01-d01.m1"

    first = client.post(f"/api/activities/{exercise_id}/complete")
    assert first.status_code == 200
    first_data = first.get_json()
    assert first_data["completed"] is True
    assert first_data["completed_at"]
    assert first_data["available"] is True

    repeated = client.post(f"/api/activities/{exercise_id}/complete")
    assert repeated.status_code == 200
    assert repeated.get_json()["completed_at"] == first_data["completed_at"]

    week = client.get("/api/weeks/1").get_json()
    assert week["progress"]["completed"] == 1
    assert week["progress"]["available"] == 7
    day = client.get("/api/days/3").get_json()
    assert day["progress"]["completed"] == 1
    assert day["progress"]["total"] == 1

    milestone = client.post(f"/api/activities/{milestone_id}/complete")
    assert milestone.status_code == 200
    assert milestone.get_json()["completed"] is True
    project = client.get("/api/projects/project-01").get_json()
    assert project["progress"] == {
        "completed": 1,
        "available": 1,
        "total": 2,
        "percent": 50,
    }

    programme = client.get("/api/programme").get_json()
    week_one = programme["weeks"][0]
    assert week_one["progress"]["completed"] == 2
    assert programme["projects"][0]["progress"]["completed"] == 1

    undone = client.delete(f"/api/activities/{exercise_id}/complete")
    assert undone.status_code == 200
    assert undone.get_json()["completed"] is False
    assert undone.get_json()["completed_at"] is None
    assert client.get("/api/weeks/1").get_json()["progress"]["completed"] == 1

    undone_again = client.delete(f"/api/activities/{exercise_id}/complete")
    assert undone_again.status_code == 200
    assert undone_again.get_json()["completed"] is False

    # Quiz activities cannot be completed or undone manually.
    for method in (client.post, client.delete):
        quiz_rejection = method("/api/activities/w01-d02.quiz/complete")
        assert quiz_rejection.status_code == 409
        assert quiz_rejection.get_json()["error"]["code"] == "quiz_submission_required"

    # Outline activity undo is also rejected.
    outline_undo = client.delete("/api/activities/w02-d08.m2/complete")
    assert outline_undo.status_code == 409
    assert outline_undo.get_json()["error"]["code"] == "activity_not_available"

    # The UI script wires the same POST/DELETE endpoints and never calls an
    # unsupported notes API.
    activity_js = (ROOT / "academy" / "static" / "js" / "activity.js").read_text(
        encoding="utf-8"
    )
    assert "/complete" in activity_js
    assert "A.api.post" in activity_js
    assert "A.api.del" in activity_js
    for script in (ROOT / "academy" / "static" / "js").glob("*.js"):
        assert "/api/notes" not in script.read_text(encoding="utf-8")
    activity_payload = client.get("/api/activities/w01-d03.exercise").get_json()
    assert "notes" not in activity_payload


def test_quiz_retrieval_submission_confidentiality_and_history(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, db_path = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-quiz.sqlite3"
    )
    quiz_id = "quiz-w01"

    assert client.get(f"/quizzes/{quiz_id}").status_code == 200
    quiz_response = client.get(f"/api/quizzes/{quiz_id}")
    assert quiz_response.status_code == 200
    quiz = quiz_response.get_json()
    quiz_body = quiz_response.get_data(as_text=True)
    assert quiz["id"] == quiz_id
    assert quiz["question_count"] == 4
    assert quiz["max_score"] == 6
    assert quiz["week"] == 1
    assert quiz["day"] == 2
    assert {question["type"] for question in quiz["questions"]} == {
        "single_choice",
        "multi_choice",
        "true_false",
        "short_answer",
    }
    for forbidden in ("SECRET-EXPLANATION", '"answer"', '"accepted_answers"', '"explanation"'):
        assert forbidden not in quiz_body

    history = client.get(f"/api/quizzes/{quiz_id}/attempts").get_json()
    assert history == {"quiz_id": quiz_id, "count": 0, "attempts": []}

    # First attempt follows exactly the frontend payload shape, including a
    # stable submission id used in both the body and Idempotency-Key header.
    submission_one = "frontend-attempt-001"
    first = client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": FAILING_ANSWERS, "submission_id": submission_one},
        headers={"Idempotency-Key": submission_one},
    )
    assert first.status_code == 201
    failed_attempt = first.get_json()
    assert failed_attempt["passed"] is False
    assert failed_attempt["score"] == 1
    assert failed_attempt["max_score"] == 6
    assert failed_attempt["pass_percentage"] == 70
    assert failed_attempt["questions"][0]["submitted_answer"] == "a"
    assert failed_attempt["questions"][0]["correct_answer"] == "b"
    assert "SECRET-EXPLANATION" in failed_attempt["questions"][0]["explanation"]
    assert _attempt_count(db_path) == 1

    replayed = client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": FAILING_ANSWERS, "submission_id": submission_one},
        headers={"Idempotency-Key": submission_one},
    )
    assert replayed.status_code == 200
    assert replayed.get_json()["id"] == failed_attempt["id"]
    assert _attempt_count(db_path) == 1

    submission_two = "frontend-attempt-002"
    second = client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": CORRECT_ANSWERS, "submission_id": submission_two},
        headers={"Idempotency-Key": submission_two},
    )
    assert second.status_code == 201
    passed_attempt = second.get_json()
    assert passed_attempt["passed"] is True
    assert passed_attempt["score"] == 6
    assert passed_attempt["percentage"] == 100.0
    assert all(question["correct"] for question in passed_attempt["questions"])
    assert _attempt_count(db_path) == 2

    conflict = client.post(
        f"/api/quizzes/{quiz_id}/attempts",
        json={"answers": FAILING_ANSWERS, "submission_id": submission_two},
        headers={"Idempotency-Key": submission_two},
    )
    assert conflict.status_code == 409
    assert conflict.get_json()["error"]["code"] == "idempotency_conflict"
    assert _attempt_count(db_path) == 2

    history = client.get(f"/api/quizzes/{quiz_id}/attempts").get_json()
    assert history["count"] == 2
    assert [attempt["id"] for attempt in history["attempts"]] == [
        passed_attempt["id"],
        failed_attempt["id"],
    ]
    assert history["attempts"][0]["questions"][0]["explanation"].startswith(
        "SECRET-EXPLANATION"
    )
    assert "SECRET-EXPLANATION" not in client.get(f"/api/quizzes/{quiz_id}").get_data(
        as_text=True
    )

    # Any stored attempt completes the quiz activity, and the activity API
    # still exposes only the safe quiz summary.
    activity = client.get("/api/activities/w01-d02.quiz").get_json()
    assert activity["completed"] is True
    assert activity["quiz"] == {
        "id": quiz_id,
        "title": "Week 1 check",
        "pass_percentage": 70,
        "question_count": 4,
    }
    quiz_activity_row = next(
        item
        for day in client.get("/api/weeks/1").get_json()["days"]
        for item in day["activities"]
        if item["id"] == "w01-d02.quiz"
    )
    assert quiz_activity_row["completed"] is True

    # The frontend quiz script uses the server contract and does not include
    # hard-coded answer keys or client-side scoring.
    quiz_js = (ROOT / "academy" / "static" / "js" / "quiz.js").read_text(
        encoding="utf-8"
    )
    assert "Idempotency-Key" in quiz_js
    assert "submission_id" in quiz_js
    assert "/attempts" in quiz_js
    assert "SECRET-EXPLANATION" not in quiz_js
    assert "pass_percentage" in quiz_js
    assert "correct_answer" in quiz_js
    assert "accepted_answers" in quiz_js


def test_progress_page_aggregates_real_api_updates(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, _db = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-progress.sqlite3"
    )
    assert client.get("/progress").status_code == 200

    # Complete a project milestone, an exercise and one quiz attempt.
    assert client.post("/api/activities/w01-d01.m1/complete").status_code == 200
    assert client.post("/api/activities/w01-d03.exercise/complete").status_code == 200
    attempt = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": CORRECT_ANSWERS, "submission_id": "progress-attempt-1"},
        headers={"Idempotency-Key": "progress-attempt-1"},
    )
    assert attempt.status_code == 201
    assert attempt.get_json()["passed"] is True

    programme = client.get("/api/programme").get_json()
    ready_weeks = [week for week in programme["weeks"] if week["status"] == "ready"]
    completed_total = sum(week["progress"]["completed"] for week in programme["weeks"])
    available_total = sum(week["progress"]["available"] for week in programme["weeks"])
    assert completed_total == 3  # milestone + exercise + quiz activity
    assert available_total == 7
    assert ready_weeks[0]["progress"] == {
        "completed": 3,
        "available": 7,
        "total": 7,
        "percent": 43,
    }
    # Outline weeks remain in the denominator-free display with zero
    # available/completed activities.
    assert all(
        week["progress"]["available"] == 0 and week["progress"]["completed"] == 0
        for week in programme["weeks"]
        if week["status"] == "outline"
    )

    week = client.get("/api/weeks/1").get_json()
    assert week["progress"]["completed"] == 3
    assert [day["progress"]["completed"] for day in week["days"][:3]] == [1, 1, 1]

    project = client.get("/api/projects/project-01").get_json()
    assert project["progress"] == {
        "completed": 1,
        "available": 1,
        "total": 2,
        "percent": 50,
    }
    assert project["milestones"][0]["completed"] is True
    assert project["milestones"][1]["available"] is False

    attempts = client.get("/api/quizzes/quiz-w01/attempts").get_json()
    assert attempts["count"] == 1
    assert attempts["attempts"][0]["passed"] is True
    assert attempts["attempts"][0]["percentage"] == 100.0

    # The progress page fetches the programme, projects, ready weeks and each
    # quiz's attempt history; static checks ensure no invented analytics API.
    progress_js = (ROOT / "academy" / "static" / "js" / "progress.js").read_text(
        encoding="utf-8"
    )
    for endpoint_piece in (
        "/api/programme",
        "/api/projects",
        "/api/weeks/",
        "/api/quizzes/",
        "/attempts",
    ):
        assert endpoint_piece in progress_js


def test_start_date_changes_update_schedule_without_resetting_progress(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, db_path = _build_frontend_app(
        make_content_pack, tmp_path, db_name="frontend-settings.sqlite3"
    )
    assert client.get("/settings").status_code == 200
    assert client.get("/api/settings/start-date").get_json() == {"start_date": None}

    for path in ("/api/today", "/api/catch-up"):
        missing = client.get(path)
        assert missing.status_code == 409
        assert missing.get_json()["error"]["code"] == "start_date_not_set"

    # Accumulate progress before changing the schedule.
    assert client.post("/api/activities/w01-d01.m1/complete").status_code == 200
    assert client.post("/api/activities/w01-d03.exercise/complete").status_code == 200
    attempt = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": CORRECT_ANSWERS, "submission_id": "settings-attempt-1"},
        headers={"Idempotency-Key": "settings-attempt-1"},
    )
    assert attempt.status_code == 201
    before_programme = client.get("/api/programme").get_json()
    before_week = client.get("/api/weeks/1").get_json()
    before_project = client.get("/api/projects/project-01").get_json()
    before_attempts = client.get("/api/quizzes/quiz-w01/attempts").get_json()
    assert before_week["progress"]["completed"] == 3
    assert before_project["progress"]["completed"] == 1

    # Invalid dates are rejected without changing the saved value.
    active_start = (date.today() - timedelta(days=2)).isoformat()
    saved = client.put(
        "/api/settings/start-date", json={"start_date": active_start}
    )
    assert saved.status_code == 200
    assert saved.get_json() == {"start_date": active_start}
    invalid = client.put(
        "/api/settings/start-date", json={"start_date": "2026-02-30"}
    )
    assert invalid.status_code == 400
    assert invalid.get_json()["error"]["code"] == "invalid_start_date"
    assert client.get("/api/settings/start-date").get_json() == {
        "start_date": active_start
    }

    today = client.get("/api/today").get_json()
    assert today["status"] == "active"
    assert today["day_number"] == 3

    # Shift to the future: before_start.
    future_start = (date.today() + timedelta(days=5)).isoformat()
    assert (
        client.put("/api/settings/start-date", json={"start_date": future_start})
        .status_code
        == 200
    )
    assert client.get("/api/today").get_json()["status"] == "before_start"
    assert client.get("/api/today").get_json()["day"] is None

    # Shift far into the past: after_end.
    past_start = (date.today() - timedelta(days=200)).isoformat()
    assert (
        client.put("/api/settings/start-date", json={"start_date": past_start})
        .status_code
        == 200
    )
    after_today = client.get("/api/today").get_json()
    assert after_today["status"] == "after_end"
    assert after_today["day"] is None

    # No start-date change resets progress or attempt history.
    after_programme = client.get("/api/programme").get_json()
    assert after_programme["start_date"] == past_start
    assert [
        week["progress"] for week in after_programme["weeks"]
    ] == [week["progress"] for week in before_programme["weeks"]]
    assert client.get("/api/weeks/1").get_json()["progress"] == before_week["progress"]
    assert (
        client.get("/api/projects/project-01").get_json()["progress"]
        == before_project["progress"]
    )
    after_attempts = client.get("/api/quizzes/quiz-w01/attempts").get_json()
    assert after_attempts["count"] == before_attempts["count"] == 1
    assert after_attempts["attempts"][0]["id"] == before_attempts["attempts"][0]["id"]
    assert _attempt_count(db_path) == 1

    settings_js = (ROOT / "academy" / "static" / "js" / "settings.js").read_text(
        encoding="utf-8"
    )
    assert "/api/settings/start-date" in settings_js
    assert "/api/today" in settings_js
    assert "A.api.put" in settings_js


def test_account_ui_csrf_helpers_and_browser_storage_hygiene() -> None:
    app_js = (ROOT / "academy" / "static" / "js" / "app.js").read_text(
        encoding="utf-8"
    )
    settings_js = (ROOT / "academy" / "static" / "js" / "settings.js").read_text(
        encoding="utf-8"
    )

    assert "X-CSRF-Token" in app_js
    assert "csrf_failed" in app_js
    assert "ensureCsrfToken" in app_js
    assert "/api/account/session" in app_js
    assert "isGlobalApiPath" in app_js
    assert "patch: function" in app_js

    assert 'A.api.post("/api/account/login"' in settings_js
    assert 'A.api.post("/api/account/logout"' in settings_js
    assert 'A.api.patch("/api/account/profile"' in settings_js
    assert 'A.api.get("/api/account/session")' in settings_js
    assert 'id="account-card"' in settings_js
    assert "Windows Credential Manager" in settings_js
    assert "public signup is disabled" in settings_js

    storage_lines = [line for line in app_js.splitlines() if "localStorage" in line]
    assert len(storage_lines) == 2
    assert all("ACTIVE_PROGRAMME_KEY" in line for line in storage_lines)
    combined = app_js + "\n" + settings_js
    assert "sessionStorage" not in combined
    for forbidden in (
        "access_token",
        "refresh_token",
        "sb_publishable",
        "sb_secret",
        "supabase.co",
        "document.cookie",
    ):
        assert forbidden not in combined
