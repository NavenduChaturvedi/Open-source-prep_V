from __future__ import annotations

from pathlib import Path

from academy import create_app
from academy.db import connect


def test_health_endpoint_returns_ok(tmp_path: Path) -> None:
    app = create_app({"DATABASE": str(tmp_path / "test.sqlite3"), "TESTING": True})
    client = app.test_client()

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_app_factory_creates_database(tmp_path: Path) -> None:
    db_path = tmp_path / "nested" / "app.sqlite3"

    create_app({"DATABASE": str(db_path), "SYNC_BACKGROUND": False})

    assert db_path.is_file()
    connection = connect(db_path)
    try:
        count = connection.execute("SELECT COUNT(*) FROM settings").fetchone()[0]
    finally:
        connection.close()
    assert count == 0


def test_unknown_route_returns_404(tmp_path: Path) -> None:
    app = create_app({"DATABASE": str(tmp_path / "test.sqlite3"), "TESTING": True})
    response = app.test_client().get("/api/not-a-route")
    assert response.status_code == 404
