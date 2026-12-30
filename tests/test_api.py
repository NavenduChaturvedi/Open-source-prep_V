from __future__ import annotations

from contextlib import ExitStack
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest

from academy import create_app
from academy.account import SESSION_USER_KEY
from academy.db import connect
from support import add_project, install_quiz_activity, sample_quiz


def _make_client(
    content_dir: Path,
    tmp_path: Path,
    *,
    db_name: str = "api.sqlite3",
):
    app = create_app(
        {
            "DATABASE": str(tmp_path / db_name),
            "CONTENT_DIR": str(content_dir),
            "TESTING": True,
        }
    )
    return app, app.test_client()


@pytest.fixture
def app(content_pack: Path, tmp_path: Path):
    application, _client = _make_client(content_pack, tmp_path)
    return application


@pytest.fixture
def client(app):
    return app.test_client()


def test_programme_endpoint_returns_overview(client) -> None:
    response = client.get("/api/programme")

    assert response.status_code == 200
    data = response.get_json()
    assert data["id"] == "gsoc-academy"
    assert data["title"] == "GSoC Academy"
    assert data["total_weeks"] == 12
    assert data["days_per_week"] == 7
    assert data["daily_minutes"] == 90
    assert data["start_date"] is None
    assert data["projects"] == []
    assert len(data["weeks"]) == 12

    week_one, week_two = data["weeks"][:2]
    assert week_one["week"] == 1
    assert week_one["status"] == "ready"
    assert week_one["is_ready"] is True
    assert week_one["day_start"] == 1
    assert week_one["day_end"] == 7
    assert week_one["progress"] == {
        "completed": 0,
        "available": 7,
        "total": 7,
        "percent": 0,
    }
    assert week_two["week"] == 2
    assert week_two["status"] == "outline"
    assert week_two["is_ready"] is False
    assert week_two["day_start"] == 8
    assert week_two["day_end"] == 14
    assert week_two["progress"] == {
        "completed": 0,
        "available": 0,
        "total": 7,
        "percent": 0,
    }


def test_week_endpoint_returns_days_and_outline_availability(client) -> None:
    response = client.get("/api/weeks/1")

    assert response.status_code == 200
    data = response.get_json()
    assert data["week"] == 1
    assert data["status"] == "ready"
    assert data["is_ready"] is True
    assert len(data["days"]) == 7
    assert data["progress"]["total"] == 7

    first_day = data["days"][0]
    assert first_day["day"] == 1
    assert first_day["week"] == 1
    assert first_day["week_status"] == "ready"
    assert first_day["planned_minutes"] == 90
    activity = first_day["activities"][0]
    assert activity["id"] == "w01-d01.exercise"
    assert activity["type"] == "exercise"
    assert activity["available"] is True
    assert activity["completed"] is False
    assert activity["completed_at"] is None
    assert activity["file"] == "weeks/week-01/w01-d01.md"
    assert activity["quiz"] is None

    outline = client.get("/api/weeks/2").get_json()
    assert outline["status"] == "outline"
    assert outline["is_ready"] is False
    outline_activity = outline["days"][0]["activities"][0]
    assert outline_activity["id"] == "w02-d08.exercise"
    assert outline_activity["available"] is False
    assert outline_activity["completed"] is False
    assert outline["progress"] == {
        "completed": 0,
        "available": 0,
        "total": 7,
        "percent": 0,
    }


@pytest.mark.parametrize("week_number", [0, 13])
def test_week_endpoint_rejects_unknown_week(
    client, week_number: int
) -> None:
    response = client.get(f"/api/weeks/{week_number}")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "week_not_found"


def test_day_endpoint_returns_day_and_validates_range(client) -> None:
    ready = client.get("/api/days/1")
    assert ready.status_code == 200
    data = ready.get_json()
    assert data["day"] == 1
    assert data["week"] == 1
    assert data["week_status"] == "ready"
    assert [activity["id"] for activity in data["activities"]] == [
        "w01-d01.exercise"
    ]

    outline = client.get("/api/days/8").get_json()
    assert outline["day"] == 8
    assert outline["week"] == 2
    assert outline["week_status"] == "outline"
    assert outline["activities"][0]["available"] is False

    for day_number in (0, 85):
        response = client.get(f"/api/days/{day_number}")
        assert response.status_code == 404
        assert response.get_json()["error"]["code"] == "day_not_found"


def test_activity_endpoint_returns_markdown_only_for_ready_weeks(client) -> None:
    response = client.get("/api/activities/w01-d01.exercise")

    assert response.status_code == 200
    data = response.get_json()
    assert data["id"] == "w01-d01.exercise"
    assert data["available"] is True
    assert data["completed"] is False
    assert data["content"] == "# w01-d01\n\nPractice content for day 1.\n"

    outline = client.get("/api/activities/w02-d08.exercise").get_json()
    assert outline["available"] is False
    assert outline["content"] is None

    missing = client.get("/api/activities/not-real")
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "activity_not_found"


def test_quiz_activity_exposes_no_answers_or_explanations(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack()
    install_quiz_activity(
        pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz()
    )
    _app, client = _make_client(pack, tmp_path, db_name="quiz.sqlite3")

    response = client.get("/api/activities/w01-d01.quiz")
    assert response.status_code == 200
    data = response.get_json()
    assert data["type"] == "quiz"
    assert data["file"] is None
    assert data["content"] is None
    assert data["quiz"] == {
        "id": "quiz-w01",
        "title": "Week 1 check",
        "pass_percentage": 70,
        "question_count": 4,
    }

    for path in (
        "/api/activities/w01-d01.quiz",
        "/api/weeks/1",
        "/api/days/1",
        "/api/programme",
    ):
        body = client.get(path).get_data(as_text=True)
        assert "SECRET-EXPLANATION" not in body
        for forbidden in (
            '"answer"',
            '"explanation"',
            '"accepted_answers"',
            '"options"',
            '"questions"',
        ):
            assert forbidden not in body

    # Quiz activities are completed only through a valid quiz submission.
    completed = client.post("/api/activities/w01-d01.quiz/complete")
    assert completed.status_code == 409
    assert completed.get_json()["error"]["code"] == "quiz_submission_required"
    assert "SECRET-EXPLANATION" not in completed.get_data(as_text=True)
    assert client.get("/api/activities/w01-d01.quiz").get_json()["completed"] is False


def test_start_date_endpoints_get_set_and_update(client) -> None:
    assert client.get("/api/settings/start-date").get_json() == {
        "start_date": None
    }

    response = client.put(
        "/api/settings/start-date", json={"start_date": "2026-12-24"}
    )
    assert response.status_code == 200
    assert response.get_json() == {"start_date": "2026-12-24"}
    assert client.get("/api/settings/start-date").get_json() == {
        "start_date": "2026-12-24"
    }
    assert client.get("/api/programme").get_json()["start_date"] == "2026-12-24"

    updated = client.put(
        "/api/settings/start-date", json={"start_date": "2027-01-05"}
    )
    assert updated.status_code == 200
    assert updated.get_json() == {"start_date": "2027-01-05"}
    assert client.get("/api/programme").get_json()["start_date"] == "2027-01-05"


def test_start_date_endpoint_rejects_invalid_requests(client) -> None:
    assert client.get("/api/settings/start-date").get_json() == {
        "start_date": None
    }

    not_json = client.put(
        "/api/settings/start-date", data="start_date=2026-12-24"
    )
    assert not_json.status_code == 400
    assert not_json.get_json()["error"]["code"] == "invalid_json"

    list_body = client.put("/api/settings/start-date", json=[])
    assert list_body.status_code == 400
    assert list_body.get_json()["error"]["code"] == "invalid_json"

    missing_field = client.put("/api/settings/start-date", json={})
    assert missing_field.status_code == 400
    assert missing_field.get_json()["error"]["code"] == "invalid_request"

    unknown_field = client.put(
        "/api/settings/start-date",
        json={"start_date": "2026-12-24", "extra": True},
    )
    assert unknown_field.status_code == 400
    assert unknown_field.get_json()["error"]["code"] == "invalid_request"

    for bad_value in ("24-12-2026", "2026-02-30", "2026-2-3", 20261224, None):
        response = client.put(
            "/api/settings/start-date", json={"start_date": bad_value}
        )
        assert response.status_code == 400
        assert response.get_json()["error"]["code"] == "invalid_start_date"

    assert client.get("/api/settings/start-date").get_json() == {
        "start_date": None
    }


def test_today_requires_start_date(client) -> None:
    response = client.get("/api/today")

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "start_date_not_set"


def test_today_schedule_for_boundary_and_scheduled_dates(client) -> None:
    client.put("/api/settings/start-date", json={"start_date": "2026-12-24"})
    start = date(2026, 12, 24)

    before = client.get(
        "/api/today", query_string={"date": "2026-12-23"}
    ).get_json()
    assert before["status"] == "before_start"
    assert before["day_number"] is None
    assert before["day"] is None
    assert before["date"] == "2026-12-23"
    assert before["start_date"] == "2026-12-24"

    first = client.get("/api/today", query_string={"date": "2026-12-24"})
    assert first.status_code == 200
    first_data = first.get_json()
    assert first_data["status"] == "active"
    assert first_data["day_number"] == 1
    assert first_data["day"]["day"] == 1
    assert first_data["day"]["week"] == 1
    assert first_data["day"]["activities"][0]["completed"] is False

    day_eight = (start + timedelta(days=7)).isoformat()
    eighth = client.get("/api/today", query_string={"date": day_eight}).get_json()
    assert eighth["status"] == "active"
    assert eighth["day_number"] == 8
    assert eighth["day"]["week"] == 2
    assert eighth["day"]["week_status"] == "outline"
    assert eighth["day"]["activities"][0]["available"] is False

    day_eighty_four = (start + timedelta(days=83)).isoformat()
    last = client.get(
        "/api/today", query_string={"date": day_eighty_four}
    ).get_json()
    assert last["status"] == "active"
    assert last["day_number"] == 84
    assert last["day"]["day"] == 84
    assert last["day"]["week"] == 12

    after_date = (start + timedelta(days=84)).isoformat()
    after = client.get(
        "/api/today", query_string={"date": after_date}
    ).get_json()
    assert after["status"] == "after_end"
    assert after["day_number"] is None
    assert after["day"] is None


def test_today_defaults_to_local_date_and_rejects_bad_date(client) -> None:
    client.put(
        "/api/settings/start-date", json={"start_date": date.today().isoformat()}
    )

    response = client.get("/api/today")
    assert response.status_code == 200
    data = response.get_json()
    assert data["date"] == date.today().isoformat()
    assert data["status"] == "active"
    assert data["day_number"] == 1

    bad = client.get("/api/today", query_string={"date": "2026-2-3"})
    assert bad.status_code == 400
    assert bad.get_json()["error"]["code"] == "invalid_date"


def test_catch_up_requires_start_date(client) -> None:
    response = client.get("/api/catch-up")

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "start_date_not_set"


def test_catch_up_lists_incomplete_ready_activities_before_today(client) -> None:
    client.put("/api/settings/start-date", json={"start_date": "2026-12-24"})
    start = date(2026, 12, 24)

    before = client.get(
        "/api/catch-up", query_string={"date": "2026-12-23"}
    ).get_json()
    assert before["count"] == 0
    assert before["through_day"] == 0
    assert before["activities"] == []

    day_one = client.get(
        "/api/catch-up", query_string={"date": "2026-12-24"}
    ).get_json()
    assert day_one["count"] == 0
    assert day_one["through_day"] == 0

    day_two_date = (start + timedelta(days=1)).isoformat()
    day_two = client.get(
        "/api/catch-up", query_string={"date": day_two_date}
    ).get_json()
    assert day_two["through_day"] == 1
    assert day_two["count"] == 1
    item = day_two["activities"][0]
    assert item["id"] == "w01-d01.exercise"
    assert item["day_title"] == "Day 1"
    assert item["week"] == 1
    assert item["day"] == 1
    assert item["available"] is True
    assert item["completed"] is False

    assert client.post("/api/activities/w01-d01.exercise/complete").status_code == 200
    cleared = client.get(
        "/api/catch-up", query_string={"date": day_two_date}
    ).get_json()
    assert cleared["count"] == 0

    assert (
        client.delete("/api/activities/w01-d01.exercise/complete").status_code
        == 200
    )
    restored = client.get(
        "/api/catch-up", query_string={"date": day_two_date}
    ).get_json()
    assert [item["id"] for item in restored["activities"]] == [
        "w01-d01.exercise"
    ]

    # After the programme ends, only ready-week incomplete activities remain.
    client.post("/api/activities/w01-d01.exercise/complete")
    after_date = (start + timedelta(days=90)).isoformat()
    late = client.get(
        "/api/catch-up", query_string={"date": after_date}
    ).get_json()
    assert late["through_day"] == 84
    assert late["count"] == 6
    assert [item["day"] for item in late["activities"]] == list(range(2, 8))
    assert all(item["week"] == 1 for item in late["activities"])


def test_complete_undo_reflects_in_progress_and_persists(
    content_pack: Path, tmp_path: Path
) -> None:
    app, client = _make_client(content_pack, tmp_path, db_name="progress.sqlite3")

    completed = client.post("/api/activities/w01-d01.exercise/complete")
    assert completed.status_code == 200
    data = completed.get_json()
    assert data["completed"] is True
    assert data["available"] is True
    completed_at = data["completed_at"]
    assert isinstance(completed_at, str) and completed_at.endswith("Z")

    day = client.get("/api/days/1").get_json()
    assert day["activities"][0]["completed"] is True
    assert day["activities"][0]["completed_at"] == completed_at
    assert day["progress"]["completed"] == 1
    assert day["progress"]["percent"] == 100

    week = client.get("/api/weeks/1").get_json()
    assert week["progress"]["completed"] == 1

    again = client.post("/api/activities/w01-d01.exercise/complete").get_json()
    assert again["completed"] is True
    assert again["completed_at"] == completed_at

    connection = connect(tmp_path / "progress.sqlite3")
    try:
        rows = connection.execute(
            "SELECT activity_id, completed_at FROM activity_progress"
        ).fetchall()
    finally:
        connection.close()
    assert [(row["activity_id"], row["completed_at"]) for row in rows] == [
        ("w01-d01.exercise", completed_at)
    ]

    # Changing the start date never clears existing progress.
    client.put("/api/settings/start-date", json={"start_date": "2027-01-01"})
    preserved = client.get("/api/activities/w01-d01.exercise").get_json()
    assert preserved["completed"] is True
    assert preserved["completed_at"] == completed_at

    # Progress survives a fresh application instance using the same database.
    _restarted_app, restarted_client = _make_client(
        content_pack, tmp_path, db_name="progress.sqlite3"
    )
    restarted = restarted_client.get("/api/activities/w01-d01.exercise").get_json()
    assert restarted["completed"] is True
    assert restarted["completed_at"] == completed_at

    undone = restarted_client.delete("/api/activities/w01-d01.exercise/complete")
    assert undone.status_code == 200
    assert undone.get_json()["completed"] is False
    assert undone.get_json()["completed_at"] is None

    undone_again = restarted_client.delete(
        "/api/activities/w01-d01.exercise/complete"
    )
    assert undone_again.status_code == 200
    assert undone_again.get_json()["completed"] is False
    assert restarted_client.get("/api/days/1").get_json()["progress"]["completed"] == 0


def test_complete_and_undo_reject_outline_and_unknown_activities(client) -> None:
    outline_complete = client.post("/api/activities/w02-d08.exercise/complete")
    assert outline_complete.status_code == 409
    assert outline_complete.get_json()["error"]["code"] == "activity_not_available"
    assert (
        client.get("/api/activities/w02-d08.exercise").get_json()["completed"]
        is False
    )

    outline_undo = client.delete("/api/activities/w02-d08.exercise/complete")
    assert outline_undo.status_code == 409
    assert outline_undo.get_json()["error"]["code"] == "activity_not_available"

    missing_complete = client.post("/api/activities/not-real/complete")
    assert missing_complete.status_code == 404
    assert missing_complete.get_json()["error"]["code"] == "activity_not_found"

    missing_undo = client.delete("/api/activities/not-real/complete")
    assert missing_undo.status_code == 404
    assert missing_undo.get_json()["error"]["code"] == "activity_not_found"


def test_project_endpoints_group_milestones_and_track_progress(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1, 2))
    activity_ids = add_project(pack, milestone_days=(1, 8, 15))
    _app, client = _make_client(pack, tmp_path, db_name="projects.sqlite3")

    listing = client.get("/api/projects")
    assert listing.status_code == 200
    data = listing.get_json()
    assert data["count"] == 1
    project = data["projects"][0]
    assert project["id"] == "project-01"
    assert project["progress"] == {
        "completed": 0,
        "available": 2,
        "total": 3,
        "percent": 0,
    }
    assert [milestone["id"] for milestone in project["milestones"]] == [
        "m1",
        "m2",
        "m3",
    ]
    assert [milestone["available"] for milestone in project["milestones"]] == [
        True,
        True,
        False,
    ]
    assert [milestone["day"] for milestone in project["milestones"]] == [1, 8, 15]

    detail = client.get("/api/projects/project-01")
    assert detail.status_code == 200
    assert detail.get_json() == project

    completed = client.post(f"/api/activities/{activity_ids[0]}/complete")
    assert completed.status_code == 200
    after_first = client.get("/api/projects/project-01").get_json()
    assert after_first["progress"] == {
        "completed": 1,
        "available": 2,
        "total": 3,
        "percent": 33,
    }
    assert after_first["milestones"][0]["completed"] is True
    assert after_first["milestones"][0]["completed_at"] is not None
    assert after_first["milestones"][1]["completed"] is False

    outline = client.post(f"/api/activities/{activity_ids[2]}/complete")
    assert outline.status_code == 409
    assert client.get("/api/projects/project-01").get_json()["progress"][
        "completed"
    ] == 1

    client.post(f"/api/activities/{activity_ids[1]}/complete")
    after_second = client.get("/api/projects/project-01").get_json()
    assert after_second["progress"] == {
        "completed": 2,
        "available": 2,
        "total": 3,
        "percent": 67,
    }
    assert after_second["milestones"][1]["completed"] is True
    assert after_second["milestones"][2]["completed"] is False

    programme_project = client.get("/api/programme").get_json()["projects"][0]
    assert programme_project == {
        "id": "project-01",
        "title": "Developer Workflow Starter",
        "progress": after_second["progress"],
    }

    missing = client.get("/api/projects/unknown")
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "project_not_found"


def test_projects_endpoint_returns_empty_list_without_projects(client) -> None:
    response = client.get("/api/projects")
    assert response.status_code == 200
    assert response.get_json() == {"count": 0, "projects": []}


def test_missing_content_returns_service_unavailable(tmp_path: Path) -> None:
    app = create_app(
        {
            "DATABASE": str(tmp_path / "missing.sqlite3"),
            "CONTENT_DIR": str(tmp_path / "no-content"),
            "TESTING": True,
        }
    )
    client = app.test_client()

    assert client.get("/api/health").status_code == 200
    response = client.get("/api/programme")
    assert response.status_code == 503
    assert response.get_json()["error"]["code"] == "content_unavailable"


# ---------------------------------------------------------------------------
# Authenticated tests for /api/today and /api/catch-up
#
# These tests inject a fake session user and mock the two cloud helpers that
# would otherwise require a live Supabase connection:
#
#   academy.api._cloud_curriculum  – returns programme, weeks, activities,
#                                    progress and quizzes fetched from Supabase
#   academy.api.read_start_date_cloud – fetches the learner's stored start date
#
# Everything else (schedule arithmetic, payload assembly) runs real code.
# ---------------------------------------------------------------------------

_FAKE_USER = "aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
_FAKE_PROGRAMME_ID = "pppppppp-pppp-pppp-pppp-pppppppppppp"

# A single ready week-1 day-1 activity, matching the shape _cloud_organise_weeks
# expects from list_curriculum.
_WEEK1_ID = "w1w1w1w1-w1w1-w1w1-w1w1-w1w1w1w1w1w1"
_ACT1_ID = "a1a1a1a1-a1a1-a1a1-a1a1-a1a1a1a1a1a1"
_FAKE_CURRICULUM = {
    "programme": {
        "id": _FAKE_PROGRAMME_ID,
        "client_key": "gsoc-academy",
        "title": "GSoC Academy",
        "description": "",
        "days_per_week": 7,
        "daily_minutes": 90,
    },
    "weeks": [
        {
            "id": _WEEK1_ID,
            "week_number": 1,
            "title": "Week 1",
            "theme": "Foundations",
            "objectives": [],
            "status": "ready",
        }
    ],
    "activities": [
        {
            "id": _ACT1_ID,
            "week_id": _WEEK1_ID,
            "activity_key": "w01-d01-exercise",
            "day_number": 1,
            "title": "Day 1 exercise",
            "activity_type": "exercise",
            "estimated_minutes": 90,
            "body_markdown": "# Day 1\n",
            "day_title": "Day 1",
            "day_goal": "Goal 1",
        }
    ],
    "progress": [],
    "quizzes": [],
}


def _authenticated_client(content_pack: Path, tmp_path: Path) -> object:
    """Return a test client with a fake session user already injected."""
    app = create_app(
        {
            "DATABASE": str(tmp_path / "auth-api.sqlite3"),
            "CONTENT_DIR": str(content_pack),
            "TESTING": True,
        }
    )
    client = app.test_client()
    with client.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _FAKE_USER
    return client


def test_revised_gsoc_is_scoped_to_assigned_learner(content_pack, tmp_path):
    from academy.revised_gsoc import LEARNER

    client = _authenticated_client(content_pack, tmp_path)
    base = f"/api/programmes/{_FAKE_PROGRAMME_ID}"
    with patch("academy.api.require_assigned_programme", return_value=_FAKE_CURRICULUM["programme"]) as assigned, \
         patch("academy.api.list_curriculum", return_value=_FAKE_CURRICULUM):
        assert client.get(base + "/materials").status_code == 404
        with client.session_transaction() as sess:
            sess[SESSION_USER_KEY] = LEARNER
        day = client.get(base + "/days/1").get_json()
        assert day["title"] == "What is PowerShell, and why would I use it?"
        assert "## Try it yourself" in day["activities"][0]["content"]
        assert day["activities"][0]["guided_practice"]
        with client.get(base + "/materials") as response:
            assert response.data.startswith(b"PK")
        assigned.return_value = None
        assert client.get(base + "/materials").status_code == 404
        assert client.get(base + "/days/1").status_code == 404


def test_today_and_catch_up_without_start_date_return_409(
    content_pack: Path, tmp_path: Path
) -> None:
    """With a session user but no start date, both endpoints return 409."""
    client = _authenticated_client(content_pack, tmp_path)

    def _fake_curriculum(user_id: str, programme_id: str) -> dict[str, Any] | None:
        return _FAKE_CURRICULUM

    with (
        patch("academy.api._cloud_curriculum", side_effect=_fake_curriculum),
        patch("academy.api.read_start_date_cloud", return_value=None),
    ):
        today_resp = client.get(
            "/api/programmes/" + _FAKE_PROGRAMME_ID + "/today"
        )
        catchup_resp = client.get(
            "/api/programmes/" + _FAKE_PROGRAMME_ID + "/catch-up"
        )

    assert today_resp.status_code == 409
    assert today_resp.get_json()["error"]["code"] == "start_date_not_set"

    assert catchup_resp.status_code == 409
    assert catchup_resp.get_json()["error"]["code"] == "start_date_not_set"


def test_today_and_catch_up_with_start_date_return_schedule(
    content_pack: Path, tmp_path: Path
) -> None:
    """With a session user and a known start date, both endpoints return 200."""
    client = _authenticated_client(content_pack, tmp_path)
    start = date(2026, 12, 24)

    def _fake_curriculum(user_id: str, programme_id: str) -> dict[str, Any] | None:
        return _FAKE_CURRICULUM

    with (
        patch("academy.api._cloud_curriculum", side_effect=_fake_curriculum),
        patch("academy.api.read_start_date_cloud", return_value=start),
    ):
        # Day 1 of the programme: today is the start date.
        today_resp = client.get(
            "/api/programmes/" + _FAKE_PROGRAMME_ID + "/today",
            query_string={"date": "2026-12-24"},
        )
        # Day 2 of the programme: catch-up should list the day-1 activity.
        catchup_resp = client.get(
            "/api/programmes/" + _FAKE_PROGRAMME_ID + "/catch-up",
            query_string={"date": "2026-12-25"},
        )

    assert today_resp.status_code == 200, today_resp.get_json()
    today = today_resp.get_json()
    assert today["status"] == "active"
    assert today["day_number"] == 1
    assert today["start_date"] == "2026-12-24"
    assert today["date"] == "2026-12-24"
    assert today["day"] is not None
    assert today["day"]["day"] == 1
    assert today["day"]["week"] == 1

    assert catchup_resp.status_code == 200, catchup_resp.get_json()
    catchup = catchup_resp.get_json()
    assert catchup["through_day"] == 1
    assert catchup["count"] == 1
    assert catchup["start_date"] == "2026-12-24"
    item = catchup["activities"][0]
    assert item["id"] == "w01-d01-exercise"
    assert item["available"] is True
    assert item["completed"] is False


# ---------------------------------------------------------------------------
# Multiple curricula per learner tests
# ---------------------------------------------------------------------------

_NAVENDU_ID = "11111111-1111-1111-1111-111111111111"
_VAISHNAVI_ID = "22222222-2222-2222-2222-222222222222"
_PROG_GSOC = "pppppppp-pppp-pppp-pppp-pppppppppppp"
_PROG_MAD = "mmmmmmmm-mmmm-mmmm-mmmm-mmmmmmmmmmmm"
_PROG_CUET = "cccccccc-cccc-cccc-cccc-cccccccccccc"


def _make_multi_curriculum(client, user_id: str, programme_ids: list[str]):
    """Configure mocks so the learner is assigned to the given programmes."""

    def _require_assigned(u: str, pid: str) -> dict[str, Any] | None:
        if u != user_id:
            return None
        if pid in programme_ids:
            return {"id": pid, "client_key": "prog-" + pid[:8], "title": "Programme " + pid[:8]}
        return None

    def _cloud_curriculum(u: str, pid: str) -> dict[str, Any] | None:
        if u != user_id or pid not in programme_ids:
            return None
        return {
            "programme": {
                "id": pid,
                "client_key": "prog-" + pid[:8],
                "title": "Programme " + pid[:8],
                "description": "Description for " + pid[:8],
                "days_per_week": 7,
                "daily_minutes": 90,
            },
            "weeks": [
                {
                    "id": "w1",
                    "week_number": 1,
                    "title": "Week 1",
                    "theme": "Foundations",
                    "objectives": [],
                    "status": "ready",
                }
            ],
            "activities": [
                {
                    "id": "act-1",
                    "week_id": "w1",
                    "activity_key": "w01-d01-exercise",
                    "day_number": 1,
                    "title": "Day 1 exercise",
                    "activity_type": "exercise",
                    "estimated_minutes": 90,
                    "body_markdown": "# Day 1\n",
                    "day_title": "Day 1",
                    "day_goal": "Goal 1",
                }
            ],
            "progress": [],
            "quizzes": [],
        }

    stack = ExitStack()
    stack.enter_context(patch("academy.api.require_assigned_programme", side_effect=_require_assigned))
    stack.enter_context(patch("academy.api._cloud_curriculum", side_effect=_cloud_curriculum))
    stack.enter_context(patch("academy.api.read_start_date_cloud", return_value=None))
    stack.enter_context(patch("academy.cloud.get_cloud_programme", side_effect=lambda u, pid: {"id": pid, "client_key": "prog-" + pid[:8], "title": "Programme " + pid[:8]}))
    return stack


def _make_assigned_programmes_list(programme_ids: list[str], user_id: str):
    """Mock cloud_list_assigned_programmes to return the given programmes."""

    def _listed(u: str) -> list[dict[str, Any]]:
        if u != user_id:
            return []
        return [
            {
                "id": pid,
                "client_key": "prog-" + pid[:8],
                "title": "Programme " + pid[:8],
                "description": "Description for " + pid[:8],
                "assigned_at": "2026-12-29T00:00:00Z",
            }
            for pid in programme_ids
        ]

    return patch("academy.api.cloud_list_assigned_programmes", side_effect=_listed)


def test_one_learner_sees_all_assigned_programmes(content_pack: Path, tmp_path: Path) -> None:
    """A learner assigned three curricula sees all three via /api/programmes."""
    client = _authenticated_client(content_pack, tmp_path)
    with client.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _NAVENDU_ID
    programme_ids = [_PROG_GSOC, _PROG_MAD, _PROG_CUET]

    with _make_assigned_programmes_list(programme_ids, _NAVENDU_ID):
        resp = client.get("/api/programmes")

    assert resp.status_code == 200
    data = resp.get_json()
    assert data["count"] == 3
    returned_ids = {p["id"] for p in data["programmes"]}
    assert returned_ids == set(programme_ids)


def test_another_learner_sees_only_own_programmes(content_pack: Path, tmp_path: Path) -> None:
    """Learner B sees only their own assigned curricula, not Learner A's."""
    navendu_progs = [_PROG_GSOC, _PROG_MAD]
    vaishnavi_progs = [_PROG_CUET]

    def _listed(u: str) -> list[dict[str, Any]]:
        if u == _NAVENDU_ID:
            return [
                {
                    "id": pid,
                    "client_key": "prog-" + pid[:8],
                    "title": "Programme " + pid[:8],
                    "description": "Description for " + pid[:8],
                    "assigned_at": "2026-12-29T00:00:00Z",
                }
                for pid in navendu_progs
            ]
        if u == _VAISHNAVI_ID:
            return [
                {
                    "id": pid,
                    "client_key": "prog-" + pid[:8],
                    "title": "Programme " + pid[:8],
                    "description": "Description for " + pid[:8],
                    "assigned_at": "2026-12-29T00:00:00Z",
                }
                for pid in vaishnavi_progs
            ]
        return []

    client_a = _authenticated_client(content_pack, tmp_path)
    with client_a.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _NAVENDU_ID

    client_b = _authenticated_client(content_pack, tmp_path)
    with client_b.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _VAISHNAVI_ID

    with patch("academy.api.cloud_list_assigned_programmes", side_effect=_listed):
        resp_a = client_a.get("/api/programmes")
        resp_b = client_b.get("/api/programmes")

    assert resp_a.status_code == 200
    assert resp_b.status_code == 200
    ids_a = {p["id"] for p in resp_a.get_json()["programmes"]}
    ids_b = {p["id"] for p in resp_b.get_json()["programmes"]}
    assert ids_a == set(navendu_progs)
    assert ids_b == set(vaishnavi_progs)
    assert ids_a.isdisjoint(ids_b)


def test_opening_one_curriculum_never_loads_anothers(
    content_pack: Path, tmp_path: Path
) -> None:
    """Opening curriculum P1 never returns P2's activities."""
    client = _authenticated_client(content_pack, tmp_path)
    with client.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _NAVENDU_ID

    with ExitStack() as stack:
        stack.enter_context(_make_multi_curriculum(client, _NAVENDU_ID, [_PROG_GSOC, _PROG_MAD]))
        resp = client.get(f"/api/programmes/{_PROG_GSOC}/programme")

    assert resp.status_code == 200
    data = resp.get_json()
    assert data["id"] == "prog-" + _PROG_GSOC[:8]
    # Verify no MAD-specific content leaked.
    assert "mad" not in str(data).lower()


def test_unassigned_learner_gets_empty_state(content_pack: Path, tmp_path: Path) -> None:
    """A learner with no assignments gets an empty programmes list."""
    client = _authenticated_client(content_pack, tmp_path)
    with client.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _VAISHNAVI_ID

    with _make_assigned_programmes_list([], _VAISHNAVI_ID):
        resp = client.get("/api/programmes")

    assert resp.status_code == 200
    assert resp.get_json()["count"] == 0
    assert resp.get_json()["programmes"] == []


def test_programme_without_assignment_is_rejected(
    content_pack: Path, tmp_path: Path
) -> None:
    """Requesting a programme the learner is not assigned to returns 404."""
    client = _authenticated_client(content_pack, tmp_path)
    with client.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _NAVENDU_ID

    with ExitStack() as stack:
        stack.enter_context(_make_multi_curriculum(client, _NAVENDU_ID, [_PROG_GSOC, _PROG_MAD]))
        resp = client.get(f"/api/programmes/{_PROG_CUET}/programme")

    assert resp.status_code == 404
    assert resp.get_json()["error"]["code"] == "programme_not_found"


def test_no_programme_id_returns_selection_required(
    content_pack: Path, tmp_path: Path
) -> None:
    """Curriculum-specific requests without a programme_id return 400."""
    client = _authenticated_client(content_pack, tmp_path)
    with client.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _NAVENDU_ID

    resp = client.get("/api/programme")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "programme_selection_required"

    resp = client.get("/api/today")
    assert resp.status_code == 400
    assert resp.get_json()["error"]["code"] == "programme_selection_required"


def test_admin_requires_configuration_or_rejects(
    content_pack: Path, tmp_path: Path
) -> None:
    """Non-admin users cannot modify assignments; fail closed when ADMIN_USER_IDS missing."""
    client = _authenticated_client(content_pack, tmp_path)
    with client.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _NAVENDU_ID

    # No ADMIN_USER_IDS configured -> fail closed.
    resp = client.post(
        "/api/admin/assignments",
        json={"owner_id": _VAISHNAVI_ID, "programme_id": _PROG_GSOC},
    )
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "admin_required"

    resp = client.delete(
        "/api/admin/assignments",
        json={"owner_id": _VAISHNAVI_ID, "programme_id": _PROG_GSOC},
    )
    assert resp.status_code == 403
    assert resp.get_json()["error"]["code"] == "admin_required"


@pytest.mark.parametrize("method, expected", [("POST", 201), ("DELETE", 200)])
def test_assignment_actor_and_backend_responses(content_pack, tmp_path, method, expected):
    client = _authenticated_client(content_pack, tmp_path)
    client.application.config.update(
        ADMIN_USER_IDS=_NAVENDU_ID,
        SUPABASE_URL="https://academy.invalid",
        SUPABASE_SERVICE_ROLE_KEY="fixture-only",
    )
    path = "/api/admin/assignments"
    data = {"owner_id": _NAVENDU_ID, "programme_id": _PROG_GSOC}
    with patch("academy.account.httpx.Client") as transport:
        assert client.open(path, method=method, json=data).status_code == 403
        transport.assert_not_called()
        with client.session_transaction() as sess:
            sess[SESSION_USER_KEY] = _NAVENDU_ID
        data["owner_id"] = _VAISHNAVI_ID
        call = getattr(transport.return_value.__enter__.return_value, method.lower())
        call.return_value.is_error = False
        result = client.open(path, method=method, json=data)
        assert result.status_code == expected
        assert result.get_json()["owner_id"] == _VAISHNAVI_ID
        assert b"fixture-only" not in result.data
        if method == "POST":
            assert call.call_args.kwargs["json"] == data
        else:
            assert call.call_args.kwargs["params"] == {k: f"eq.{v}" for k, v in data.items()}

        call.return_value.is_error = True
        call.return_value.text = "fixture-only"
        for error in (None, OSError("fixture-only")):
            call.side_effect = error
            result = client.open(path, method=method, json=data)
            assert result.status_code == 502
            assert b"fixture-only" not in result.data


def test_programme_switching_does_not_leak_data(
    content_pack: Path, tmp_path: Path
) -> None:
    """Switching between programmes never leaks previously selected curriculum data."""
    client = _authenticated_client(content_pack, tmp_path)
    with client.session_transaction() as sess:
        sess[SESSION_USER_KEY] = _NAVENDU_ID

    with ExitStack() as stack:
        stack.enter_context(_make_multi_curriculum(client, _NAVENDU_ID, [_PROG_GSOC, _PROG_MAD]))
        # Open GSOC curriculum.
        gsoc_resp = client.get(f"/api/programmes/{_PROG_GSOC}/programme")
        assert gsoc_resp.status_code == 200
        gsoc_data = gsoc_resp.get_json()
        assert gsoc_data["id"] == "prog-" + _PROG_GSOC[:8]

        # Switch to MAD-1 curriculum.
        mad_resp = client.get(f"/api/programmes/{_PROG_MAD}/programme")
        assert mad_resp.status_code == 200
        mad_data = mad_resp.get_json()
        assert mad_data["id"] == "prog-" + _PROG_MAD[:8]

        # MAD-1 response must not contain GSOC content.
        assert _PROG_GSOC not in str(mad_data)
        assert "prog-" + _PROG_GSOC[:8] not in str(mad_data)

        # Going back to GSOC still shows GSOC content.
        gsoc_resp2 = client.get(f"/api/programmes/{_PROG_GSOC}/programme")
        assert gsoc_resp2.status_code == 200
        gsoc_data2 = gsoc_resp2.get_json()
        assert gsoc_data2["id"] == "prog-" + _PROG_GSOC[:8]
