"""GSoC Academy local application."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from flask import Flask

from . import account, db, sync
from .api import api as api_blueprint
from .programmes import sync_configured_programmes
from .web import web as web_blueprint

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def create_app(config: dict[str, Any] | None = None) -> Flask:
    """Create the Flask application."""
    app = Flask(__name__)
    app.config.from_mapping(
        DATABASE=str(PROJECT_ROOT / "data" / "academy.sqlite3"),
        CONTENT_DIR=str(PROJECT_ROOT / "content"),
    )
    if config:
        app.config.update(config)

    db.init_app(app)
    account.init_app(app)
    sync_configured_programmes(app)
    app.register_blueprint(api_blueprint)
    app.register_blueprint(web_blueprint)

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    # Start the outbound sync worker only after the app, database schema and
    # configured programmes are fully initialised.
    sync.init_app(app)

    return app
