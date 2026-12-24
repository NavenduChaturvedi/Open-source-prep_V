"""Quiz scoring and attempt persistence for GSoC Academy.

Answer keys stay on the server. The quiz-taking payload is an explicit
allowlist, scoring happens here, and every submission stores an immutable
snapshot of the quiz definition plus the submitted answers and result.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import unicodedata
from dataclasses import dataclass

from . import outbox
from .content import (
    Activity,
    Day,
    Programme,
    Quiz,
    Question,
    SCORING_VERSION,
    Week,
)
from .ids import uuid7
from .learning import utc_now_iso


class QuizError(Exception):
    """Base class for quiz-domain errors."""


class QuizNotFoundError(QuizError):
    """Raised when a quiz is unknown or does not belong to a ready week."""


class AnswerValidationError(QuizError):
    """Raised when a submitted answer payload is malformed or invalid."""


class IdempotencyConflictError(QuizError):
    """Raised when a submission key is reused with different answers."""


@dataclass(frozen=True)
class ScoringOutcome:
    """Validated submitted answers and the server-calculated result."""

    answers: dict[str, object]
    result: dict[str, object]


def find_ready_quiz(
    programme: Programme, quiz_id: str
) -> tuple[Week, Day, Activity, Quiz] | None:
    """Find a quiz only when it belongs to a ready week."""
    for week in programme.weeks:
        if not week.is_ready:
            continue
        for day in week.days:
            for activity in day.activities:
                if (
                    activity.type == "quiz"
                    and activity.quiz is not None
                    and activity.quiz.id == quiz_id
                ):
                    return week, day, activity, activity.quiz
    return None


def _canonical_json(value: object) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def quiz_snapshot(quiz: Quiz) -> dict[str, object]:
    """Build the full server-side snapshot stored with each attempt."""
    questions: list[dict[str, object]] = []
    for question in quiz.questions:
        entry: dict[str, object] = {
            "id": question.id,
            "type": question.type,
            "prompt": question.prompt,
            "points": question.points,
            "explanation": question.explanation,
        }
        if question.options:
            entry["options"] = [
                {"id": option.id, "text": option.text}
                for option in question.options
            ]
        if question.type == "short_answer":
            entry["accepted_answers"] = list(question.accepted_answers)
        elif isinstance(question.answer, tuple):
            entry["answer"] = list(question.answer)
        else:
            entry["answer"] = question.answer
        questions.append(entry)
    return {
        "id": quiz.id,
        "title": quiz.title,
        "pass_percentage": quiz.pass_percentage,
        "questions": questions,
    }


def quiz_content_version(quiz: Quiz) -> str:
    """Return a deterministic content version derived from the quiz snapshot."""
    snapshot_json = _canonical_json(quiz_snapshot(quiz))
    digest = hashlib.sha256(snapshot_json.encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def quiz_taking_payload(
    week: Week,
    day: Day,
    activity: Activity,
    quiz: Quiz,
) -> dict[str, object]:
    """Return the explicit allowlisted payload for taking a quiz.

    Never includes answer keys, accepted answers, or explanations.
    """
    return {
        "id": quiz.id,
        "title": quiz.title,
        "pass_percentage": quiz.pass_percentage,
        "question_count": len(quiz.questions),
        "max_score": sum(question.points for question in quiz.questions),
        "activity_id": activity.id,
        "week": week.week,
        "day": day.day,
        "questions": [
            {
                "id": question.id,
                "type": question.type,
                "prompt": question.prompt,
                "points": question.points,
                "options": [
                    {"id": option.id, "text": option.text}
                    for option in question.options
                ],
            }
            for question in quiz.questions
        ],
    }


def normalize_short_answer(value: str) -> str:
    """Normalize a short answer for comparison.

    Comparison is case-insensitive, ignores leading/trailing whitespace,
    collapses internal whitespace, and applies Unicode NFKC normalization.
    """
    normalized = unicodedata.normalize("NFKC", value)
    return " ".join(normalized.split()).casefold()


def _validate_answer(question: Question, value: object) -> object:
    question_id = question.id
    if question.type == "single_choice":
        option_ids = {option.id for option in question.options}
        if not isinstance(value, str) or value not in option_ids:
            raise AnswerValidationError(
                f"Answer for question '{question_id}' must be one valid option ID."
            )
        return value

    if question.type == "multi_choice":
        option_ids = {option.id for option in question.options}
        if not isinstance(value, list):
            raise AnswerValidationError(
                f"Answer for question '{question_id}' must be a list of valid option IDs."
            )
        selected: list[str] = []
        seen: set[str] = set()
        for item in value:
            if not isinstance(item, str) or item not in option_ids:
                raise AnswerValidationError(
                    f"Answer for question '{question_id}' contains an invalid option ID."
                )
            if item in seen:
                raise AnswerValidationError(
                    f"Answer for question '{question_id}' contains duplicate option IDs."
                )
            seen.add(item)
            selected.append(item)
        return selected

    if question.type == "true_false":
        if not isinstance(value, bool):
            raise AnswerValidationError(
                f"Answer for question '{question_id}' must be true or false."
            )
        return value

    if question.type == "short_answer":
        if not isinstance(value, str):
            raise AnswerValidationError(
                f"Answer for question '{question_id}' must be a string."
            )
        return value

    raise AnswerValidationError(
        f"Question '{question_id}' has an unsupported type."
    )


def _is_correct(question: Question, submitted: object) -> bool:
    if question.type == "single_choice":
        return submitted == question.answer
    if question.type == "multi_choice":
        if not isinstance(submitted, list):
            return False
        if not isinstance(question.answer, tuple):
            return False
        return set(submitted) == set(question.answer)
    if question.type == "true_false":
        return submitted is question.answer
    if question.type == "short_answer":
        if not isinstance(submitted, str):
            return False
        normalized = normalize_short_answer(submitted)
        return any(
            normalized == normalize_short_answer(accepted)
            for accepted in question.accepted_answers
        )
    return False


def score_quiz(quiz: Quiz, raw_answers: object) -> ScoringOutcome:
    """Validate and score submitted answers on the server.

    Missing questions are treated as unanswered and score zero. Unknown
    question IDs and invalid answer types or option IDs are rejected.
    """
    if not isinstance(raw_answers, dict):
        raise AnswerValidationError(
            "'answers' must be a JSON object mapping question IDs to answers."
        )

    questions_by_id = {question.id: question for question in quiz.questions}
    for question_id in raw_answers:
        if not isinstance(question_id, str) or question_id not in questions_by_id:
            raise AnswerValidationError(f"Unknown question ID '{question_id}'.")

    answers: dict[str, object] = {}
    for question in quiz.questions:
        if question.id in raw_answers:
            answers[question.id] = _validate_answer(
                question, raw_answers[question.id]
            )

    score = 0
    max_score = 0
    results: list[dict[str, object]] = []
    for question in quiz.questions:
        max_score += question.points
        answered = question.id in answers
        submitted = answers.get(question.id)
        correct = answered and _is_correct(question, submitted)
        points_awarded = question.points if correct else 0
        score += points_awarded

        entry: dict[str, object] = {
            "id": question.id,
            "type": question.type,
            "prompt": question.prompt,
            "submitted_answer": submitted if answered else None,
            "answered": answered,
            "correct": correct,
            "points_awarded": points_awarded,
            "points_possible": question.points,
            "explanation": question.explanation,
        }
        if question.type == "short_answer":
            entry["accepted_answers"] = list(question.accepted_answers)
        elif isinstance(question.answer, tuple):
            entry["correct_answer"] = list(question.answer)
        else:
            entry["correct_answer"] = question.answer
        results.append(entry)

    passed = score * 100 >= quiz.pass_percentage * max_score
    percentage = round(score * 100 / max_score, 2)
    result: dict[str, object] = {
        "score": score,
        "max_score": max_score,
        "percentage": percentage,
        "passed": passed,
        "pass_percentage": quiz.pass_percentage,
        "scoring_version": SCORING_VERSION,
        "questions": results,
    }
    return ScoringOutcome(answers=answers, result=result)


def _attempt_payload(row: sqlite3.Row) -> dict[str, object]:
    result = json.loads(row["result_json"])
    answers = json.loads(row["answers_json"])
    return {
        "id": row["id"],
        "quiz_id": row["quiz_id"],
        "content_version": row["content_version"],
        "scoring_version": row["scoring_version"],
        "submitted_at": row["submitted_at"],
        "score": row["score"],
        "max_score": row["max_score"],
        "percentage": result["percentage"],
        "passed": bool(row["passed"]),
        "pass_percentage": result["pass_percentage"],
        "answers": answers,
        "questions": result["questions"],
    }


def list_attempts(
    connection: sqlite3.Connection,
    quiz_id: str,
    programme_id: str = "gsoc-academy",
) -> list[dict[str, object]]:
    """Return attempts for a quiz in one programme, newest first."""
    rows = connection.execute(
        """
        SELECT * FROM quiz_attempts
        WHERE programme_id = ? AND quiz_id = ?
        ORDER BY submitted_at DESC, id DESC
        """,
        (programme_id, quiz_id),
    ).fetchall()
    return [_attempt_payload(row) for row in rows]


def get_attempt(
    connection: sqlite3.Connection,
    attempt_id: int,
    programme_id: str | None = None,
) -> dict[str, object] | None:
    """Return one stored attempt, optionally scoped to a programme."""
    if programme_id is None:
        row = connection.execute(
            "SELECT * FROM quiz_attempts WHERE id = ?", (attempt_id,)
        ).fetchone()
    else:
        row = connection.execute(
            "SELECT * FROM quiz_attempts WHERE id = ? AND programme_id = ?",
            (attempt_id, programme_id),
        ).fetchone()
    if row is None:
        return None
    return _attempt_payload(row)


def submit_attempt(
    connection: sqlite3.Connection,
    programme: Programme,
    quiz_id: str,
    raw_answers: object,
    *,
    submission_key: str | None = None,
    submitted_at: str | None = None,
) -> tuple[dict[str, object], bool]:
    """Score and store an attempt, and complete its quiz activity atomically.

    Returns ``(attempt_payload, created)``. If ``submission_key`` matches an
    earlier attempt for the same quiz with identical answers, that attempt is
    returned with ``created=False`` instead of inserting a duplicate.
    """
    found = find_ready_quiz(programme, quiz_id)
    if found is None:
        raise QuizNotFoundError(f"Unknown or unavailable quiz '{quiz_id}'")
    week, day, activity, quiz = found

    outcome = score_quiz(quiz, raw_answers)
    snapshot_json = _canonical_json(quiz_snapshot(quiz))
    content_version = (
        "sha256:"
        + hashlib.sha256(snapshot_json.encode("utf-8")).hexdigest()
    )
    answers_json = _canonical_json(outcome.answers)
    result: dict[str, object] = dict(outcome.result)
    if submission_key is not None:
        result["submission_key"] = submission_key
    result_json = _canonical_json(result)
    timestamp = submitted_at or utc_now_iso()

    score = int(outcome.result["score"])
    max_score = int(outcome.result["max_score"])
    passed = 1 if outcome.result["passed"] else 0

    programme_id = programme.id
    try:
        connection.execute("BEGIN IMMEDIATE")
        if submission_key is not None:
            rows = connection.execute(
                """
                SELECT * FROM quiz_attempts
                WHERE programme_id = ? AND quiz_id = ?
                ORDER BY id ASC
                """,
                (programme_id, quiz_id),
            ).fetchall()
            for row in rows:
                stored_result = json.loads(row["result_json"])
                if stored_result.get("submission_key") != submission_key:
                    continue
                stored_answers = json.loads(row["answers_json"])
                if stored_answers != outcome.answers:
                    raise IdempotencyConflictError(
                        "This submission key was already used with different answers."
                    )
                connection.rollback()
                return _attempt_payload(row), False

        attempt_ref = uuid7()
        cursor = connection.execute(
            """
            INSERT INTO quiz_attempts (
                quiz_id, content_version, scoring_version, quiz_snapshot_json,
                answers_json, result_json, score, max_score, passed, submitted_at,
                programme_id, attempt_ref
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                quiz_id,
                content_version,
                SCORING_VERSION,
                snapshot_json,
                answers_json,
                result_json,
                score,
                max_score,
                passed,
                timestamp,
                programme_id,
                attempt_ref,
            ),
        )
        attempt_id = cursor.lastrowid
        existing_progress = connection.execute(
            """
            SELECT completed, revision FROM activity_progress
            WHERE programme_id = ? AND activity_id = ?
            """,
            (programme_id, activity.id),
        ).fetchone()
        if existing_progress is None:
            connection.execute(
                """
                INSERT INTO activity_progress (
                    programme_id, activity_id, completed, completed_at,
                    revision, updated_at
                ) VALUES (?, ?, 1, ?, 1, ?)
                """,
                (programme_id, activity.id, timestamp, timestamp),
            )
            progress_revision = 1
            completion_changed = True
        elif existing_progress["completed"] == 0:
            connection.execute(
                """
                UPDATE activity_progress
                SET completed = 1, completed_at = ?, revision = revision + 1,
                    updated_at = ?
                WHERE programme_id = ? AND activity_id = ?
                """,
                (timestamp, timestamp, programme_id, activity.id),
            )
            progress_revision = int(existing_progress["revision"]) + 1
            completion_changed = True
        else:
            progress_revision = int(existing_progress["revision"])
            completion_changed = False
        outbox.enqueue_quiz_attempt_event(
            connection,
            programme_id=programme_id,
            week=week.week,
            day=day.day,
            activity=activity,
            quiz_id=quiz_id,
            attempt_ref=attempt_ref,
            content_version=content_version,
            scoring_version=SCORING_VERSION,
            score=score,
            max_score=max_score,
            passed=bool(passed),
            percentage=outcome.result["percentage"],
            revision=progress_revision,
            estimated_minutes=activity.minutes if completion_changed else 0,
            occurred_at=timestamp,
        )
        connection.commit()
    except BaseException:
        if connection.in_transaction:
            connection.rollback()
        raise

    row = connection.execute(
        "SELECT * FROM quiz_attempts WHERE id = ?", (attempt_id,)
    ).fetchone()
    assert row is not None
    return _attempt_payload(row), True
