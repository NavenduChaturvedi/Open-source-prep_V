"""SQLite helpers for the local GSoC Academy application."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from flask import Flask, current_app, g

SCHEMA_VERSION = 1
SCHEMA_PATH = Path(__file__).with_name("schema.sql")


class DatabaseVersionError(RuntimeError):
    """Raised when the database schema version is not supported."""


def connect(db_path: str | Path) -> sqlite3.Connection:
    """Open a SQLite connection configured for dictionary-like row access."""
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db(db_path: str | Path) -> None:
    """Create the database and schema if needed, or verify its version."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = connect(path)
    try:
        version = connection.execute("PRAGMA user_version").fetchone()[0]
        if version == SCHEMA_VERSION:
            return
        if version != 0:
            raise DatabaseVersionError(
                f"Unsupported database schema version {version}; "
                f"this application expects version {SCHEMA_VERSION}."
            )
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
        connection.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        connection.commit()
    finally:
        connection.close()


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
    init_db(app.config["DATABASE"])
