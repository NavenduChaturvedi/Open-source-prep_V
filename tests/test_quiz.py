from __future__ import annotations

import json
from pathlib import Path

import pytest

from academy import learning, quiz
from academy.content import Option, Question, Quiz, SCORING_VERSION, load_programme
from academy.db import connect, init_db
from support import install_quiz_activity, sample_quiz


CORRECT_ANSWERS = {
    "q1": "b",
    "q2": ["a", "c"],
    "q3": True,
    "q4": "git status",
}
FAILING_ANSWERS = {
    "q1": "a",
    "q2": ["a"],
    "q3": True,
    "q4": "git log",
}


def _unit_quiz() -> Quiz:
    return Quiz(
        id="quiz-unit",
        title="Unit quiz",
        pass_percentage=70,
        questions=(
            Question(
                id="q1",
                type="single_choice",
                prompt="Pick B.",
                points=2,
                explanation="SECRET-EXPLANATION single choice.",
                options=(Option("a", "A"), Option("b", "B")),
                answer="b",
            ),
            Question(
                id="q2",
                type="multi_choice",
                prompt="Pick A and C.",
                points=2,
                explanation="SECRET-EXPLANATION multi choice.",
                options=(
                    Option("a", "A"),
                    Option("b", "B"),
                    Option("c", "C"),
                ),
                answer=("a", "c"),
            ),
            Question(
                id="q3",
                type="true_false",
                prompt="True or false?",
                points=1,
                explanation="SECRET-EXPLANATION true false.",
                answer=True,
            ),
            Question(
                id="q4",
                type="short_answer",
                prompt="Type a command.",
                points=1,
                explanation="SECRET-EXPLANATION short answer.",
                accepted_answers=("git status", "git  status"),
            ),
        ),
    )


@pytest.fixture
def quiz_setup(make_content_pack, tmp_path: Path):
    pack = make_content_pack()
    install_quiz_activity(pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz())
    db_path = tmp_path / "quiz-domain.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        yield pack, connection, load_programme(pack)
    finally:
        connection.close()


def test_score_quiz_scores_all_question_types_at_full_marks() -> None:
    outcome = quiz.score_quiz(_unit_quiz(), CORRECT_ANSWERS)

    assert outcome.answers == CORRECT_ANSWERS
    result = outcome.result
    assert result["score"] == 6
    assert result["max_score"] == 6
    assert result["percentage"] == 100.0
    assert result["passed"] is True
    assert result["pass_percentage"] == 70
    assert result["scoring_version"] == SCORING_VERSION
    assert [item["correct"] for item in result["questions"]] == [
        True,
        True,
        True,
        True,
    ]
    assert [item["points_awarded"] for item in result["questions"]] == [2, 2, 1, 1]
    assert result["questions"][0]["correct_answer"] == "b"
    assert result["questions"][1]["correct_answer"] == ["a", "c"]
    assert result["questions"][2]["correct_answer"] is True
    assert result["questions"][3]["accepted_answers"] == [
        "git status",
        "git  status",
    ]
    assert all(
        "SECRET-EXPLANATION" in item["explanation"]
        for item in result["questions"]
    )


@pytest.mark.parametrize(
    ("question_id", "correct", "wrong"),
    [
        ("q1", "b", "a"),
        ("q2", ["c", "a"], ["a"]),
        ("q3", True, False),
        ("q4", "  GIT   Status  ", "git log"),
    ],
)
def test_each_question_type_scores_correct_and_incorrect(
    question_id: str, correct: object, wrong: object
) -> None:
    source = _unit_quiz()
    question = next(item for item in source.questions if item.id == question_id)
    one_question = Quiz(
        id="quiz-one",
        title="One question",
        pass_percentage=70,
        questions=(question,),
    )

    good = quiz.score_quiz(one_question, {question_id: correct}).result
    assert good["score"] == question.points
    assert good["passed"] is True
    assert good["questions"][0]["correct"] is True
    assert good["questions"][0]["points_awarded"] == question.points

    bad = quiz.score_quiz(one_question, {question_id: wrong}).result
    assert bad["score"] == 0
    assert bad["percentage"] == 0.0
    assert bad["passed"] is False
    assert bad["questions"][0]["correct"] is False
    assert bad["questions"][0]["points_awarded"] == 0


def test_short_answer_normalization_preserves_submitted_value() -> None:
    source = _unit_quiz()
    short = next(item for item in source.questions if item.id == "q4")
    only_short = Quiz(
        id="quiz-short",
        title="Short answer",
        pass_percentage=70,
        questions=(short,),
    )
    raw = "  ＧＩＴ\tStatus  "
    outcome = quiz.score_quiz(only_short, {"q4": raw})

    assert outcome.answers["q4"] == raw
    assert outcome.result["score"] == 1
    assert outcome.result["passed"] is True
    assert outcome.result["questions"][0]["submitted_answer"] == raw


def test_multi_choice_has_no_partial_credit_and_empty_selection_is_wrong() -> None:
    source = _unit_quiz()
    multi = next(item for item in source.questions if item.id == "q2")
    only_multi = Quiz(
        id="quiz-multi",
        title="Multi choice",
        pass_percentage=70,
        questions=(multi,),
    )

    reordered = quiz.score_quiz(only_multi, {"q2": ["c", "a"]}).result
    assert reordered["score"] == 2
    assert reordered["questions"][0]["correct"] is True

    partial = quiz.score_quiz(only_multi, {"q2": ["a"]}).result
    assert partial["score"] == 0
    assert partial["questions"][0]["correct"] is False

    empty = quiz.score_quiz(only_multi, {"q2": []}).result
    assert empty["score"] == 0
    assert empty["questions"][0]["correct"] is False


def test_missing_answers_are_unanswered_and_score_zero() -> None:
    outcome = quiz.score_quiz(_unit_quiz(), {"q3": True})
    result = outcome.result

    assert outcome.answers == {"q3": True}
    assert result["score"] == 1
    assert result["max_score"] == 6
    assert result["percentage"] == 16.67
    assert result["passed"] is False
    unanswered = result["questions"][0]
    assert unanswered["answered"] is False
    assert unanswered["submitted_answer"] is None
    assert unanswered["correct"] is False
    assert unanswered["points_awarded"] == 0
    assert result["questions"][2]["correct"] is True


def test_pass_fail_uses_weighted_score_at_threshold() -> None:
    just_below = quiz.score_quiz(
        _unit_quiz(), {"q1": "b", "q2": ["a", "c"]}
    ).result
    assert just_below["score"] == 4
    assert just_below["percentage"] == 66.67
    assert just_below["passed"] is False

    passing = quiz.score_quiz(
        _unit_quiz(), {"q1": "b", "q2": ["a", "c"], "q3": True}
    ).result
    assert passing["score"] == 5
    assert passing["percentage"] == 83.33
    assert passing["passed"] is True


@pytest.mark.parametrize(
    "answers",
    [
        None,
        "b",
        ["b"],
        {"missing": "b"},
        {"q1": 1},
        {"q1": "z"},
        {"q1": ["b"]},
        {"q1": None},
        {"q2": "a"},
        {"q2": "ac"},
        {"q2": ["z"]},
        {"q2": ["a", 1]},
        {"q2": ["a", "a"]},
        {"q3": "true"},
        {"q3": 1},
        {"q3": 0},
        {"q3": None},
        {"q4": True},
        {"q4": ["git status"]},
        {"q4": 4},
    ],
)
def test_score_quiz_rejects_malformed_answers(answers: object) -> None:
    with pytest.raises(quiz.AnswerValidationError) as exc_info:
        quiz.score_quiz(_unit_quiz(), answers)

    assert "SECRET" not in str(exc_info.value)


def test_quiz_taking_payload_is_allowlisted_and_omits_answer_keys(
    make_content_pack, tmp_path: Path
) -> None:
    pack = make_content_pack(name="safe-payload")
    install_quiz_activity(pack, 1, "weeks/week-01/quiz-w01.json", sample_quiz())
    install_quiz_activity(
        pack, 2, "weeks/week-02/quiz-w02.json", sample_quiz("quiz-w02")
    )
    programme = load_programme(pack)

    found = quiz.find_ready_quiz(programme, "quiz-w01")
    assert found is not None
    week, day, activity, quiz_model = found
    payload = quiz.quiz_taking_payload(week, day, activity, quiz_model)

    assert set(payload) == {
        "id",
        "title",
        "pass_percentage",
        "question_count",
        "max_score",
        "activity_id",
        "week",
        "day",
        "questions",
    }
    assert payload["id"] == "quiz-w01"
    assert payload["activity_id"] == "w01-d01.quiz"
    assert payload["week"] == 1
    assert payload["day"] == 1
    assert payload["question_count"] == 4
    assert payload["max_score"] == 6
    assert [item["id"] for item in payload["questions"]] == [
        "q1",
        "q2",
        "q3",
        "q4",
    ]
    for item in payload["questions"]:
        assert set(item) == {"id", "type", "prompt", "points", "options"}
        for option in item["options"]:
            assert set(option) == {"id", "text"}

    body = json.dumps(payload)
    assert "SECRET-EXPLANATION" not in body
    for forbidden in ('"answer"', '"accepted_answers"', '"explanation"'):
        assert forbidden not in body

    # A quiz referenced from an outline week is not a ready quiz.
    assert quiz.find_ready_quiz(programme, "quiz-w02") is None
    assert quiz.find_ready_quiz(programme, "missing") is None
    outline_activity = programme.weeks[1].days[0].activities[0]
    assert outline_activity.type == "quiz"
    assert outline_activity.quiz is None


def test_submit_attempt_stores_snapshot_answers_result_and_completion(
    quiz_setup,
) -> None:
    _pack, connection, programme = quiz_setup

    attempt, created = quiz.submit_attempt(
        connection,
        programme,
        "quiz-w01",
        CORRECT_ANSWERS,
        submitted_at="2026-12-24T10:00:00Z",
    )

    assert created is True
    assert attempt["id"] == 1
    assert attempt["quiz_id"] == "quiz-w01"
    assert attempt["score"] == 6
    assert attempt["max_score"] == 6
    assert attempt["percentage"] == 100.0
    assert attempt["passed"] is True
    assert attempt["pass_percentage"] == 70
    assert attempt["scoring_version"] == SCORING_VERSION
    assert attempt["submitted_at"] == "2026-12-24T10:00:00Z"
    assert attempt["content_version"].startswith("sha256:")
    assert attempt["answers"] == CORRECT_ANSWERS
    assert len(attempt["questions"]) == 4
    assert all(item["correct"] for item in attempt["questions"])

    row = connection.execute("SELECT * FROM quiz_attempts").fetchone()
    assert row["quiz_id"] == "quiz-w01"
    assert row["content_version"] == attempt["content_version"]
    assert row["scoring_version"] == SCORING_VERSION
    assert row["score"] == 6
    assert row["max_score"] == 6
    assert row["passed"] == 1
    assert row["submitted_at"] == "2026-12-24T10:00:00Z"

    snapshot = json.loads(row["quiz_snapshot_json"])
    assert snapshot["id"] == "quiz-w01"
    assert snapshot["title"] == "Week 1 check"
    assert snapshot["pass_percentage"] == 70
    assert len(snapshot["questions"]) == 4
    assert snapshot["questions"][0]["answer"] == "b"
    assert snapshot["questions"][1]["answer"] == ["a", "c"]
    assert snapshot["questions"][2]["answer"] is True
    assert snapshot["questions"][3]["accepted_answers"] == [
        "git status",
        "git  status",
    ]
    assert all(
        "SECRET-EXPLANATION" in item["explanation"]
        for item in snapshot["questions"]
    )
    assert json.loads(row["answers_json"]) == CORRECT_ANSWERS
    stored_result = json.loads(row["result_json"])
    assert stored_result["score"] == 6
    assert stored_result["percentage"] == 100.0
    assert stored_result["passed"] is True
    assert stored_result["scoring_version"] == SCORING_VERSION
    assert stored_result["questions"][0]["explanation"].startswith(
        "SECRET-EXPLANATION"
    )

    progress = connection.execute(
        "SELECT activity_id, completed_at FROM activity_progress"
    ).fetchall()
    assert [
        (progress_row["activity_id"], progress_row["completed_at"])
        for progress_row in progress
    ] == [("w01-d01.quiz", "2026-12-24T10:00:00Z")]


def test_invalid_quiz_submission_creates_no_attempt_or_completion(
    quiz_setup,
) -> None:
    _pack, connection, programme = quiz_setup

    with pytest.raises(quiz.AnswerValidationError):
        quiz.submit_attempt(
            connection, programme, "quiz-w01", {"q1": "not-an-option"}
        )
    with pytest.raises(quiz.QuizNotFoundError):
        quiz.submit_attempt(
            connection, programme, "missing-quiz", CORRECT_ANSWERS
        )

    assert connection.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0] == 0
    assert (
        connection.execute("SELECT COUNT(*) FROM activity_progress").fetchone()[0]
        == 0
    )


def test_multiple_attempts_and_historical_immutability(quiz_setup) -> None:
    _pack, connection, programme = quiz_setup

    first, created = quiz.submit_attempt(
        connection,
        programme,
        "quiz-w01",
        FAILING_ANSWERS,
        submitted_at="2026-12-24T10:00:00Z",
    )
    assert created is True
    assert first["score"] == 1
    assert first["percentage"] == 16.67
    assert first["passed"] is False
    row_before = dict(connection.execute("SELECT * FROM quiz_attempts").fetchone())

    second, created = quiz.submit_attempt(
        connection,
        programme,
        "quiz-w01",
        CORRECT_ANSWERS,
        submitted_at="2026-12-24T11:00:00Z",
    )
    assert created is True
    assert second["id"] == first["id"] + 1
    assert second["score"] == 6
    assert second["passed"] is True

    row_after = dict(
        connection.execute(
            "SELECT * FROM quiz_attempts WHERE id = ?", (first["id"],)
        ).fetchone()
    )
    assert row_after == row_before

    progress = connection.execute(
        "SELECT activity_id, completed_at FROM activity_progress"
    ).fetchone()
    assert progress["activity_id"] == "w01-d01.quiz"
    assert progress["completed_at"] == "2026-12-24T10:00:00Z"

    attempts = quiz.list_attempts(connection, "quiz-w01")
    assert [item["id"] for item in attempts] == [second["id"], first["id"]]
    assert attempts[0] == second
    assert attempts[1] == first
    assert quiz.get_attempt(connection, first["id"]) == first
    assert quiz.get_attempt(connection, 9999) is None


def test_new_content_version_does_not_rewrite_historical_snapshot(
    quiz_setup,
) -> None:
    pack, connection, programme = quiz_setup

    first, _created = quiz.submit_attempt(
        connection,
        programme,
        "quiz-w01",
        CORRECT_ANSWERS,
        submitted_at="2026-12-24T10:00:00Z",
    )
    row_before = dict(connection.execute("SELECT * FROM quiz_attempts").fetchone())

    updated_quiz = sample_quiz()
    updated_quiz["title"] = "Updated week 1 check"
    updated_quiz["questions"][0]["answer"] = "a"
    updated_quiz["questions"][0]["explanation"] = "NEW EXPLANATION"
    quiz_path = pack / "weeks" / "week-01" / "quiz-w01.json"
    quiz_path.write_text(json.dumps(updated_quiz, indent=2) + "\n", encoding="utf-8")

    updated_programme = load_programme(pack)
    second, _created = quiz.submit_attempt(
        connection,
        updated_programme,
        "quiz-w01",
        CORRECT_ANSWERS,
        submitted_at="2026-12-24T11:00:00Z",
    )

    assert second["content_version"] != first["content_version"]
    second_row = connection.execute(
        "SELECT * FROM quiz_attempts WHERE id = ?", (second["id"],)
    ).fetchone()
    second_snapshot = json.loads(second_row["quiz_snapshot_json"])
    assert second_snapshot["title"] == "Updated week 1 check"
    assert second_snapshot["questions"][0]["answer"] == "a"
    assert second_snapshot["questions"][0]["explanation"] == "NEW EXPLANATION"

    first_row_after = dict(
        connection.execute(
            "SELECT * FROM quiz_attempts WHERE id = ?", (first["id"],)
        ).fetchone()
    )
    assert first_row_after == row_before
    first_snapshot = json.loads(first_row_after["quiz_snapshot_json"])
    assert first_snapshot["title"] == "Week 1 check"
    assert first_snapshot["questions"][0]["answer"] == "b"


def test_submission_key_replays_and_rejects_conflicting_answers(
    quiz_setup,
) -> None:
    _pack, connection, programme = quiz_setup

    first, created = quiz.submit_attempt(
        connection,
        programme,
        "quiz-w01",
        CORRECT_ANSWERS,
        submission_key="same-submission",
        submitted_at="2026-12-24T10:00:00Z",
    )
    assert created is True

    replay, created = quiz.submit_attempt(
        connection,
        programme,
        "quiz-w01",
        CORRECT_ANSWERS,
        submission_key="same-submission",
        submitted_at="2026-12-24T10:05:00Z",
    )
    assert created is False
    assert replay == first
    assert connection.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0] == 1
    progress = connection.execute(
        "SELECT completed_at FROM activity_progress WHERE activity_id = ?",
        ("w01-d01.quiz",),
    ).fetchone()
    assert progress["completed_at"] == "2026-12-24T10:00:00Z"

    with pytest.raises(quiz.IdempotencyConflictError):
        quiz.submit_attempt(
            connection,
            programme,
            "quiz-w01",
            FAILING_ANSWERS,
            submission_key="same-submission",
            submitted_at="2026-12-24T10:10:00Z",
        )
    assert connection.execute("SELECT COUNT(*) FROM quiz_attempts").fetchone()[0] == 1
    assert not connection.in_transaction


def test_manual_completion_and_undo_reject_quiz_activity(quiz_setup) -> None:
    _pack, connection, programme = quiz_setup

    with pytest.raises(learning.QuizActivityRequiresSubmissionError):
        learning.complete_activity(connection, programme, "w01-d01.quiz")
    with pytest.raises(learning.QuizActivityRequiresSubmissionError):
        learning.undo_activity(connection, programme, "w01-d01.quiz")
    assert (
        connection.execute("SELECT COUNT(*) FROM activity_progress").fetchone()[0]
        == 0
    )

    quiz.submit_attempt(
        connection, programme, "quiz-w01", CORRECT_ANSWERS
    )
    with pytest.raises(learning.QuizActivityRequiresSubmissionError):
        learning.undo_activity(connection, programme, "w01-d01.quiz")
    assert (
        connection.execute("SELECT COUNT(*) FROM activity_progress").fetchone()[0]
        == 1
    )
