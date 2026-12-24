from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from academy import create_app
from academy.db import (
    SCHEMA_VERSION,
    DatabaseVersionError,
    connect,
    get_db,
    init_db,
)

EXPECTED_TABLES = {
    "settings",
    "programmes",
    "programme_settings",
    "activity_progress",
    "quiz_attempts",
    "activity_notes",
    "outbox_events",
    "sync_state",
    "question_banks",
    "question_bank_questions",
}


def _table_names(connection: sqlite3.Connection) -> set[str]:
    rows = connection.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    return {row[0] for row in rows}


def _insert_attempt(
    connection: sqlite3.Connection,
    *,
    score: int = 1,
    max_score: int = 2,
    passed: int = 1,
) -> None:
    connection.execute(
        """
        INSERT INTO quiz_attempts (
            quiz_id, content_version, scoring_version, quiz_snapshot_json,
            answers_json, result_json, score, max_score, passed, submitted_at,
            programme_id, attempt_ref
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            "quiz-w01",
            "content-hash-abc",
            1,
            json.dumps({"id": "quiz-w01", "questions": [{"id": "q1"}]}),
            json.dumps({"q1": "b"}),
            json.dumps({"q1": {"correct": True, "awarded": 1}}),
            score,
            max_score,
            passed,
            "2026-12-24T10:00:00Z",
            "gsoc-academy",
            f"attempt-ref-{score}-{max_score}-{passed}",
        ),
    )


def test_init_db_creates_schema_and_version(tmp_path: Path) -> None:
    db_path = tmp_path / "data" / "academy.sqlite3"

    init_db(db_path)

    assert db_path.is_file()
    connection = connect(db_path)
    try:
        assert _table_names(connection) == EXPECTED_TABLES
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        assert version == SCHEMA_VERSION == 2

        columns = [
            row["name"]
            for row in connection.execute("PRAGMA table_info(quiz_attempts)")
        ]
        assert columns == [
            "id",
            "quiz_id",
            "content_version",
            "scoring_version",
            "quiz_snapshot_json",
            "answers_json",
            "result_json",
            "score",
            "max_score",
            "passed",
            "submitted_at",
            "programme_id",
            "attempt_ref",
        ]
    finally:
        connection.close()


def test_init_db_is_idempotent_and_preserves_data(tmp_path: Path) -> None:
    db_path = tmp_path / "academy.sqlite3"
    init_db(db_path)

    connection = connect(db_path)
    try:
        connection.execute(
            "INSERT INTO settings (key, value) VALUES ('start_date', '2026-12-24')"
        )
        connection.execute(
            "INSERT INTO activity_progress "
            "(programme_id, activity_id, completed, completed_at, revision, updated_at) "
            "VALUES ('gsoc-academy', 'w01-d01.exercise', 1, "
            "'2026-12-24T10:00:00Z', 1, '2026-12-24T10:00:00Z')"
        )
        connection.commit()
    finally:
        connection.close()

    init_db(db_path)

    connection = connect(db_path)
    try:
        start_date = connection.execute(
            "SELECT value FROM settings WHERE key = 'start_date'"
        ).fetchone()["value"]
        completed = [
            row["activity_id"]
            for row in connection.execute("SELECT activity_id FROM activity_progress")
        ]
        version = connection.execute("PRAGMA user_version").fetchone()[0]
    finally:
        connection.close()

    assert start_date == "2026-12-24"
    assert completed == ["w01-d01.exercise"]
    assert version == SCHEMA_VERSION


def test_quiz_attempt_stores_snapshot_and_enforces_constraints(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "academy.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        _insert_attempt(connection)
        connection.commit()
        row = connection.execute("SELECT * FROM quiz_attempts").fetchone()

        assert row["quiz_id"] == "quiz-w01"
        assert row["content_version"] == "content-hash-abc"
        assert row["scoring_version"] == 1
        assert json.loads(row["quiz_snapshot_json"]) == {
            "id": "quiz-w01",
            "questions": [{"id": "q1"}],
        }
        assert json.loads(row["answers_json"]) == {"q1": "b"}
        assert json.loads(row["result_json"]) == {
            "q1": {"correct": True, "awarded": 1}
        }
        assert (row["score"], row["max_score"], row["passed"]) == (1, 2, 1)

        with pytest.raises(sqlite3.IntegrityError):
            _insert_attempt(connection, score=3, max_score=2)
        with pytest.raises(sqlite3.IntegrityError):
            _insert_attempt(connection, passed=2)
    finally:
        connection.close()


def test_unsupported_schema_version_is_rejected(tmp_path: Path) -> None:
    db_path = tmp_path / "academy.sqlite3"
    init_db(db_path)

    connection = connect(db_path)
    try:
        connection.execute("PRAGMA user_version = 99")
        connection.commit()
    finally:
        connection.close()

    with pytest.raises(DatabaseVersionError):
        init_db(db_path)


def test_get_db_reuses_connection_and_closes_at_app_context_end(
    tmp_path: Path,
) -> None:
    app = create_app({"DATABASE": str(tmp_path / "app.sqlite3"), "TESTING": True})

    with app.app_context():
        first = get_db()
        second = get_db()
        assert first is second
        assert first.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 0

    with pytest.raises(sqlite3.ProgrammingError):
        first.execute("SELECT 1")
