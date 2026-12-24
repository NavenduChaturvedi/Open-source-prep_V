from __future__ import annotations

import json
import logging
import sqlite3
from pathlib import Path

import pytest

from academy import create_app
from academy import migrations
from academy.db import SCHEMA_VERSION, connect, init_db
from academy.migrations import (
    DEFAULT_PROGRAMME_ID,
    MigrationError,
    create_verified_backup,
    migrate_v1_to_v2,
)
from support import install_quiz_activity, sample_quiz

ROOT = Path(__file__).resolve().parent.parent
V1_SCHEMA = (ROOT / "academy" / "schema.sql").read_text(encoding="utf-8")
V2_SCHEMA = (ROOT / "academy" / "schema_v2.sql").read_text(encoding="utf-8")

SNAPSHOT = {
    "id": "quiz-w01",
    "title": "Week 1 check",
    "pass_percentage": 70,
    "questions": [{"id": "q1", "type": "single_choice"}],
}
ANSWER_ONE = '{"q1":"b-unicode-\u00e9"}'
RESULT_ONE = {
    "score": 1,
    "max_score": 2,
    "percentage": 50.0,
    "passed": False,
    "pass_percentage": 70,
    "scoring_version": 1,
    "questions": [
        {"id": "q1", "submitted_answer": "b-unicode-\u00e9", "correct": True}
    ],
    "note": "line1\nline2",
}
RESULT_TWO = {
    "score": 2,
    "max_score": 2,
    "percentage": 100.0,
    "passed": True,
    "pass_percentage": 70,
    "scoring_version": 1,
    "questions": [{"id": "q1", "submitted_answer": "b", "correct": True}],
}


def _create_v1_database(path: Path, *, wal: bool = False) -> None:
    connection = sqlite3.connect(str(path))
    connection.row_factory = sqlite3.Row
    try:
        if wal:
            connection.execute("PRAGMA journal_mode = WAL")
            connection.execute("PRAGMA wal_autocheckpoint = 0")
        connection.executescript(V1_SCHEMA)
        connection.execute("PRAGMA user_version = 1")
        connection.execute(
            "INSERT INTO settings (key, value) VALUES ('start_date', '2026-12-24')"
        )
        connection.execute(
            "INSERT INTO settings (key, value) VALUES ('theme', 'sepia')"
        )
        connection.executemany(
            "INSERT INTO activity_progress (activity_id, completed_at) VALUES (?, ?)",
            [
                ("w01-d01.exercise", "2026-12-24T10:00:00Z"),
                ("w01-d02.exercise", "2026-12-25T11:30:15.123456Z"),
            ],
        )
        # Explicit ids leave a gap so sqlite_sequence preservation is tested.
        connection.execute(
            """
            INSERT INTO quiz_attempts (
                id, quiz_id, content_version, scoring_version,
                quiz_snapshot_json, answers_json, result_json, score,
                max_score, passed, submitted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                3,
                "quiz-w01",
                "sha256:abc",
                1,
                json.dumps(SNAPSHOT, ensure_ascii=False, separators=(",", ":")),
                ANSWER_ONE,
                json.dumps(RESULT_ONE, ensure_ascii=False, separators=(",", ":")),
                1,
                2,
                0,
                "2026-12-24T10:05:00Z",
            ),
        )
        connection.execute(
            """
            INSERT INTO quiz_attempts (
                id, quiz_id, content_version, scoring_version,
                quiz_snapshot_json, answers_json, result_json, score,
                max_score, passed, submitted_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                7,
                "quiz-w01",
                "sha256:abc",
                1,
                json.dumps(SNAPSHOT, ensure_ascii=False, separators=(",", ":")),
                '{"q1":"b"}',
                json.dumps(RESULT_TWO, ensure_ascii=False, separators=(",", ":")),
                2,
                2,
                1,
                "2026-12-26T09:00:00Z",
            ),
        )
        connection.execute(
            """
            INSERT INTO activity_notes (activity_id, body, updated_at)
            VALUES (?, ?, ?)
            """,
            ("w01-d01.exercise", "Private note\nwith two lines", "2026-12-24T10:01:00Z"),
        )
        connection.commit()
    finally:
        connection.close()


def _table_names(connection: sqlite3.Connection) -> set[str]:
    return {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'"
        )
    }


def _assert_source_still_v1(db_path: Path) -> None:
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    try:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 1
        assert _table_names(connection) == {
            "settings",
            "activity_progress",
            "quiz_attempts",
            "activity_notes",
        }
        assert connection.execute("SELECT COUNT(*) FROM activity_progress").fetchone()[0] == 2
        assert connection.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0] == 2
        assert connection.execute("SELECT COUNT(*) FROM activity_notes").fetchone()[0] == 1
        assert (
            connection.execute(
                "SELECT value FROM settings WHERE key='start_date'"
            ).fetchone()[0]
            == "2026-12-24"
        )
    finally:
        connection.close()


def test_v1_to_v2_migration_is_lossless_and_creates_verified_backup(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.INFO, logger="academy.migrations")
    db_path = tmp_path / "academy.sqlite3"
    backup_dir = tmp_path / "backups"
    _create_v1_database(db_path)

    init_db(db_path, backup_dir=backup_dir)

    backups = sorted(backup_dir.glob("academy-pre-v2-*.sqlite3"))
    assert len(backups) == 1
    backup_path = backups[0]
    # Only the backup path is logged, never learner content.
    assert str(backup_path) in caplog.text
    assert "Private note" not in caplog.text
    assert "b-unicode" not in caplog.text
    assert "2026-12-24T10:05:00Z" not in caplog.text

    # The backup is a valid v1 database with identical row counts.
    backup = sqlite3.connect(str(backup_path))
    backup.row_factory = sqlite3.Row
    try:
        assert backup.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert backup.execute("PRAGMA user_version").fetchone()[0] == 1
        assert backup.execute("SELECT COUNT(*) FROM settings").fetchone()[0] == 2
        assert backup.execute("SELECT COUNT(*) FROM activity_progress").fetchone()[0] == 2
        assert backup.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0] == 2
        assert backup.execute("SELECT COUNT(*) FROM activity_notes").fetchone()[0] == 1
    finally:
        backup.close()

    connection = connect(db_path)
    try:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == SCHEMA_VERSION == 3
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        assert connection.execute("PRAGMA journal_mode").fetchone()[0].lower() == "wal"
        assert _table_names(connection) == {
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

        settings = {
            row["key"]: row["value"]
            for row in connection.execute("SELECT key, value FROM settings")
        }
        assert settings == {"start_date": "2026-12-24", "theme": "sepia"}
        assert connection.execute(
            "SELECT value FROM programme_settings "
            "WHERE programme_id=? AND key='start_date'",
            (DEFAULT_PROGRAMME_ID,),
        ).fetchone()[0] == "2026-12-24"
        assert connection.execute(
            "SELECT id FROM programmes WHERE id=?", (DEFAULT_PROGRAMME_ID,)
        ).fetchone() is not None

        progress = connection.execute(
            """
            SELECT programme_id, activity_id, completed, completed_at,
                   revision, updated_at
            FROM activity_progress ORDER BY activity_id
            """
        ).fetchall()
        assert [tuple(row) for row in progress] == [
            (
                DEFAULT_PROGRAMME_ID,
                "w01-d01.exercise",
                1,
                "2026-12-24T10:00:00Z",
                1,
                "2026-12-24T10:00:00Z",
            ),
            (
                DEFAULT_PROGRAMME_ID,
                "w01-d02.exercise",
                1,
                "2026-12-25T11:30:15.123456Z",
                1,
                "2026-12-25T11:30:15.123456Z",
            ),
        ]

        attempts = connection.execute(
            "SELECT * FROM quiz_attempts ORDER BY id"
        ).fetchall()
        assert [row["id"] for row in attempts] == [3, 7]
        assert attempts[0]["quiz_id"] == "quiz-w01"
        assert attempts[0]["content_version"] == "sha256:abc"
        assert attempts[0]["scoring_version"] == 1
        assert attempts[0]["quiz_snapshot_json"] == json.dumps(
            SNAPSHOT, ensure_ascii=False, separators=(",", ":")
        )
        assert attempts[0]["answers_json"] == ANSWER_ONE
        assert attempts[0]["result_json"] == json.dumps(
            RESULT_ONE, ensure_ascii=False, separators=(",", ":")
        )
        assert (
            attempts[0]["score"],
            attempts[0]["max_score"],
            attempts[0]["passed"],
            attempts[0]["submitted_at"],
        ) == (1, 2, 0, "2026-12-24T10:05:00Z")
        assert attempts[1]["passed"] == 1
        assert all(row["programme_id"] == DEFAULT_PROGRAMME_ID for row in attempts)
        refs = [row["attempt_ref"] for row in attempts]
        assert all(isinstance(ref, str) and ref for ref in refs)
        assert len(set(refs)) == 2

        # Autoincrement sequence is not reduced by the table rebuild.
        sequence = connection.execute(
            "SELECT seq FROM sqlite_sequence WHERE name='quiz_attempts'"
        ).fetchone()
        assert sequence is not None and sequence[0] >= 7

        notes = [
            tuple(row)
            for row in connection.execute(
                "SELECT activity_id, body, updated_at FROM activity_notes"
            )
        ]
        assert notes == [
            ("w01-d01.exercise", "Private note\nwith two lines", "2026-12-24T10:01:00Z")
        ]
        # New sync/question-bank tables start empty in a migrated database.
        assert connection.execute("SELECT COUNT(*) FROM outbox_events").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM sync_state").fetchone()[0] == 0
        assert connection.execute("SELECT COUNT(*) FROM question_banks").fetchone()[0] == 0
        assert connection.execute(
            "SELECT COUNT(*) FROM question_bank_questions"
        ).fetchone()[0] == 0
    finally:
        connection.close()

    # Re-running init_db is idempotent and does not create another backup.
    init_db(db_path, backup_dir=backup_dir)
    assert len(list(backup_dir.glob("academy-pre-v2-*.sqlite3"))) == 1


def test_v2_to_v3_migration_preserves_outbox_rows_and_maps_statuses(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "v2.sqlite3"
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    try:
        connection.executescript(V2_SCHEMA)
        connection.execute("PRAGMA user_version = 2")
        connection.execute(
            """
            INSERT INTO programmes (
                id, title, description, content_dir, content_kind, total_days,
                days_per_week, daily_minutes, total_activities, created_at,
                updated_at
            ) VALUES (?, ?, ?, ?, 'legacy', 84, 7, 90, 0, ?, ?)
            """,
            (
                DEFAULT_PROGRAMME_ID,
                "GSoC Academy",
                "Legacy",
                "content",
                "2026-12-24T10:00:00Z",
                "2026-12-24T10:00:00Z",
            ),
        )
        connection.execute(
            """
            INSERT INTO outbox_events (
                seq, id, programme_id, event_type, activity_ref, activity_type,
                revision, estimated_minutes, occurred_at, summary_json, status,
                attempt_count, created_at, acked_at
            ) VALUES (5, 'event-v2', ?, 'activity_completed', 'w01-d01.exercise',
                      'exercise', 2, 90, '2026-12-24T10:00:00Z',
                      '{"title":"Exercise","week":1,"day":1}', 'acked', 3,
                      '2026-12-24T10:00:00Z', '2026-12-24T10:01:00Z')
            """,
            (DEFAULT_PROGRAMME_ID,),
        )
        connection.execute(
            """
            INSERT INTO activity_progress (
                programme_id, activity_id, completed, completed_at, revision,
                updated_at
            ) VALUES (?, 'w01-d01.exercise', 1, '2026-12-24T10:00:00Z', 2,
                      '2026-12-24T10:00:00Z')
            """,
            (DEFAULT_PROGRAMME_ID,),
        )
        connection.commit()
    finally:
        connection.close()

    init_db(db_path)

    connection = connect(db_path)
    try:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 3
        assert connection.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert connection.execute("PRAGMA foreign_key_check").fetchall() == []
        rows = connection.execute("SELECT * FROM outbox_events").fetchall()
        assert len(rows) == 1
        row = rows[0]
        assert row["seq"] == 5
        assert row["id"] == "event-v2"
        assert row["status"] == "synced"
        assert row["attempt_ref"] is None
        assert row["attempt_count"] == 3
        assert row["acked_at"] == "2026-12-24T10:01:00Z"
        assert row["summary_json"] == '{"title":"Exercise","week":1,"day":1}'
        assert connection.execute(
            "SELECT revision FROM activity_progress WHERE activity_id = ?",
            ("w01-d01.exercise",),
        ).fetchone()[0] == 2
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "UPDATE outbox_events SET status = 'acked' WHERE id = 'event-v2'"
            )
        connection.rollback()
    finally:
        connection.close()

    # Re-running init_db is idempotent.
    init_db(db_path)


def test_migrated_database_keeps_legacy_api_behaviour(
    content_pack: Path, tmp_path: Path
) -> None:
    install_quiz_activity(
        content_pack,
        1,
        "weeks/week-01/quiz-w01.json",
        sample_quiz(),
        day_index=2,
    )
    db_path = tmp_path / "academy.sqlite3"
    _create_v1_database(db_path)

    app = create_app(
        {
            "DATABASE": str(db_path),
            "CONTENT_DIR": str(content_pack),
            "TESTING": True,
        }
    )
    client = app.test_client()

    programme = client.get("/api/programme").get_json()
    assert programme["id"] == DEFAULT_PROGRAMME_ID
    assert programme["start_date"] == "2026-12-24"
    assert programme["weeks"][0]["progress"]["completed"] == 2

    week = client.get("/api/weeks/1").get_json()
    first_activity = week["days"][0]["activities"][0]
    assert first_activity["id"] == "w01-d01.exercise"
    assert first_activity["completed"] is True
    assert first_activity["completed_at"] == "2026-12-24T10:00:00Z"

    attempts_response = client.get("/api/quizzes/quiz-w01/attempts")
    assert attempts_response.status_code == 200
    attempts = attempts_response.get_json()
    assert attempts["count"] == 2
    assert [attempt["id"] for attempt in attempts["attempts"]] == [7, 3]
    assert attempts["attempts"][0]["score"] == 2
    assert attempts["attempts"][1]["score"] == 1
    for attempt in attempts["attempts"]:
        assert "programme_id" not in attempt
        assert "attempt_ref" not in attempt

    one = client.get("/api/attempts/3")
    assert one.status_code == 200
    payload = one.get_json()
    assert payload["id"] == 3
    assert payload["answers"] == {"q1": "b-unicode-\u00e9"}
    assert payload["questions"] == RESULT_ONE["questions"]
    assert "programme_id" not in payload
    assert "attempt_ref" not in payload


def test_failed_migration_dry_run_leaves_source_untouched(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "academy.sqlite3"
    backup_dir = tmp_path / "backups"
    _create_v1_database(db_path)

    def fail_dry_run(connection, snapshot):
        raise MigrationError("simulated copy verification failure")

    monkeypatch.setattr(migrations, "_verify_migrated", fail_dry_run)
    with pytest.raises(MigrationError):
        init_db(db_path, backup_dir=backup_dir)

    _assert_source_still_v1(db_path)
    assert len(list(backup_dir.glob("academy-pre-v2-*.sqlite3"))) == 1


def test_failed_actual_migration_rolls_back_transaction(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    db_path = tmp_path / "academy.sqlite3"
    backup_dir = tmp_path / "backups"
    _create_v1_database(db_path)

    real_verify = migrations._verify_migrated
    calls = {"count": 0}

    def fail_after_dry_run(connection, snapshot):
        calls["count"] += 1
        # The copy dry-run verifies twice (before and after commit).  Fail on
        # the first in-transaction verification of the real database.
        if calls["count"] == 3:
            raise MigrationError("simulated real-migration verification failure")
        return real_verify(connection, snapshot)

    monkeypatch.setattr(migrations, "_verify_migrated", fail_after_dry_run)
    with pytest.raises(MigrationError):
        migrate_v1_to_v2(db_path, backup_dir=backup_dir)

    _assert_source_still_v1(db_path)
    assert len(list(backup_dir.glob("academy-pre-v2-*.sqlite3"))) == 1


def test_backup_uses_sqlite_backup_api_for_wal_data(tmp_path: Path) -> None:
    db_path = tmp_path / "wal.sqlite3"
    backup_dir = tmp_path / "backups"
    # Keep a writer connection open with an uncheckpointed WAL so a raw file
    # copy would miss the committed progress row.
    connection = sqlite3.connect(str(db_path))
    try:
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA wal_autocheckpoint = 0")
        connection.executescript(V1_SCHEMA)
        connection.execute("PRAGMA user_version = 1")
        connection.execute(
            "INSERT INTO activity_progress (activity_id, completed_at) "
            "VALUES ('wal-activity', '2026-12-24T12:00:00Z')"
        )
        connection.commit()
        assert (tmp_path / "wal.sqlite3-wal").exists()

        backup_path, snapshot = create_verified_backup(
            db_path, backup_dir=backup_dir
        )
        assert snapshot.counts["activity_progress"] == 1
        assert snapshot.progress == (
            ("wal-activity", "2026-12-24T12:00:00Z"),
        )
    finally:
        connection.close()

    backup = sqlite3.connect(str(backup_path))
    try:
        assert backup.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert backup.execute(
            "SELECT activity_id, completed_at FROM activity_progress"
        ).fetchall() == [("wal-activity", "2026-12-24T12:00:00Z")]
    finally:
        backup.close()


def test_unknown_schema_version_is_rejected_without_changes(tmp_path: Path) -> None:
    db_path = tmp_path / "future.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        connection.execute("PRAGMA user_version = 99")
        connection.commit()
    finally:
        connection.close()

    from academy.db import DatabaseVersionError

    with pytest.raises(DatabaseVersionError):
        init_db(db_path)
    connection = sqlite3.connect(str(db_path))
    try:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 99
    finally:
        connection.close()
