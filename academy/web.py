"""Server-rendered page shells for the GSoC Academy frontend.

The pages themselves are progressively enhanced with vanilla JavaScript that
reads and writes all learner state through the existing JSON API.
"""

from __future__ import annotations

from flask import Blueprint, redirect, render_template, session, url_for

from .account import SESSION_USER_KEY

web = Blueprint("web", __name__)


@web.before_request
def require_signed_in():
    """The unauthenticated app is intentionally only a sign-in surface."""
    user_id = session.get(SESSION_USER_KEY)
    if not isinstance(user_id, str) or not user_id:
        return render_template("signin.html", active_page=None, page_id="signin")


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


@web.get("/question-banks")
def question_banks_page():
    return render_template("question_banks.html", active_page="question-banks", page_id="question-banks")


@web.get("/question-banks/<bank_id>")
@web.get("/question-banks/<bank_id>/week-<int:week>")
def question_bank_page(bank_id: str, week: int | None = None):
    return render_template("question_bank.html", active_page="question-banks", page_id="question-bank", bank_id=bank_id)


@web.get("/shared")
def shared_page():
    return render_template("shared.html", active_page="shared", page_id="shared")


@web.get("/settings")
def settings_page():
    return render_template("settings.html", active_page="settings", page_id="settings")
