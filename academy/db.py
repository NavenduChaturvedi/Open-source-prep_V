"""SQLite helpers for the local GSoC Academy application."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from flask import Flask, current_app, g

from .migrations import (
    DEFAULT_PROGRAMME_ID,
    _insert_legacy_programme,
    migrate_v1_to_v2,
    migrate_v2_to_v3,
    split_sql_script,
)

SCHEMA_VERSION = 3
SCHEMA_PATH = Path(__file__).with_name("schema_v3.sql")
LEGACY_SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class DatabaseVersionError(RuntimeError):
    """Raised when the database schema version is not supported."""


def connect(db_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection configured for dictionary-like row access."""
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 5000")
    return connection


def _create_fresh_database(connection: sqlite3.Connection) -> None:
    statements = split_sql_script(SCHEMA_PATH.read_text(encoding="utf-8"))
    connection.execute("PRAGMA foreign_keys = OFF")
    try:
        connection.execute("BEGIN IMMEDIATE")
        for statement in statements:
            connection.execute(statement)
        _insert_legacy_programme(connection, timestamp=_timestamp())
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        connection.commit()
    except BaseException:
        if connection.in_transaction:
            connection.rollback()
        raise
    finally:
        connection.execute("PRAGMA foreign_keys = ON")


def _timestamp() -> str:
    from .learning import utc_now_iso

    return utc_now_iso()


def _enable_runtime_pragmas(connection: sqlite3.Connection) -> None:
    if connection.in_transaction:
        connection.commit()
    connection.execute("PRAGMA journal_mode = WAL")


def init_db(
    db_path: str | Path,
    *,
    backup_dir: str | Path | None = None,
) -> None:
    """Create a fresh v3 database, or migrate older databases safely."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = connect(path)
    migrated = False
    try:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version == SCHEMA_VERSION:
            pass
        elif version == 0:
            _create_fresh_database(connection)
        elif version in {1, 2}:
            connection.close()
            if version == 1:
                migrate_v1_to_v2(path, backup_dir=backup_dir)
            migrate_v2_to_v3(path)
            migrated = True
            connection = connect(path)
        else:
            raise DatabaseVersionError(
                f"Unsupported database schema version {version}; "
                f"this application expects version {SCHEMA_VERSION}."
            )
        _enable_runtime_pragmas(connection)
    finally:
        connection.close()
    if migrated:
        # Re-verify that the migrated file opens cleanly after the gate.
        check = connect(path)
        try:
            if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("Migrated database failed integrity check.")
        finally:
            check.close()


def get_db() -> sqlite3.Connection:
    """Return the request-scoped SQLite connection."""
    if "db" not in g:
        g.db = connect(current_app.config["DATABASE"])
    return g.db


def close_db(_exception: BaseException | None = None) -> None:
    """Close the request-scoped SQLite connection, if one was opened."""
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_app(app: Flask) -> None:
    """Register database teardown and ensure the database exists."""
    app.teardown_appcontext(close_db)
    init_db(
        app.config["DATABASE"],
        backup_dir=app.config.get("BACKUP_DIR"),
    )
