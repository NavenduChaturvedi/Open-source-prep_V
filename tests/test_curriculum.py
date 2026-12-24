from __future__ import annotations

from pathlib import Path

from academy import create_app
from academy.content import MARKDOWN_ACTIVITY_TYPES, QUESTION_TYPES, validate_content


CONTENT_DIR = Path(__file__).resolve().parent.parent / "content"


def _load_programme():
    result = validate_content(CONTENT_DIR)
    assert result.ok, "\n".join(str(issue) for issue in result.errors)
    assert result.programme is not None
    return result


def test_real_curriculum_is_fully_integrated() -> None:
    result = _load_programme()
    programme = result.programme

    assert len(programme.weeks) == 12
    assert [week.week for week in programme.weeks] == list(range(1, 13))
    assert [week.status for week in programme.weeks] == ["ready"] * 10 + [
        "outline",
        "outline",
    ]
    assert [week.days[0].day for week in programme.weeks] == [
        1,
        8,
        15,
        22,
        29,
        36,
        43,
        50,
        57,
        64,
        71,
        78,
    ]
    assert [week.days[-1].day for week in programme.weeks] == [
        7,
        14,
        21,
        28,
        35,
        42,
        49,
        56,
        63,
        70,
        77,
        84,
    ]
    assert all(len(week.days) == 7 for week in programme.weeks)

    all_days = [day for week in programme.weeks for day in week.days]
    assert [day.day for day in all_days] == list(range(1, 85))

    activities = programme.activities
    activity_ids = [activity.id for activity in activities]
    assert len(activity_ids) == 233
    assert len(set(activity_ids)) == len(activity_ids)
    assert all(activity.minutes > 0 for activity in activities)

    ready_activities = [
        activity
        for week in programme.weeks
        if week.is_ready
        for day in week.days
        for activity in day.activities
    ]
    outline_activities = [
        activity
        for week in programme.weeks
        if not week.is_ready
        for day in week.days
        for activity in day.activities
    ]
    assert len(ready_activities) == 219
    assert len(outline_activities) == 14
    assert all(activity.type in MARKDOWN_ACTIVITY_TYPES for activity in outline_activities)
    assert all(activity.file is None and activity.quiz is None for activity in outline_activities)
    assert all(not activity.id.endswith("-outline") for activity in ready_activities)

    quiz_activities = [activity for activity in activities if activity.type == "quiz"]
    assert len(quiz_activities) == 10
    assert all(activity.week <= 10 for activity in quiz_activities)
    assert all(activity.quiz is not None for activity in quiz_activities)

    warnings = [str(issue) for issue in result.warnings]
    assert warnings == [
        "weeks/week-01/week.json.days[6]: Day 7 plans 100 minutes; target is 90.",
        "weeks/week-02/week.json.days[6]: Day 14 plans 100 minutes; target is 90.",
        "weeks/week-03/week.json.days[6]: Day 21 plans 100 minutes; target is 90.",
        "weeks/week-04/week.json.days[6]: Day 28 plans 100 minutes; target is 90.",
    ]


def test_real_ready_quizzes_are_compatible_with_the_quiz_engine() -> None:
    result = _load_programme()
    programme = result.programme

    quizzes = [
        activity.quiz
        for activity in programme.activities
        if activity.type == "quiz" and activity.quiz is not None
    ]
    assert [quiz.id for quiz in quizzes] == [
        f"gsoc-week-{week:02d}-review" for week in range(1, 11)
    ]
    assert len({quiz.id for quiz in quizzes}) == 10

    total_questions = 0
    for week_number, quiz in enumerate(quizzes, start=1):
        assert quiz.pass_percentage in range(1, 101)
        assert len(quiz.questions) == 21
        assert len({question.id for question in quiz.questions}) == len(quiz.questions)
        assert sum(question.points for question in quiz.questions) > 0
        for question in quiz.questions:
            assert question.type in QUESTION_TYPES
            assert question.points >= 1
            assert question.prompt.strip()
            assert question.explanation.strip()

            if question.type in {"single_choice", "multi_choice"}:
                option_ids = [option.id for option in question.options]
                assert len(option_ids) >= 2
                assert len(set(option_ids)) == len(option_ids)
                if question.type == "single_choice":
                    assert isinstance(question.answer, str)
                    assert question.answer in option_ids
                    assert not question.accepted_answers
                else:
                    assert isinstance(question.answer, tuple)
                    assert question.answer
                    assert len(set(question.answer)) == len(question.answer)
                    assert all(item in option_ids for item in question.answer)
                    assert not question.accepted_answers
            elif question.type == "true_false":
                assert isinstance(question.answer, bool)
                assert not question.options
                assert not question.accepted_answers
            else:
                assert question.answer is None
                assert not question.options
                assert question.accepted_answers

        if week_number in {5, 6}:
            assert {question.type for question in quiz.questions} == QUESTION_TYPES
        total_questions += len(quiz.questions)

    assert total_questions == 210

    question_types = {
        question.type
        for quiz in quizzes
        for question in quiz.questions
    }
    assert question_types == QUESTION_TYPES


def test_real_outline_weeks_are_non_completable_and_expose_no_content(
    tmp_path: Path,
) -> None:
    app = create_app(
        {
            "DATABASE": str(tmp_path / "curriculum.sqlite3"),
            "CONTENT_DIR": str(CONTENT_DIR),
            "TESTING": True,
        }
    )
    client = app.test_client()

    programme = client.get("/api/programme")
    assert programme.status_code == 200
    weeks = programme.get_json()["weeks"]
    assert len(weeks) == 12
    for week in weeks[:10]:
        assert week["status"] == "ready"
        assert week["is_ready"] is True
        assert week["progress"]["available"] == week["progress"]["total"]
        assert week["progress"]["available"] > 0
    for week in weeks[10:]:
        assert week["status"] == "outline"
        assert week["is_ready"] is False
        assert week["progress"] == {
            "completed": 0,
            "available": 0,
            "total": 7,
            "percent": 0,
        }

    for week_number in (11, 12):
        response = client.get(f"/api/weeks/{week_number}")
        assert response.status_code == 200
        week_data = response.get_json()
        assert week_data["status"] == "outline"
        assert week_data["is_ready"] is False
        assert week_data["progress"]["available"] == 0
        assert [day["day"] for day in week_data["days"]] == list(
            range((week_number - 1) * 7 + 1, week_number * 7 + 1)
        )
        for day in week_data["days"]:
            for activity in day["activities"]:
                assert activity["available"] is False
                assert activity["completed"] is False
                assert activity["file"] is None
                assert activity["quiz"] is None

    outline_activity_id = "w11-d71-outline"
    activity = client.get(f"/api/activities/{outline_activity_id}")
    assert activity.status_code == 200
    activity_data = activity.get_json()
    assert activity_data["available"] is False
    assert activity_data["content"] is None
    assert activity_data["file"] is None

    rejected = client.post(f"/api/activities/{outline_activity_id}/complete")
    assert rejected.status_code == 409
    assert rejected.get_json()["error"]["code"] == "activity_not_available"

    for quiz_id in ("gsoc-week-11-review", "quiz-week-11", "gsoc-week-12-review"):
        missing = client.get(f"/api/quizzes/{quiz_id}")
        assert missing.status_code == 404
        assert missing.get_json()["error"]["code"] == "quiz_not_found"
