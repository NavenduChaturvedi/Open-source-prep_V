from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

import pytest

from academy import create_app, learning, outbox, quiz
from academy.content import load_programme
from academy.db import connect, init_db
from support import install_quiz_activity, sample_quiz, write_json

CORRECT_ANSWERS = {
    "q1": "b",
    "q2": ["a", "c"],
    "q3": True,
    "q4": "git status",
}
UUID7_RE = re.compile(
    r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
)
SENSITIVE_QUIZ_TOKENS = (
    "answers",
    "submitted_answer",
    "accepted_answers",
    "correct_answer",
    "questions",
    "prompt",
    "options",
    "explanation",
    "SECRET-EXPLANATION",
    "snapshot",
    "git status",
)


def _connection(tmp_path: Path, name: str = "outbox.sqlite3") -> sqlite3.Connection:
    db_path = tmp_path / name
    init_db(db_path)
    return connect(db_path)


def _events(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute(
        "SELECT * FROM outbox_events ORDER BY seq"
    ).fetchall()


def _write_second_pack(root: Path, *, programme_id: str, title: str) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    relative = "days/day-01.md"
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Day 1\n\nIndependent programme content.\n", encoding="utf-8")
    write_json(
        root / "programme.json",
        {
            "id": programme_id,
            "title": title,
            "description": "Second local programme for outbox isolation tests.",
            "format": "academy-programme",
            "total_weeks": 1,
            "total_days": 1,
            "days_per_week": 1,
            "daily_minutes": 30,
            "days": [
                {
                    "day": 1,
                    "title": "Day 1",
                    "goal": "Goal 1",
                    "activities": [
                        {
                            "id": "w01-d01.exercise",
                            "type": "exercise",
                            "title": "Lesson 1",
                            "minutes": 30,
                            "file": relative,
                        }
                    ],
                }
            ],
        },
    )
    return root


def test_completion_and_undo_create_one_event_per_state_change(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    programme = load_programme(pack)
    activity = programme.weeks[0].days[0].activities[0]
    connection = _connection(tmp_path)
    try:
        assert outbox.is_programme_shared(connection, programme.id) is False
        outbox.set_programme_shared(connection, programme.id, True)

        learning.complete_activity(
            connection,
            programme,
            activity.id,
            completed_at="2026-12-24T10:00:00Z",
        )
        # Re-completing an already complete activity is a no-op for events.
        learning.complete_activity(
            connection,
            programme,
            activity.id,
            completed_at="2026-12-24T10:05:00Z",
        )
        events = _events(connection)
        assert len(events) == 1
        first = events[0]
        assert UUID7_RE.fullmatch(first["id"])
        assert first["programme_id"] == programme.id
        assert first["event_type"] == "activity_completed"
        assert first["activity_ref"] == activity.id
        assert first["activity_type"] == activity.type
        assert first["revision"] == 1
        assert first["estimated_minutes"] == activity.minutes
        assert first["occurred_at"] == "2026-12-24T10:00:00Z"
        assert first["created_at"] == "2026-12-24T10:00:00Z"
        assert first["status"] == "pending"
        assert first["attempt_ref"] is None
        assert json.loads(first["summary_json"]) == {
            "title": activity.title,
            "week": 1,
            "day": 1,
        }

        _, _, _, removed = learning.undo_activity(
            connection, programme, activity.id
        )
        assert removed is True
        # Repeated undo is a no-op for events.
        _, _, _, removed_again = learning.undo_activity(
            connection, programme, activity.id
        )
        assert removed_again is False

        events = _events(connection)
        assert len(events) == 2
        second = events[1]
        assert UUID7_RE.fullmatch(second["id"])
        assert second["id"] != first["id"]
        assert second["event_type"] == "activity_undone"
        assert second["activity_ref"] == activity.id
        assert second["revision"] == 2
        assert second["occurred_at"].endswith("Z")
        assert second["status"] == "pending"
        assert json.loads(second["summary_json"]) == json.loads(
            first["summary_json"]
        )
        assert outbox.outbox_summary(connection) == {
            "total": 2,
            "by_status": {
                "pending": 2,
                "synced": 0,
                "blocked": 0,
                "failed": 0,
            },
            "by_type": {
                "activity_completed": 1,
                "activity_undone": 1,
                "quiz_attempt_recorded": 0,
            },
        }
    finally:
        connection.close()


def test_private_programme_generates_no_events(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    install_quiz_activity(
        pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz(), day_index=0
    )
    programme = load_programme(pack)
    exercise = programme.weeks[0].days[1].activities[0]
    connection = _connection(tmp_path)
    try:
        assert outbox.is_programme_shared(connection, programme.id) is False
        learning.complete_activity(connection, programme, exercise.id)
        learning.undo_activity(connection, programme, exercise.id)
        attempt, created = quiz.submit_attempt(
            connection,
            programme,
            "quiz-w01",
            CORRECT_ANSWERS,
            submitted_at="2026-12-24T10:00:00Z",
        )
        assert created is True
        assert attempt["score"] == 6
        assert connection.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0] == 1
        assert _events(connection) == []
        assert outbox.outbox_summary(connection)["total"] == 0
    finally:
        connection.close()


def test_quiz_attempt_creates_one_minimal_event_with_stable_reference(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    install_quiz_activity(
        pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz(), day_index=0
    )
    programme = load_programme(pack)
    quiz_activity = programme.weeks[0].days[0].activities[0]
    connection = _connection(tmp_path)
    try:
        outbox.set_programme_shared(connection, programme.id, True)
        attempt, created = quiz.submit_attempt(
            connection,
            programme,
            "quiz-w01",
            CORRECT_ANSWERS,
            submission_key="submission-1",
            submitted_at="2026-12-24T10:00:00Z",
        )
        assert created is True
        replay, replay_created = quiz.submit_attempt(
            connection,
            programme,
            "quiz-w01",
            CORRECT_ANSWERS,
            submission_key="submission-1",
            submitted_at="2026-12-24T10:05:00Z",
        )
        assert replay_created is False
        assert replay == attempt

        events = _events(connection)
        assert len(events) == 1
        event = events[0]
        attempt_row = connection.execute(
            "SELECT attempt_ref FROM quiz_attempts WHERE id = ?", (attempt["id"],)
        ).fetchone()
        assert attempt_row is not None
        attempt_ref = attempt_row["attempt_ref"]
        assert UUID7_RE.fullmatch(event["id"])
        assert UUID7_RE.fullmatch(attempt_ref)
        assert event["programme_id"] == programme.id
        assert event["event_type"] == "quiz_attempt_recorded"
        assert event["activity_ref"] == quiz_activity.id
        assert event["activity_type"] == "quiz"
        assert event["revision"] == 1
        assert event["estimated_minutes"] == quiz_activity.minutes
        assert event["occurred_at"] == "2026-12-24T10:00:00Z"
        assert event["status"] == "pending"
        assert event["attempt_ref"] == attempt_ref
        summary = json.loads(event["summary_json"])
        assert set(summary) == {
            "title",
            "week",
            "day",
            "quiz_id",
            "attempt_ref",
            "score",
            "max_score",
            "passed",
            "percentage",
            "content_version",
            "scoring_version",
        }
        assert summary == {
            "title": quiz_activity.title,
            "week": 1,
            "day": 1,
            "quiz_id": "quiz-w01",
            "attempt_ref": attempt_ref,
            "score": 6,
            "max_score": 6,
            "passed": True,
            "percentage": 100.0,
            "content_version": attempt["content_version"],
            "scoring_version": 1,
        }
        for token in SENSITIVE_QUIZ_TOKENS:
            assert token not in event["summary_json"]
    finally:
        connection.close()


def test_failed_event_insert_rolls_back_activity_progress(
    make_content_pack, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    programme = load_programme(pack)
    activity_id = programme.weeks[0].days[0].activities[0].id
    connection = _connection(tmp_path)
    try:
        outbox.set_programme_shared(connection, programme.id, True)

        def fail_event(*_args, **_kwargs):
            raise RuntimeError("simulated outbox failure")

        monkeypatch.setattr(outbox, "enqueue_activity_event", fail_event)
        with pytest.raises(RuntimeError, match="simulated outbox failure"):
            learning.complete_activity(
                connection,
                programme,
                activity_id,
                completed_at="2026-12-24T10:00:00Z",
            )

        assert not connection.in_transaction
        assert (
            connection.execute("SELECT COUNT(*) FROM activity_progress").fetchone()[0]
            == 0
        )
        assert _events(connection) == []
    finally:
        connection.close()


def test_failed_event_insert_rolls_back_quiz_attempt_and_progress(
    make_content_pack, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    install_quiz_activity(
        pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz(), day_index=0
    )
    programme = load_programme(pack)
    connection = _connection(tmp_path)
    try:
        outbox.set_programme_shared(connection, programme.id, True)

        def fail_event(*_args, **_kwargs):
            raise RuntimeError("simulated outbox failure")

        monkeypatch.setattr(outbox, "enqueue_quiz_attempt_event", fail_event)
        with pytest.raises(RuntimeError, match="simulated outbox failure"):
            quiz.submit_attempt(
                connection,
                programme,
                "quiz-w01",
                CORRECT_ANSWERS,
                submitted_at="2026-12-24T10:00:00Z",
            )

        assert not connection.in_transaction
        assert connection.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0] == 0
        assert (
            connection.execute("SELECT COUNT(*) FROM activity_progress").fetchone()[0]
            == 0
        )
        assert _events(connection) == []
    finally:
        connection.close()


def test_outbox_statuses_and_inspection_service(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    programme = load_programme(pack)
    activity_id = programme.weeks[0].days[0].activities[0].id
    connection = _connection(tmp_path)
    try:
        outbox.set_programme_shared(connection, programme.id, True)
        for index, timestamp in enumerate(
            (
                "2026-12-24T10:00:00Z",
                "2026-12-24T10:01:00Z",
                "2026-12-24T10:02:00Z",
                "2026-12-24T10:03:00Z",
            )
        ):
            if index % 2 == 0:
                learning.complete_activity(
                    connection, programme, activity_id, completed_at=timestamp
                )
            else:
                learning.undo_activity(connection, programme, activity_id)

        events = _events(connection)
        assert len(events) == 4
        for event, status in zip(
            events, ("pending", "synced", "blocked", "failed")
        ):
            outbox.set_event_status(connection, event["id"], status)

        summary = outbox.outbox_summary(connection)
        assert summary["total"] == 4
        assert summary["by_status"] == {
            "pending": 1,
            "synced": 1,
            "blocked": 1,
            "failed": 1,
        }
        stored = {
            row["status"]: row["acked_at"]
            for row in _events(connection)
        }
        assert stored["pending"] is None
        assert stored["blocked"] is None
        assert stored["failed"] is None
        assert stored["synced"] is not None

        with pytest.raises(ValueError):
            outbox.set_event_status(connection, events[0]["id"], "unknown")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "UPDATE outbox_events SET status = 'unknown' WHERE id = ?",
                (events[0]["id"],),
            )
        connection.rollback()
    finally:
        connection.close()


def test_programme_isolation_and_internal_api(
    make_content_pack, tmp_path: Path
) -> None:
    legacy_pack = make_content_pack(ready_weeks=(1,), name="legacy-outbox")
    second_pack = _write_second_pack(
        tmp_path / "second", programme_id="second-programme", title="Second"
    )
    db_path = tmp_path / "isolation.sqlite3"
    app = create_app(
        {
            "DATABASE": str(db_path),
            "CONTENT_DIR": str(legacy_pack),
            "PROGRAMME_DIRS": [str(second_pack)],
            "TESTING": True,
        }
    )
    client = app.test_client()

    listing = client.get("/api/programmes").get_json()
    assert {item["id"]: item["shared"] for item in listing["programmes"]} == {
        "gsoc-academy": False,
        "second-programme": False,
    }
    for programme_id in ("gsoc-academy", "second-programme"):
        response = client.put(
            f"/api/programmes/{programme_id}/visibility",
            json={"shared": True},
        )
        assert response.status_code == 200
        assert response.get_json() == {"id": programme_id, "shared": True}
    assert client.put(
        "/api/programmes/second-programme/visibility", json={"shared": "yes"}
    ).status_code == 400
    assert client.put(
        "/api/programmes/missing/visibility", json={"shared": True}
    ).status_code == 404

    assert (
        client.post("/api/activities/w01-d01.exercise/complete").status_code == 200
    )
    assert (
        client.post(
            "/api/programmes/second-programme/activities/w01-d01.exercise/complete"
        ).status_code
        == 200
    )

    connection = connect(db_path)
    try:
        events = _events(connection)
        assert len(events) == 2
        assert len({event["id"] for event in events}) == 2
        assert {
            event["programme_id"] for event in events
        } == {"gsoc-academy", "second-programme"}
        assert {event["activity_ref"] for event in events} == {"w01-d01.exercise"}
        legacy_event = next(
            event for event in events if event["programme_id"] == "gsoc-academy"
        )
        second_event = next(
            event for event in events if event["programme_id"] == "second-programme"
        )
        outbox.set_event_status(connection, legacy_event["id"], "blocked")
    finally:
        connection.close()

    all_status = client.get("/api/internal/outbox").get_json()
    assert all_status == {
        "total": 2,
        "by_status": {
            "pending": 1,
            "synced": 0,
            "blocked": 1,
            "failed": 0,
        },
        "by_type": {
            "activity_completed": 2,
            "activity_undone": 0,
            "quiz_attempt_recorded": 0,
        },
    }
    legacy_status = client.get(
        "/api/internal/outbox?programme_id=gsoc-academy"
    ).get_json()
    assert legacy_status["total"] == 1
    assert legacy_status["by_status"]["blocked"] == 1
    second_status = client.get(
        "/api/internal/outbox?programme_id=second-programme"
    ).get_json()
    assert second_status["total"] == 1
    assert second_status["by_status"]["pending"] == 1
    assert client.get(
        "/api/internal/outbox?programme_id=missing"
    ).status_code == 404

    # Making the second programme private stops further events for it only.
    assert client.put(
        "/api/programmes/second-programme/visibility", json={"shared": False}
    ).get_json() == {"id": "second-programme", "shared": False}
    assert (
        client.delete(
            "/api/programmes/second-programme/activities/w01-d01.exercise/complete"
        ).status_code
        == 200
    )
    assert client.delete(
        "/api/activities/w01-d01.exercise/complete"
    ).status_code == 200
    assert client.get(
        "/api/internal/outbox?programme_id=second-programme"
    ).get_json()["total"] == 1
    assert client.get(
        "/api/internal/outbox?programme_id=gsoc-academy"
    ).get_json()["total"] == 2


def test_reads_and_settings_do_not_generate_events(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(ready_weeks=(1,))
    install_quiz_activity(
        pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz(), day_index=0
    )
    db_path = tmp_path / "reads.sqlite3"
    app = create_app(
        {
            "DATABASE": str(db_path),
            "CONTENT_DIR": str(pack),
            "TESTING": True,
        }
    )
    client = app.test_client()
    assert client.put(
        "/api/programmes/gsoc-academy/visibility", json={"shared": True}
    ).status_code == 200
    assert client.get("/api/programme").status_code == 200
    assert client.get("/api/weeks/1").status_code == 200
    assert client.get("/api/activities/w01-d01.quiz").status_code == 200
    assert client.get("/api/quizzes/quiz-w01").status_code == 200
    assert client.put(
        "/api/settings/start-date", json={"start_date": "2026-12-24"}
    ).status_code == 200
    assert client.get("/api/today?date=2026-12-24").status_code == 200
    assert client.get("/api/internal/outbox").get_json()["total"] == 0
