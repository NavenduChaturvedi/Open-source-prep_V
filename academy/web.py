"""Server-rendered page shells for the GSoC Academy frontend.

The pages themselves are progressively enhanced with vanilla JavaScript that
reads and writes all learner state through the existing JSON API.
"""

from __future__ import annotations

from flask import Blueprint, render_template

web = Blueprint("web", __name__)


@web.get("/")
def dashboard():
    return render_template("dashboard.html", active_page="dashboard", page_id="dashboard")


@web.get("/curriculum")
def curriculum():
    return render_template(
        "curriculum.html", active_page="curriculum", page_id="curriculum"
    )


@web.get("/weeks/<int:week_number>")
def week_page(week_number: int):
    return render_template(
        "week.html",
        active_page="curriculum",
        page_id="week",
        week_number=week_number,
    )


@web.get("/activities/<activity_id>")
def activity_page(activity_id: str):
    return render_template(
        "activity.html",
        active_page="curriculum",
        page_id="activity",
        activity_id=activity_id,
    )


@web.get("/quizzes/<quiz_id>")
def quiz_page(quiz_id: str):
    return render_template(
        "quiz.html",
        active_page="curriculum",
        page_id="quiz",
        quiz_id=quiz_id,
    )


@web.get("/progress")
def progress_page():
    return render_template("progress.html", active_page="progress", page_id="progress")


@web.get("/shared")
def shared_page():
    return render_template("shared.html", active_page="shared", page_id="shared")


@web.get("/settings")
def settings_page():
    return render_template("settings.html", active_page="settings", page_id="settings")
