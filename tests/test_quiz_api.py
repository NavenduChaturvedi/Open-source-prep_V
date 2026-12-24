from __future__ import annotations

import json
from pathlib import Path

from academy import create_app
from academy.db import connect
from support import install_quiz_activity, sample_quiz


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


def _quiz_client(
    make_content_pack,
    tmp_path: Path,
    *,
    db_name: str = "quiz-api.sqlite3",
    include_outline_quiz: bool = False,
):
    pack = make_content_pack()
    install_quiz_activity(pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz())
    if include_outline_quiz:
        install_quiz_activity(
            pack, 2, "weeks/week-02/quiz-w02.json", sample_quiz("quiz-w02")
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


def test_quiz_retrieval_is_safe_and_limited_to_ready_weeks(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, _db_path = _quiz_client(
        make_content_pack,
        tmp_path,
        include_outline_quiz=True,
    )

    response = client.get("/api/quizzes/quiz-w01")
    assert response.status_code == 200
    data = response.get_json()
    assert set(data) == {
        "id",
        "title",
        "pass_percentage",
        "question_count",
        "max_score",
        "activity_id",
        "week",
        "day",
        "questions",
    }
    assert data["id"] == "quiz-w01"
    assert data["title"] == "Week 1 check"
    assert data["pass_percentage"] == 70
    assert data["question_count"] == 4
    assert data["max_score"] == 6
    assert data["activity_id"] == "w01-d01.quiz"
    assert data["week"] == 1
    assert data["day"] == 1
    assert [item["id"] for item in data["questions"]] == [
        "q1",
        "q2",
        "q3",
        "q4",
    ]
    for item in data["questions"]:
        assert set(item) == {"id", "type", "prompt", "points", "options"}
        for option in item["options"]:
            assert set(option) == {"id", "text"}
    assert data["questions"][0]["options"] == [
        {"id": "a", "text": "git log"},
        {"id": "b", "text": "git status"},
    ]
    assert data["questions"][2]["options"] == []

    body = response.get_data(as_text=True)
    assert "SECRET-EXPLANATION" not in body
    for forbidden in ('"answer"', '"accepted_answers"', '"explanation"'):
        assert forbidden not in body

    for quiz_id in ("quiz-w02", "unknown"):
        missing = client.get(f"/api/quizzes/{quiz_id}")
        assert missing.status_code == 404
        assert missing.get_json()["error"]["code"] == "quiz_not_found"

        rejected = client.post(
            f"/api/quizzes/{quiz_id}/attempts",
            json={"answers": CORRECT_ANSWERS},
        )
        assert rejected.status_code == 404
        assert rejected.get_json()["error"]["code"] == "quiz_not_found"

        listing = client.get(f"/api/quizzes/{quiz_id}/attempts")
        assert listing.status_code == 404
        assert listing.get_json()["error"]["code"] == "quiz_not_found"

    assert client.get("/api/quizzes/quiz-w01/attempts").get_json() == {
        "quiz_id": "quiz-w01",
        "count": 0,
        "attempts": [],
    }
    missing_attempt = client.get("/api/attempts/999")
    assert missing_attempt.status_code == 404
    assert missing_attempt.get_json()["error"]["code"] == "attempt_not_found"


def test_passing_submission_scores_persists_and_completes_activity(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, db_path = _quiz_client(make_content_pack, tmp_path)

    assert (
        client.get("/api/activities/w01-d01.quiz").get_json()["completed"]
        is False
    )
    response = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": CORRECT_ANSWERS},
    )
    assert response.status_code == 201
    attempt = response.get_json()

    assert isinstance(attempt["id"], int)
    assert attempt["quiz_id"] == "quiz-w01"
    assert attempt["score"] == 6
    assert attempt["max_score"] == 6
    assert attempt["percentage"] == 100.0
    assert attempt["passed"] is True
    assert attempt["pass_percentage"] == 70
    assert attempt["scoring_version"] == 1
    assert attempt["content_version"].startswith("sha256:")
    assert attempt["submitted_at"].endswith("Z")
    assert attempt["answers"] == CORRECT_ANSWERS
    assert len(attempt["questions"]) == 4
    assert [item["correct"] for item in attempt["questions"]] == [True] * 4
    assert attempt["questions"][0]["correct_answer"] == "b"
    assert attempt["questions"][1]["correct_answer"] == ["a", "c"]
    assert attempt["questions"][2]["correct_answer"] is True
    assert attempt["questions"][3]["accepted_answers"] == [
        "git status",
        "git  status",
    ]
    body = response.get_data(as_text=True)
    assert "SECRET-EXPLANATION" in body

    activity = client.get("/api/activities/w01-d01.quiz").get_json()
    assert activity["completed"] is True
    assert activity["completed_at"] == attempt["submitted_at"]
    assert client.get("/api/days/1").get_json()["progress"]["completed"] == 1

    listing = client.get("/api/quizzes/quiz-w01/attempts")
    assert listing.status_code == 200
    assert listing.get_json() == {
        "quiz_id": "quiz-w01",
        "count": 1,
        "attempts": [attempt],
    }
    detail = client.get(f"/api/attempts/{attempt['id']}")
    assert detail.status_code == 200
    assert detail.get_json() == attempt

    connection = connect(db_path)
    try:
        row = connection.execute("SELECT * FROM quiz_attempts").fetchone()
        assert row["quiz_id"] == "quiz-w01"
        assert row["score"] == 6
        assert row["max_score"] == 6
        assert row["passed"] == 1
        snapshot = json.loads(row["quiz_snapshot_json"])
        assert snapshot["id"] == "quiz-w01"
        assert snapshot["questions"][0]["answer"] == "b"
        assert json.loads(row["answers_json"]) == CORRECT_ANSWERS
        stored_result = json.loads(row["result_json"])
        assert stored_result["passed"] is True
        assert stored_result["questions"][0]["explanation"].startswith(
            "SECRET-EXPLANATION"
        )
    finally:
        connection.close()


def test_failing_submission_scores_without_partial_credit_and_still_completes(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, _db_path = _quiz_client(make_content_pack, tmp_path)

    response = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": FAILING_ANSWERS},
    )
    assert response.status_code == 201
    attempt = response.get_json()

    assert attempt["score"] == 1
    assert attempt["max_score"] == 6
    assert attempt["percentage"] == 16.67
    assert attempt["passed"] is False
    assert attempt["pass_percentage"] == 70
    by_id = {item["id"]: item for item in attempt["questions"]}
    assert by_id["q1"]["correct"] is False
    assert by_id["q1"]["points_awarded"] == 0
    assert by_id["q2"]["correct"] is False
    assert by_id["q2"]["points_awarded"] == 0
    assert by_id["q3"]["correct"] is True
    assert by_id["q3"]["points_awarded"] == 1
    assert by_id["q4"]["correct"] is False
    assert by_id["q4"]["points_awarded"] == 0
    assert all("SECRET-EXPLANATION" in item["explanation"] for item in attempt["questions"])

    activity = client.get("/api/activities/w01-d01.quiz").get_json()
    assert activity["completed"] is True
    assert activity["completed_at"] == attempt["submitted_at"]


def test_partial_answers_are_allowed_and_unanswered_questions_score_zero(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, _db_path = _quiz_client(make_content_pack, tmp_path)

    response = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": {"q1": "b"}},
    )
    assert response.status_code == 201
    attempt = response.get_json()
    assert attempt["score"] == 2
    assert attempt["max_score"] == 6
    assert attempt["percentage"] == 33.33
    assert attempt["passed"] is False
    assert attempt["answers"] == {"q1": "b"}
    by_id = {item["id"]: item for item in attempt["questions"]}
    assert by_id["q1"]["answered"] is True
    assert by_id["q1"]["correct"] is True
    assert by_id["q2"]["answered"] is False
    assert by_id["q2"]["submitted_answer"] is None
    assert by_id["q2"]["correct"] is False
    assert by_id["q2"]["points_awarded"] == 0


def test_multiple_attempts_persist_and_historical_attempt_remains_immutable(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, pack, db_path = _quiz_client(make_content_pack, tmp_path)

    first_response = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": FAILING_ANSWERS},
    )
    assert first_response.status_code == 201
    first = first_response.get_json()

    connection = connect(db_path)
    try:
        first_row_before = dict(
            connection.execute(
                "SELECT * FROM quiz_attempts WHERE id = ?", (first["id"],)
            ).fetchone()
        )
    finally:
        connection.close()

    second_response = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": CORRECT_ANSWERS},
    )
    assert second_response.status_code == 201
    second = second_response.get_json()
    assert second["id"] != first["id"]
    assert second["passed"] is True

    connection = connect(db_path)
    try:
        first_row_after = dict(
            connection.execute(
                "SELECT * FROM quiz_attempts WHERE id = ?", (first["id"],)
            ).fetchone()
        )
        assert first_row_after == first_row_before
        assert connection.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0] == 2
    finally:
        connection.close()

    listing = client.get("/api/quizzes/quiz-w01/attempts").get_json()
    assert listing["count"] == 2
    assert [item["id"] for item in listing["attempts"]] == [
        second["id"],
        first["id"],
    ]
    assert listing["attempts"][0] == second
    assert listing["attempts"][1] == first
    assert client.get(f"/api/attempts/{first['id']}").get_json() == first

    # The first completion timestamp is preserved across later attempts.
    activity = client.get("/api/activities/w01-d01.quiz").get_json()
    assert activity["completed"] is True
    assert activity["completed_at"] == first["submitted_at"]

    # A fresh application instance reads the same historical attempts.
    restarted_app = create_app(
        {
            "DATABASE": str(db_path),
            "CONTENT_DIR": str(pack),
            "TESTING": True,
        }
    )
    restarted = restarted_app.test_client()
    restarted_listing = restarted.get("/api/quizzes/quiz-w01/attempts").get_json()
    assert restarted_listing["count"] == 2
    assert restarted.get(f"/api/attempts/{first['id']}").get_json() == first


def test_manual_quiz_completion_is_rejected_but_other_activities_still_work(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, _db_path = _quiz_client(make_content_pack, tmp_path)

    manual = client.post("/api/activities/w01-d01.quiz/complete")
    assert manual.status_code == 409
    assert manual.get_json()["error"]["code"] == "quiz_submission_required"
    assert "SECRET-EXPLANATION" not in manual.get_data(as_text=True)

    manual_undo = client.delete("/api/activities/w01-d01.quiz/complete")
    assert manual_undo.status_code == 409
    assert manual_undo.get_json()["error"]["code"] == "quiz_submission_required"
    assert (
        client.get("/api/activities/w01-d01.quiz").get_json()["completed"]
        is False
    )

    # Non-quiz activities keep the ordinary manual completion behaviour.
    completed = client.post("/api/activities/w01-d02.exercise/complete")
    assert completed.status_code == 200
    assert completed.get_json()["completed"] is True
    completed_at = completed.get_json()["completed_at"]
    assert isinstance(completed_at, str) and completed_at.endswith("Z")
    again = client.post("/api/activities/w01-d02.exercise/complete")
    assert again.status_code == 200
    assert again.get_json()["completed_at"] == completed_at
    undone = client.delete("/api/activities/w01-d02.exercise/complete")
    assert undone.status_code == 200
    assert undone.get_json()["completed"] is False

    submitted = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": CORRECT_ANSWERS},
    )
    assert submitted.status_code == 201
    attempt = submitted.get_json()
    activity = client.get("/api/activities/w01-d01.quiz").get_json()
    assert activity["completed"] is True
    assert activity["completed_at"] == attempt["submitted_at"]

    # A completed quiz still cannot be manually re-completed or undone.
    assert client.post("/api/activities/w01-d01.quiz/complete").status_code == 409
    assert client.delete("/api/activities/w01-d01.quiz/complete").status_code == 409
    still_completed = client.get("/api/activities/w01-d01.quiz").get_json()
    assert still_completed["completed"] is True
    assert still_completed["completed_at"] == attempt["submitted_at"]


def test_malformed_and_invalid_submissions_are_rejected_without_side_effects(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, db_path = _quiz_client(make_content_pack, tmp_path)
    url = "/api/quizzes/quiz-w01/attempts"

    cases: list[tuple[dict[str, object], int, str]] = [
        (
            {"data": "answers=not-json", "content_type": "application/x-www-form-urlencoded"},
            400,
            "invalid_json",
        ),
        ({"json": []}, 400, "invalid_json"),
        ({"json": {}}, 400, "invalid_request"),
        ({"json": {"score": 6}}, 400, "invalid_request"),
        (
            {"json": {"answers": CORRECT_ANSWERS, "score": 6}},
            400,
            "invalid_request",
        ),
        (
            {"json": {"answers": CORRECT_ANSWERS, "passed": True}},
            400,
            "invalid_request",
        ),
        (
            {"json": {"answers": CORRECT_ANSWERS, "percentage": 100}},
            400,
            "invalid_request",
        ),
        ({"json": {"answers": ["b"]}}, 400, "invalid_answers"),
        ({"json": {"answers": {"missing": "b"}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q1": "z"}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q1": 1}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q1": None}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q2": "a"}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q2": ["z"]}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q2": ["a", "a"]}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q3": "true"}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q3": 1}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q4": True}}}, 400, "invalid_answers"),
        ({"json": {"answers": {"q4": ["git status"]}}}, 400, "invalid_answers"),
    ]

    for kwargs, expected_status, expected_code in cases:
        response = client.post(url, **kwargs)
        assert response.status_code == expected_status, kwargs
        assert response.get_json()["error"]["code"] == expected_code
        assert "SECRET-EXPLANATION" not in response.get_data(as_text=True)
        assert _attempt_count(db_path) == 0
        assert (
            client.get("/api/activities/w01-d01.quiz").get_json()["completed"]
            is False
        )


def test_idempotency_keys_prevent_duplicate_attempts_and_conflicts(
    make_content_pack, tmp_path: Path
) -> None:
    _app, client, _pack, db_path = _quiz_client(
        make_content_pack, tmp_path, db_name="idempotency.sqlite3"
    )
    url = "/api/quizzes/quiz-w01/attempts"

    first_response = client.post(
        url,
        json={"answers": CORRECT_ANSWERS},
        headers={"Idempotency-Key": "attempt-key-1"},
    )
    assert first_response.status_code == 201
    first = first_response.get_json()

    replay = client.post(
        url,
        json={"answers": CORRECT_ANSWERS},
        headers={"Idempotency-Key": "attempt-key-1"},
    )
    assert replay.status_code == 200
    assert replay.get_json() == first
    assert _attempt_count(db_path) == 1
    assert client.get("/api/quizzes/quiz-w01/attempts").get_json()["count"] == 1

    conflict = client.post(
        url,
        json={"answers": FAILING_ANSWERS},
        headers={"Idempotency-Key": "attempt-key-1"},
    )
    assert conflict.status_code == 409
    assert conflict.get_json()["error"]["code"] == "idempotency_conflict"
    assert _attempt_count(db_path) == 1
    assert client.get(f"/api/attempts/{first['id']}").get_json() == first

    # A body submission_id works the same way.
    body_first = client.post(
        url,
        json={"answers": FAILING_ANSWERS, "submission_id": "body-key"},
    )
    assert body_first.status_code == 201
    body_attempt = body_first.get_json()
    assert body_attempt["id"] != first["id"]
    body_replay = client.post(
        url,
        json={"answers": FAILING_ANSWERS, "submission_id": "body-key"},
    )
    assert body_replay.status_code == 200
    assert body_replay.get_json() == body_attempt
    assert _attempt_count(db_path) == 2

    both_first = client.post(
        url,
        json={"answers": {"q1": "b"}, "submission_id": "both-key"},
        headers={"Idempotency-Key": "both-key"},
    )
    assert both_first.status_code == 201
    both_replay = client.post(
        url,
        json={"answers": {"q1": "b"}, "submission_id": "both-key"},
        headers={"Idempotency-Key": "both-key"},
    )
    assert both_replay.status_code == 200
    assert both_replay.get_json() == both_first.get_json()
    assert _attempt_count(db_path) == 3

    invalid_requests = [
        (
            {"json": {"answers": CORRECT_ANSWERS, "submission_id": "body-key"}},
            {"Idempotency-Key": "different-key"},
        ),
        (
            {"json": {"answers": CORRECT_ANSWERS}},
            {"Idempotency-Key": "   "},
        ),
        (
            {"json": {"answers": CORRECT_ANSWERS, "submission_id": "   "}},
            {},
        ),
        (
            {"json": {"answers": CORRECT_ANSWERS, "submission_id": "x" * 201}},
            {},
        ),
        (
            {"json": {"answers": CORRECT_ANSWERS}},
            {"Idempotency-Key": "x" * 201},
        ),
    ]
    for request_kwargs, headers in invalid_requests:
        response = client.post(url, headers=headers, **request_kwargs)
        assert response.status_code == 400
        assert response.get_json()["error"]["code"] == "invalid_request"
    assert _attempt_count(db_path) == 3
