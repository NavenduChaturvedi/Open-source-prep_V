"""Versioned SQLite migrations and the v1 -> v2 safety gate.

The v1 -> v2 migration is only applied to the real database after:
1. a WAL-safe backup made with ``sqlite3.Connection.backup()``;
2. integrity and row-count verification of the backup;
3. the exact migration run and verified on a temporary copy.

All migration statements run individually inside one explicit transaction so a
failure leaves the original database untouched.  The Phase 2 v2 -> v3 upgrade
is a single transactional rebuild of the empty/sync-only ``outbox_events``
table to the minimal four-status model.
"""

from __future__ import annotations

import logging
import shutil
import sqlite3
import tempfile
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from .ids import uuid7

logger = logging.getLogger(__name__)

DEFAULT_PROGRAMME_ID = "gsoc-academy"
LEGACY_PROGRAMME_ROW = (
    DEFAULT_PROGRAMME_ID,
    "GSoC Academy",
    "A 12-week Google Summer of Code preparation programme.",
    "content",
    "legacy",
    84,
    7,
    90,
)

V1_TABLES = (
    "settings",
    "activity_progress",
    "quiz_attempts",
    "activity_notes",
)

V2_TABLES = (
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
)

V3_TABLES = V2_TABLES

_OUTBOX_V3_TABLE_SQL = """
CREATE TABLE outbox_events (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    programme_id TEXT NOT NULL REFERENCES programmes(id) ON DELETE CASCADE,
    event_type TEXT NOT NULL CHECK (event_type IN (
        'activity_completed', 'activity_undone', 'quiz_attempt_recorded'
    )),
    activity_ref TEXT NOT NULL,
    activity_type TEXT NOT NULL,
    revision INTEGER NOT NULL CHECK (revision >= 1),
    estimated_minutes INTEGER NOT NULL DEFAULT 0 CHECK (estimated_minutes >= 0),
    occurred_at TEXT NOT NULL,
    summary_json TEXT NOT NULL,
    attempt_ref TEXT,
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN (
        'pending', 'synced', 'blocked', 'failed'
    )),
    attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
    next_attempt_at TEXT,
    last_error TEXT,
    created_at TEXT NOT NULL,
    acked_at TEXT
)
"""

_V2_TO_V3_STATUS = {
    "pending": "pending",
    "sending": "pending",
    "blocked": "blocked",
    "acked": "synced",
    "quarantined": "failed",
    "conflict": "failed",
}

_V2_CREATE_STATEMENTS = (
    """
    CREATE TABLE programmes (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        description TEXT NOT NULL DEFAULT '',
        content_dir TEXT NOT NULL,
        content_kind TEXT NOT NULL DEFAULT 'programme'
            CHECK (content_kind IN ('legacy', 'programme')),
        total_days INTEGER NOT NULL CHECK (total_days >= 0),
        days_per_week INTEGER NOT NULL CHECK (days_per_week >= 1),
        daily_minutes INTEGER NOT NULL CHECK (daily_minutes >= 1),
        total_activities INTEGER NOT NULL DEFAULT 0 CHECK (total_activities >= 0),
        cloud_programme_id TEXT UNIQUE,
        shared INTEGER NOT NULL DEFAULT 0 CHECK (shared IN (0, 1)),
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE programme_settings (
        programme_id TEXT NOT NULL REFERENCES programmes(id) ON DELETE CASCADE,
        key TEXT NOT NULL,
        value TEXT NOT NULL,
        PRIMARY KEY (programme_id, key)
    )
    """,
    """
    CREATE TABLE outbox_events (
        seq INTEGER PRIMARY KEY AUTOINCREMENT,
        id TEXT NOT NULL UNIQUE,
        programme_id TEXT NOT NULL,
        event_type TEXT NOT NULL CHECK (event_type IN (
            'activity_completed', 'activity_undone', 'quiz_attempt_recorded'
        )),
        activity_ref TEXT NOT NULL,
        activity_type TEXT NOT NULL,
        revision INTEGER NOT NULL CHECK (revision >= 1),
        estimated_minutes INTEGER NOT NULL DEFAULT 0 CHECK (estimated_minutes >= 0),
        occurred_at TEXT NOT NULL,
        summary_json TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN (
            'pending', 'sending', 'blocked', 'acked', 'quarantined', 'conflict'
        )),
        attempt_count INTEGER NOT NULL DEFAULT 0 CHECK (attempt_count >= 0),
        next_attempt_at TEXT,
        last_error TEXT,
        created_at TEXT NOT NULL,
        acked_at TEXT
    )
    """,
    """
    CREATE INDEX idx_outbox_events_pending
        ON outbox_events (status, next_attempt_at, seq)
    """,
    """
    CREATE TABLE sync_state (
        key TEXT PRIMARY KEY,
        value TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE question_banks (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        source_path TEXT NOT NULL,
        version TEXT NOT NULL,
        imported_at TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE question_bank_questions (
        bank_id TEXT NOT NULL REFERENCES question_banks(id) ON DELETE CASCADE,
        question_id TEXT NOT NULL,
        type TEXT NOT NULL,
        prompt TEXT NOT NULL,
        options_json TEXT,
        answer_json TEXT NOT NULL,
        explanation TEXT NOT NULL,
        tags_json TEXT NOT NULL,
        source_ref TEXT,
        extra_json TEXT NOT NULL DEFAULT '{}',
        PRIMARY KEY (bank_id, question_id)
    )
    """,
    """
    CREATE INDEX idx_question_bank_questions_type
        ON question_bank_questions (bank_id, type)
    """,
)


class MigrationError(RuntimeError):
    """Raised when a database migration cannot be completed safely."""


@dataclass(frozen=True)
class V1Snapshot:
    tables: tuple[str, ...]
    counts: dict[str, int]
    settings: tuple[tuple[str, str], ...]
    progress: tuple[tuple[str, str], ...]
    attempts: tuple[tuple[Any, ...], ...]
    notes: tuple[tuple[str, str, str], ...]
    attempt_sequence: int | None


def split_sql_script(script: str) -> list[str]:
    """Split a simple SQL script into complete statements for execute()."""
    statements: list[str] = []
    buffer: list[str] = []
    for line in script.splitlines(keepends=True):
        buffer.append(line)
        candidate = "".join(buffer)
        if sqlite3.complete_statement(candidate):
            statement = candidate.strip()
            if statement and not _only_comments(statement):
                statements.append(statement)
            buffer = []
    trailing = "".join(buffer).strip()
    if trailing and not _only_comments(trailing):
        statements.append(trailing)
    return statements


def _only_comments(statement: str) -> bool:
    lines = [
        line.strip()
        for line in statement.splitlines()
        if line.strip() and not line.strip().startswith("--")
    ]
    return not lines


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _open(db_path: str | Path) -> sqlite3.Connection:
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def _table_names(connection: sqlite3.Connection) -> set[str]:
    rows = connection.execute(
        "SELECT name FROM sqlite_master "
        "WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
    ).fetchall()
    return {row[0] for row in rows}


def _table_counts(
    connection: sqlite3.Connection, tables: Iterable[str]
) -> dict[str, int]:
    counts: dict[str, int] = {}
    existing = _table_names(connection)
    for table in tables:
        if table in existing:
            counts[table] = int(
                connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            )
    return counts


def _capture_v1_snapshot(connection: sqlite3.Connection) -> V1Snapshot:
    existing = _table_names(connection)
    missing = [table for table in V1_TABLES if table not in existing]
    if missing:
        raise MigrationError(
            "Database is marked version 1 but is missing table(s): "
            + ", ".join(missing)
        )

    settings = tuple(
        (row["key"], row["value"])
        for row in connection.execute(
            "SELECT key, value FROM settings ORDER BY key"
        )
    )
    progress = tuple(
        (row["activity_id"], row["completed_at"])
        for row in connection.execute(
            "SELECT activity_id, completed_at FROM activity_progress "
            "ORDER BY activity_id"
        )
    )
    attempts = tuple(
        tuple(row)
        for row in connection.execute(
            """
            SELECT id, quiz_id, content_version, scoring_version,
                   quiz_snapshot_json, answers_json, result_json,
                   score, max_score, passed, submitted_at
            FROM quiz_attempts ORDER BY id
            """
        )
    )
    notes = tuple(
        (row["activity_id"], row["body"], row["updated_at"])
        for row in connection.execute(
            "SELECT activity_id, body, updated_at FROM activity_notes "
            "ORDER BY activity_id"
        )
    )
    sequence_row = connection.execute(
        "SELECT seq FROM sqlite_sequence WHERE name = 'quiz_attempts'"
    ).fetchone()
    sequence = int(sequence_row[0]) if sequence_row is not None else None
    return V1Snapshot(
        tables=tuple(sorted(existing)),
        counts=_table_counts(connection, V1_TABLES),
        settings=settings,
        progress=progress,
        attempts=attempts,
        notes=notes,
        attempt_sequence=sequence,
    )


def _insert_legacy_programme(
    connection: sqlite3.Connection, *, timestamp: str
) -> None:
    connection.execute(
        """
        INSERT INTO programmes (
            id, title, description, content_dir, content_kind, total_days,
            days_per_week, daily_minutes, total_activities, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)
        """,
        (*LEGACY_PROGRAMME_ROW, timestamp, timestamp),
    )


def _apply_v1_to_v2(connection: sqlite3.Connection) -> None:
    """Apply the exact v1->v2 schema and data changes.

    The caller owns the transaction and must have disabled foreign-key
    enforcement before the table rebuilds.
    """
    timestamp = _utc_now_iso()
    for statement in _V2_CREATE_STATEMENTS[:2]:
        connection.execute(statement)
    _insert_legacy_programme(connection, timestamp=timestamp)

    # Copy the legacy start_date into programme-scoped settings while keeping
    # the original settings table untouched for compatibility.
    connection.execute(
        """
        INSERT INTO programme_settings (programme_id, key, value)
        SELECT ?, 'start_date', value FROM settings WHERE key = 'start_date'
        """,
        (DEFAULT_PROGRAMME_ID,),
    )

    # Rebuild activity_progress with programme scope and tombstones.
    connection.execute(
        "ALTER TABLE activity_progress RENAME TO activity_progress_v1"
    )
    connection.execute(
        """
        CREATE TABLE activity_progress (
            programme_id TEXT NOT NULL REFERENCES programmes(id) ON DELETE CASCADE,
            activity_id TEXT NOT NULL,
            completed INTEGER NOT NULL CHECK (completed IN (0, 1)),
            completed_at TEXT,
            revision INTEGER NOT NULL CHECK (revision >= 1),
            updated_at TEXT NOT NULL,
            PRIMARY KEY (programme_id, activity_id)
        )
        """
    )
    connection.execute(
        """
        INSERT INTO activity_progress (
            programme_id, activity_id, completed, completed_at, revision, updated_at
        )
        SELECT ?, activity_id, 1, completed_at, 1, completed_at
        FROM activity_progress_v1
        """,
        (DEFAULT_PROGRAMME_ID,),
    )
    connection.execute("DROP TABLE activity_progress_v1")

    # Rebuild quiz_attempts to add programme_id and stable attempt_ref while
    # preserving integer ids and every original column byte-for-byte.
    sequence_row = connection.execute(
        "SELECT seq FROM sqlite_sequence WHERE name = 'quiz_attempts'"
    ).fetchone()
    old_sequence = int(sequence_row[0]) if sequence_row is not None else None
    old_attempts = connection.execute(
        """
        SELECT id, quiz_id, content_version, scoring_version,
               quiz_snapshot_json, answers_json, result_json,
               score, max_score, passed, submitted_at
        FROM quiz_attempts ORDER BY id
        """
    ).fetchall()

    connection.execute("ALTER TABLE quiz_attempts RENAME TO quiz_attempts_v1")
    connection.execute("DROP INDEX IF EXISTS idx_quiz_attempts_quiz_submitted")
    connection.execute(
        """
        CREATE TABLE quiz_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quiz_id TEXT NOT NULL,
            content_version TEXT NOT NULL,
            scoring_version INTEGER NOT NULL CHECK (scoring_version >= 1),
            quiz_snapshot_json TEXT NOT NULL,
            answers_json TEXT NOT NULL,
            result_json TEXT NOT NULL,
            score INTEGER NOT NULL CHECK (score >= 0),
            max_score INTEGER NOT NULL CHECK (max_score > 0),
            passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
            submitted_at TEXT NOT NULL,
            programme_id TEXT NOT NULL REFERENCES programmes(id),
            attempt_ref TEXT NOT NULL UNIQUE,
            CHECK (score <= max_score)
        )
        """
    )
    for row in old_attempts:
        values = tuple(row)
        connection.execute(
            """
            INSERT INTO quiz_attempts (
                id, quiz_id, content_version, scoring_version,
                quiz_snapshot_json, answers_json, result_json,
                score, max_score, passed, submitted_at,
                programme_id, attempt_ref
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (*values, DEFAULT_PROGRAMME_ID, uuid7()),
        )
    connection.execute("DROP TABLE quiz_attempts_v1")
    connection.execute(
        """
        CREATE INDEX idx_quiz_attempts_quiz_submitted
            ON quiz_attempts (quiz_id, submitted_at DESC)
        """
    )
    connection.execute(
        """
        CREATE INDEX idx_quiz_attempts_programme_submitted
            ON quiz_attempts (programme_id, submitted_at DESC)
        """
    )
    if old_sequence is not None:
        current_row = connection.execute(
            "SELECT seq FROM sqlite_sequence WHERE name = 'quiz_attempts'"
        ).fetchone()
        current_sequence = int(current_row[0]) if current_row is not None else 0
        if old_sequence > current_sequence:
            if current_row is not None:
                connection.execute(
                    "UPDATE sqlite_sequence SET seq = ? WHERE name = 'quiz_attempts'",
                    (old_sequence,),
                )
            else:
                connection.execute(
                    "INSERT INTO sqlite_sequence (name, seq) VALUES ('quiz_attempts', ?)",
                    (old_sequence,),
                )

    for statement in _V2_CREATE_STATEMENTS[2:]:
        connection.execute(statement)

    connection.execute("PRAGMA user_version = 2")


def _apply_v2_to_v3(connection: sqlite3.Connection) -> None:
    """Rebuild only the outbox table with minimal Phase 2 statuses."""
    old_rows = connection.execute(
        """
        SELECT seq, id, programme_id, event_type, activity_ref, activity_type,
               revision, estimated_minutes, occurred_at, summary_json, status,
               attempt_count, next_attempt_at, last_error, created_at, acked_at
        FROM outbox_events ORDER BY seq
        """
    ).fetchall()
    sequence_row = connection.execute(
        "SELECT seq FROM sqlite_sequence WHERE name = 'outbox_events'"
    ).fetchone()
    old_sequence = int(sequence_row[0]) if sequence_row is not None else None

    connection.execute("DROP INDEX IF EXISTS idx_outbox_events_pending")
    connection.execute("ALTER TABLE outbox_events RENAME TO outbox_events_v2")
    connection.execute(_OUTBOX_V3_TABLE_SQL)
    for row in old_rows:
        old_status = row["status"]
        try:
            status = _V2_TO_V3_STATUS[old_status]
        except KeyError as exc:
            raise MigrationError(
                f"Unknown v2 outbox status '{old_status}'."
            ) from exc
        connection.execute(
            """
            INSERT INTO outbox_events (
                seq, id, programme_id, event_type, activity_ref, activity_type,
                revision, estimated_minutes, occurred_at, summary_json,
                attempt_ref, status, attempt_count, next_attempt_at, last_error,
                created_at, acked_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?)
            """,
            (
                row["seq"],
                row["id"],
                row["programme_id"],
                row["event_type"],
                row["activity_ref"],
                row["activity_type"],
                row["revision"],
                row["estimated_minutes"],
                row["occurred_at"],
                row["summary_json"],
                status,
                row["attempt_count"],
                row["next_attempt_at"],
                row["last_error"],
                row["created_at"],
                row["acked_at"],
            ),
        )
    connection.execute("DROP TABLE outbox_events_v2")
    connection.execute(
        "CREATE INDEX idx_outbox_events_status ON outbox_events (status, seq)"
    )
    connection.execute(
        "CREATE UNIQUE INDEX idx_outbox_events_attempt_ref "
        "ON outbox_events (attempt_ref) WHERE attempt_ref IS NOT NULL"
    )

    if old_rows:
        max_seq = max(int(row["seq"]) for row in old_rows)
        current_row = connection.execute(
            "SELECT seq FROM sqlite_sequence WHERE name = 'outbox_events'"
        ).fetchone()
        current_sequence = int(current_row[0]) if current_row is not None else max_seq
        if old_sequence is not None:
            target_sequence = max(old_sequence, max_seq, current_sequence)
        else:
            target_sequence = max(max_seq, current_sequence)
        if current_row is not None:
            connection.execute(
                "UPDATE sqlite_sequence SET seq = ? WHERE name = 'outbox_events'",
                (target_sequence,),
            )
        else:
            connection.execute(
                "INSERT INTO sqlite_sequence (name, seq) VALUES ('outbox_events', ?)",
                (target_sequence,),
            )
    elif old_sequence is not None:
        current_row = connection.execute(
            "SELECT seq FROM sqlite_sequence WHERE name = 'outbox_events'"
        ).fetchone()
        if current_row is not None:
            connection.execute(
                "UPDATE sqlite_sequence SET seq = ? WHERE name = 'outbox_events'",
                (old_sequence,),
            )
        else:
            connection.execute(
                "INSERT INTO sqlite_sequence (name, seq) VALUES ('outbox_events', ?)",
                (old_sequence,),
            )

    connection.execute("PRAGMA user_version = 3")


def _verify_v3(connection: sqlite3.Connection) -> None:
    integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        raise MigrationError(f"Migrated database integrity check failed: {integrity}")
    foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
    if foreign_keys:
        raise MigrationError(
            f"Migrated database foreign_key_check failed: {foreign_keys!r}"
        )
    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version != 3:
        raise MigrationError(
            f"Migrated database reports schema version {version}, expected 3."
        )
    missing = sorted(set(V3_TABLES) - _table_names(connection))
    if missing:
        raise MigrationError(
            "Migrated database is missing table(s): " + ", ".join(missing)
        )
    invalid_statuses = connection.execute(
        """
        SELECT DISTINCT status FROM outbox_events
        WHERE status NOT IN ('pending', 'synced', 'blocked', 'failed')
        """
    ).fetchall()
    if invalid_statuses:
        raise MigrationError("Migrated outbox_events contains invalid statuses.")


def _verify_migrated(
    connection: sqlite3.Connection, snapshot: V1Snapshot
) -> None:
    integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
    if integrity != "ok":
        raise MigrationError(f"Migrated database integrity check failed: {integrity}")

    foreign_keys = connection.execute("PRAGMA foreign_key_check").fetchall()
    if foreign_keys:
        raise MigrationError(
            f"Migrated database foreign_key_check failed: {foreign_keys!r}"
        )

    version = connection.execute("PRAGMA user_version").fetchone()[0]
    if version != 2:
        raise MigrationError(
            f"Migrated database reports schema version {version}, expected 2."
        )

    tables = _table_names(connection)
    missing_tables = sorted(set(V2_TABLES) - tables)
    if missing_tables:
        raise MigrationError(
            "Migrated database is missing table(s): " + ", ".join(missing_tables)
        )

    settings = tuple(
        (row["key"], row["value"])
        for row in connection.execute(
            "SELECT key, value FROM settings ORDER BY key"
        )
    )
    if settings != snapshot.settings:
        raise MigrationError("Migrated settings table does not match v1 data.")

    notes = tuple(
        (row["activity_id"], row["body"], row["updated_at"])
        for row in connection.execute(
            "SELECT activity_id, body, updated_at FROM activity_notes "
            "ORDER BY activity_id"
        )
    )
    if notes != snapshot.notes:
        raise MigrationError("Migrated activity_notes table does not match v1 data.")

    progress_rows = connection.execute(
        """
        SELECT programme_id, activity_id, completed, completed_at, revision, updated_at
        FROM activity_progress ORDER BY activity_id
        """
    ).fetchall()
    migrated_progress = tuple(
        (row["activity_id"], row["completed_at"]) for row in progress_rows
    )
    if migrated_progress != snapshot.progress:
        raise MigrationError("Migrated activity_progress rows do not match v1 data.")
    for row in progress_rows:
        if (
            row["programme_id"] != DEFAULT_PROGRAMME_ID
            or row["completed"] != 1
            or row["revision"] != 1
            or row["completed_at"] != row["updated_at"]
            or row["completed_at"] is None
        ):
            raise MigrationError(
                "Migrated activity_progress row has unexpected v2 defaults."
            )

    attempt_rows = connection.execute(
        """
        SELECT id, quiz_id, content_version, scoring_version,
               quiz_snapshot_json, answers_json, result_json,
               score, max_score, passed, submitted_at,
               programme_id, attempt_ref
        FROM quiz_attempts ORDER BY id
        """
    ).fetchall()
    if len(attempt_rows) != len(snapshot.attempts):
        raise MigrationError("Migrated quiz_attempts row count does not match v1.")
    refs: set[str] = set()
    for old_row, new_row in zip(snapshot.attempts, attempt_rows):
        preserved = (
            new_row["id"],
            new_row["quiz_id"],
            new_row["content_version"],
            new_row["scoring_version"],
            new_row["quiz_snapshot_json"],
            new_row["answers_json"],
            new_row["result_json"],
            new_row["score"],
            new_row["max_score"],
            new_row["passed"],
            new_row["submitted_at"],
        )
        if preserved != old_row:
            raise MigrationError(
                f"Migrated quiz attempt {old_row[0]} does not match v1 data."
            )
        if new_row["programme_id"] != DEFAULT_PROGRAMME_ID:
            raise MigrationError("Migrated quiz attempt has wrong programme_id.")
        ref = new_row["attempt_ref"]
        if not isinstance(ref, str) or not ref or ref in refs:
            raise MigrationError("Migrated quiz attempt has invalid attempt_ref.")
        refs.add(ref)

    programme_row = connection.execute(
        "SELECT id FROM programmes WHERE id = ?", (DEFAULT_PROGRAMME_ID,)
    ).fetchone()
    if programme_row is None:
        raise MigrationError("Legacy programme row is missing after migration.")

    legacy_start = dict(snapshot.settings).get("start_date")
    if legacy_start is not None:
        start_row = connection.execute(
            """
            SELECT value FROM programme_settings
            WHERE programme_id = ? AND key = 'start_date'
            """,
            (DEFAULT_PROGRAMME_ID,),
        ).fetchone()
        if start_row is None or start_row["value"] != legacy_start:
            raise MigrationError(
                "Legacy start_date was not copied into programme_settings."
            )

    # No rows were lost from any v1 table.
    counts = _table_counts(connection, V1_TABLES)
    if counts != snapshot.counts:
        raise MigrationError("Migrated database row counts do not match v1.")


def _validate_backup(
    backup_path: Path, *, expected: V1Snapshot
) -> None:
    backup = _open(backup_path)
    try:
        integrity = backup.execute("PRAGMA integrity_check").fetchone()[0]
        if integrity != "ok":
            raise MigrationError(
                f"Backup integrity check failed: {integrity}"
            )
        version = backup.execute("PRAGMA user_version").fetchone()[0]
        if version != 1:
            raise MigrationError(
                f"Backup has schema version {version}, expected 1."
            )
        backup_snapshot = _capture_v1_snapshot(backup)
        if backup_snapshot.counts != expected.counts:
            raise MigrationError(
                f"Backup row counts {backup_snapshot.counts!r} do not match "
                f"source {expected.counts!r}."
            )
        if backup_snapshot != expected:
            raise MigrationError(
                "Backup contents do not match the pre-migration source data."
            )
    finally:
        backup.close()


def create_verified_backup(
    source_path: str | Path,
    *,
    backup_dir: str | Path | None = None,
) -> tuple[Path, V1Snapshot]:
    """Create and verify a WAL-safe backup of a v1 database."""
    source_file = Path(source_path)
    if not source_file.is_file():
        raise MigrationError(f"Database file not found: {source_file}")
    backup_root = (
        Path(backup_dir) if backup_dir is not None else source_file.parent / "backups"
    )
    backup_root.mkdir(parents=True, exist_ok=True)

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    backup_path = backup_root / f"academy-pre-v2-{stamp}.sqlite3"
    counter = 1
    while backup_path.exists():
        backup_path = backup_root / f"academy-pre-v2-{stamp}-{counter}.sqlite3"
        counter += 1

    source = _open(source_file)
    try:
        snapshot = _capture_v1_snapshot(source)
        destination = sqlite3.connect(str(backup_path))
        try:
            source.backup(destination)
        finally:
            destination.close()
    finally:
        source.close()

    try:
        _validate_backup(backup_path, expected=snapshot)
    except BaseException:
        try:
            backup_path.unlink()
        except OSError:
            pass
        raise
    logger.info("Verified pre-v2 backup created at %s", backup_path)
    return backup_path, snapshot


def _run_copy_dry_run(
    backup_path: Path, snapshot: V1Snapshot
) -> None:
    with tempfile.TemporaryDirectory(prefix="academy-v2-copy-") as temp_dir:
        copy_path = Path(temp_dir) / "academy-copy.sqlite3"
        shutil.copy2(backup_path, copy_path)
        copy = _open(copy_path)
        try:
            copy_snapshot = _capture_v1_snapshot(copy)
            if copy_snapshot.counts != snapshot.counts:
                raise MigrationError(
                    "Copied database row counts do not match the verified backup."
                )
            copy.execute("PRAGMA foreign_keys = OFF")
            try:
                copy.execute("BEGIN IMMEDIATE")
                _apply_v1_to_v2(copy)
                _verify_migrated(copy, copy_snapshot)
                copy.commit()
            except BaseException:
                if copy.in_transaction:
                    copy.rollback()
                raise
        finally:
            copy.close()

        verify = _open(copy_path)
        try:
            _verify_migrated(verify, copy_snapshot)
        finally:
            verify.close()


def migrate_v1_to_v2(
    db_path: str | Path,
    *,
    backup_dir: str | Path | None = None,
) -> Path:
    """Run the verified backup -> copy dry-run -> transactional migration gate.

    Returns the path of the verified pre-migration backup.  Raises
    ``MigrationError`` without changing the source database if any gate fails.
    """
    db_file = Path(db_path)
    try:
        backup_path, snapshot = create_verified_backup(
            db_file, backup_dir=backup_dir
        )
    except MigrationError:
        raise
    except Exception as exc:  # pragma: no cover - defensive error wrapping
        raise MigrationError(f"Could not create verified backup: {exc}") from exc

    try:
        _run_copy_dry_run(backup_path, snapshot)
    except MigrationError:
        raise
    except Exception as exc:
        raise MigrationError(f"Copy migration dry-run failed: {exc}") from exc
    logger.info("Copy-based migration verification passed for %s", backup_path)

    connection = _open(db_file)
    try:
        connection.execute("PRAGMA foreign_keys = OFF")
        try:
            connection.execute("BEGIN IMMEDIATE")
            _apply_v1_to_v2(connection)
            _verify_migrated(connection, snapshot)
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.execute("PRAGMA foreign_keys = ON")
        # Post-commit verification of the real migrated database.
        _verify_migrated(connection, snapshot)
    except MigrationError:
        raise
    except Exception as exc:
        raise MigrationError(f"Database migration failed and was rolled back: {exc}") from exc
    finally:
        connection.close()
    logger.info("Migrated local database to schema version 2 (backup: %s)", backup_path)
    return backup_path


def migrate_v2_to_v3(db_path: str | Path) -> None:
    """Upgrade a v2 database to the minimal Phase 2 v3 schema."""
    db_file = Path(db_path)
    if not db_file.is_file():
        raise MigrationError(f"Database file not found: {db_file}")
    connection = _open(db_file)
    try:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version != 2:
            raise MigrationError(
                f"Database reports schema version {version}; expected 2 for v3 upgrade."
            )
        connection.execute("PRAGMA foreign_keys = OFF")
        try:
            connection.execute("BEGIN IMMEDIATE")
            _apply_v2_to_v3(connection)
            _verify_v3(connection)
            connection.commit()
        except BaseException:
            if connection.in_transaction:
                connection.rollback()
            raise
        finally:
            connection.execute("PRAGMA foreign_keys = ON")
        _verify_v3(connection)
    except MigrationError:
        raise
    except Exception as exc:
        raise MigrationError(
            f"Database migration to version 3 failed and was rolled back: {exc}"
        ) from exc
    finally:
        connection.close()
    logger.info("Migrated local database to schema version 3.")
