"""Local programme registry for built-in and local content packs.

The built-in GSoC pack is always available as ``gsoc-academy`` through
``CONTENT_DIR``.  Additional local packs are registered from configured
directories (``PROGRAMME_DIRS`` / ``PROGRAMME_PACKS``) or from the optional
``programmes/`` directory at the project root.  Each pack keeps its own
start date, progress and quiz attempts in SQLite.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from flask import Flask

from .content import ContentValidationError, Programme, validate_content
from .db import connect
from .migrations import DEFAULT_PROGRAMME_ID


class ProgrammeNotFoundError(LookupError):
    """Raised when a requested local programme is not registered."""


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _as_dirs(value: Any) -> list[str | Path]:
    if value is None:
        return []
    if isinstance(value, (str, Path)):
        return [value]
    if isinstance(value, Iterable):
        return [item for item in value if isinstance(item, (str, Path))]
    return []


def _upsert_programme_row(
    connection: sqlite3.Connection,
    programme: Programme,
    content_dir: Path,
    *,
    kind: str,
) -> None:
    timestamp = _utc_now_iso()
    connection.execute(
        """
        INSERT INTO programmes (
            id, title, description, content_dir, content_kind, total_days,
            days_per_week, daily_minutes, total_activities, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            title = excluded.title,
            description = excluded.description,
            content_dir = excluded.content_dir,
            content_kind = excluded.content_kind,
            total_days = excluded.total_days,
            days_per_week = excluded.days_per_week,
            daily_minutes = excluded.daily_minutes,
            total_activities = excluded.total_activities,
            updated_at = excluded.updated_at
        """,
        (
            programme.id,
            programme.title,
            programme.description,
            str(content_dir.resolve()),
            kind,
            programme.total_days,
            programme.days_per_week,
            programme.daily_minutes,
            len(programme.activities),
            timestamp,
            timestamp,
        ),
    )
    connection.commit()


def register_programme_pack(
    connection: sqlite3.Connection,
    content_dir: str | Path,
    *,
    kind: str = "programme",
) -> Programme:
    """Validate and register a local Markdown/JSON content pack."""
    path = Path(content_dir)
    result = validate_content(path)
    if result.errors or result.programme is None:
        raise ContentValidationError(result.errors)
    programme = result.programme
    if kind not in {"legacy", "programme"}:
        raise ValueError(f"Unsupported programme kind '{kind}'")
    if kind != "legacy" and programme.id == DEFAULT_PROGRAMME_ID:
        raise ValueError(
            f"Programme id '{DEFAULT_PROGRAMME_ID}' is reserved for the built-in "
            "GSoC curriculum."
        )
    _upsert_programme_row(connection, programme, path, kind=kind)
    return programme


def configured_programme_dirs(app: Flask) -> list[Path]:
    """Return explicit configured pack directories, preserving order."""
    configured: list[str | Path] = []
    for key in ("PROGRAMME_DIRS", "PROGRAMME_PACKS", "EXTRA_PROGRAMME_DIRS"):
        configured.extend(_as_dirs(app.config.get(key)))
    paths: list[Path] = []
    seen: set[str] = set()
    for entry in configured:
        path = Path(entry).expanduser()
        if not path.is_absolute():
            path = Path(app.root_path).parent / path
        resolved = path.resolve()
        key = str(resolved).lower()
        if key not in seen:
            seen.add(key)
            paths.append(resolved)
    return paths


def discover_programme_dirs(app: Flask) -> list[Path]:
    """Discover local packs from configured dirs and ``<project>/programmes``."""
    explicit = configured_programme_dirs(app)
    explicit_keys = {str(path.resolve()).lower() for path in explicit}
    paths = list(explicit)
    if app.config.get("AUTO_DISCOVER_PROGRAMMES", True):
        root = Path(app.root_path).parent / "programmes"
        if root.is_dir():
            for child in sorted(root.iterdir()):
                if not child.is_dir() or not (child / "programme.json").is_file():
                    continue
                resolved = child.resolve()
                key = str(resolved).lower()
                if key not in explicit_keys:
                    explicit_keys.add(key)
                    paths.append(resolved)
    return paths


def sync_configured_programmes(app: Flask) -> None:
    """Register local packs configured for this application instance."""
    explicit_keys = {
        str(path.resolve()).lower() for path in configured_programme_dirs(app)
    }
    paths = discover_programme_dirs(app)
    if not paths:
        return
    connection = connect(app.config["DATABASE"])
    try:
        for path in paths:
            is_explicit = str(path.resolve()).lower() in explicit_keys
            if not path.is_dir() or not (path / "programme.json").is_file():
                if is_explicit:
                    result = validate_content(path)
                    raise ContentValidationError(result.errors)
                continue
            try:
                register_programme_pack(connection, path, kind="programme")
            except ContentValidationError:
                if is_explicit:
                    raise
                # Ignore incomplete auto-discovered folders.
                continue
    finally:
        connection.close()


def _programme_by_id(
    connection: sqlite3.Connection, programme_id: str
) -> sqlite3.Row | None:
    return connection.execute(
        "SELECT * FROM programmes WHERE id = ?", (programme_id,)
    ).fetchone()


def _refresh_metadata(
    app: Flask,
    programme: Programme,
    content_dir: Path,
    kind: str,
) -> None:
    connection = connect(app.config["DATABASE"])
    try:
        _upsert_programme_row(connection, programme, content_dir, kind=kind)
    finally:
        connection.close()


def load_registered_programme(app: Flask, programme_id: str) -> Programme:
    """Load a registered programme from its local content directory."""
    if programme_id == DEFAULT_PROGRAMME_ID:
        connection = connect(app.config["DATABASE"])
        try:
            owned = connection.execute(
                "SELECT 1 FROM programmes WHERE id = ?",
                (DEFAULT_PROGRAMME_ID,),
            ).fetchone()
        finally:
            connection.close()
        if owned is None:
            raise ProgrammeNotFoundError("No curriculum is assigned to this account.")
        cached = app.extensions.get("academy_programme")
        if cached is not None:
            return cached
        content_dir = Path(app.config["CONTENT_DIR"])
        from .content import load_programme

        programme = load_programme(content_dir)
        _refresh_metadata(app, programme, content_dir, "legacy")
        app.extensions["academy_programme"] = programme
        return programme

    cache = app.extensions.setdefault("academy_programme_cache", {})
    cached = cache.get(programme_id)
    if cached is not None:
        return cached

    connection = connect(app.config["DATABASE"])
    try:
        row = _programme_by_id(connection, programme_id)
    finally:
        connection.close()
    if row is None:
        raise ProgrammeNotFoundError(f"Unknown programme '{programme_id}'")

    content_dir = Path(row["content_dir"])
    from .content import load_programme

    programme = load_programme(content_dir)
    _refresh_metadata(app, programme, content_dir, row["content_kind"])
    cache[programme_id] = programme
    return programme


def list_programmes(app: Flask) -> list[dict[str, object]]:
    """Return metadata for every registered local programme."""
    connection = connect(app.config["DATABASE"])
    try:
        rows = connection.execute(
            """
            SELECT id, title, description, content_kind, total_days,
                   days_per_week, daily_minutes, total_activities, shared
            FROM programmes
            """
        ).fetchall()
    finally:
        connection.close()

    entries: list[dict[str, object]] = []
    for row in rows:
        programme_id = row["id"]
        title = row["title"]
        description = row["description"]
        total_days = row["total_days"]
        days_per_week = row["days_per_week"]
        daily_minutes = row["daily_minutes"]
        total_activities = row["total_activities"]
        shared = bool(row["shared"])
        total_weeks = 0
        try:
            programme = load_registered_programme(app, programme_id)
        except (ProgrammeNotFoundError, ContentValidationError, OSError):
            programme = None
        if programme is not None:
            title = programme.title
            description = programme.description
            total_days = programme.total_days
            days_per_week = programme.days_per_week
            daily_minutes = programme.daily_minutes
            total_activities = len(programme.activities)
            total_weeks = len(programme.weeks)
        entries.append(
            {
                "id": programme_id,
                "title": title,
                "description": description,
                "total_weeks": total_weeks,
                "total_days": total_days,
                "days_per_week": days_per_week,
                "daily_minutes": daily_minutes,
                "total_activities": total_activities,
                "shared": shared,
                "is_default": programme_id == DEFAULT_PROGRAMME_ID,
            }
        )
    entries.sort(key=lambda item: (not item["is_default"], str(item["id"])))
    return entries
