"""Load and validate the file-based curriculum content pack.

Security note: ``Quiz`` and ``Question`` objects contain server-side answer
keys and explanations. They must never be returned directly from an HTTP
endpoint. The quiz API constructs an explicit, allowlisted quiz-taking
response instead.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, Iterable

TOTAL_WEEKS = 12
DAYS_PER_WEEK = 7
TOTAL_DAYS = TOTAL_WEEKS * DAYS_PER_WEEK
DAILY_MINUTES = 90
SCORING_VERSION = 1

WEEK_STATUSES = frozenset({"outline", "ready"})
MARKDOWN_ACTIVITY_TYPES = frozenset(
    {"lecture", "lesson", "notes", "exercise", "project_milestone", "review"}
)
ACTIVITY_TYPES = MARKDOWN_ACTIVITY_TYPES | {"quiz"}
QUESTION_TYPES = frozenset(
    {"single_choice", "multi_choice", "true_false", "short_answer"}
)

PROGRAMME_FIELDS = frozenset(
    {
        "id",
        "title",
        "description",
        "total_weeks",
        "days_per_week",
        "daily_minutes",
        "weeks",
        "projects",
    }
)
PROJECT_FIELDS = frozenset(
    {
        "id",
        "title",
        "description",
        "technologies",
        "difficulty",
        "learning_outcomes",
        "deliverables",
        "brief_file",
        "milestones",
    }
)
MILESTONE_FIELDS = frozenset({"id", "title"})
WEEK_FIELDS = frozenset({"week", "title", "theme", "objectives", "status", "days"})
DAY_FIELDS = frozenset({"day", "title", "goal", "activities"})
ACTIVITY_FIELDS = frozenset(
    {
        "id",
        "type",
        "title",
        "minutes",
        "file",
        "quiz",
        "project_id",
        "milestone_id",
    }
)
QUIZ_FIELDS = frozenset({"id", "title", "pass_percentage", "questions"})
QUESTION_FIELDS = frozenset(
    {
        "id",
        "type",
        "prompt",
        "points",
        "explanation",
        "options",
        "answer",
        "accepted_answers",
    }
)
OPTION_FIELDS = frozenset({"id", "text"})


@dataclass(frozen=True)
class Option:
    id: str
    text: str


@dataclass(frozen=True)
class Question:
    id: str
    type: str
    prompt: str
    points: int
    explanation: str
    options: tuple[Option, ...] = ()
    answer: str | tuple[str, ...] | bool | None = None
    accepted_answers: tuple[str, ...] = ()


@dataclass(frozen=True)
class Quiz:
    id: str
    title: str
    pass_percentage: int
    questions: tuple[Question, ...]


@dataclass(frozen=True)
class ProjectMilestone:
    id: str
    title: str


@dataclass(frozen=True)
class Project:
    id: str
    title: str
    description: str
    technologies: tuple[str, ...]
    difficulty: str
    learning_outcomes: tuple[str, ...]
    deliverables: tuple[str, ...]
    brief_file: str
    milestones: tuple[ProjectMilestone, ...]


@dataclass(frozen=True)
class Activity:
    id: str
    type: str
    title: str
    minutes: int
    week: int
    day: int
    file: str | None = None
    quiz: Quiz | None = None
    project_id: str | None = None
    milestone_id: str | None = None


@dataclass(frozen=True)
class Day:
    day: int
    title: str
    goal: str
    activities: tuple[Activity, ...]

    @property
    def planned_minutes(self) -> int:
        return sum(activity.minutes for activity in self.activities)


@dataclass(frozen=True)
class Week:
    week: int
    title: str
    theme: str
    objectives: tuple[str, ...]
    status: str
    days: tuple[Day, ...]

    @property
    def is_ready(self) -> bool:
        return self.status == "ready"


@dataclass(frozen=True)
class Programme:
    id: str
    title: str
    description: str
    total_weeks: int
    days_per_week: int
    daily_minutes: int
    weeks: tuple[Week, ...]
    projects: tuple[Project, ...]

    @property
    def activities(self) -> tuple[Activity, ...]:
        return tuple(
            activity
            for week in self.weeks
            for day in week.days
            for activity in day.activities
        )

    @property
    def total_days(self) -> int:
        return sum(len(week.days) for week in self.weeks)

    def day_entries(self) -> tuple[tuple[Week, Day], ...]:
        return tuple(
            (week, day)
            for week in self.weeks
            for day in week.days
        )

    def find_day(self, day_number: int) -> tuple[Week, Day] | None:
        for week in self.weeks:
            for day in week.days:
                if day.day == day_number:
                    return week, day
        return None


@dataclass(frozen=True)
class ValidationIssue:
    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.message}" if self.path else self.message


@dataclass(frozen=True)
class ValidationResult:
    programme: Programme | None
    errors: tuple[ValidationIssue, ...]
    warnings: tuple[ValidationIssue, ...]

    @property
    def ok(self) -> bool:
        return not self.errors


class ContentValidationError(Exception):
    """Raised when a content pack does not pass validation."""

    def __init__(self, errors: Iterable[ValidationIssue]):
        self.errors = tuple(errors)
        lines = "\n".join(f"- {issue}" for issue in self.errors)
        super().__init__(f"Invalid curriculum content:\n{lines}")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _unknown_fields(
    obj: dict[str, Any],
    allowed: frozenset[str],
    path: str,
    errors: list[ValidationIssue],
) -> None:
    for key in sorted(obj):
        if key not in allowed:
            errors.append(ValidationIssue(path, f"unknown field '{key}'"))


def _require_str(
    obj: dict[str, Any],
    key: str,
    path: str,
    errors: list[ValidationIssue],
) -> str | None:
    value = obj.get(key)
    if not _is_nonempty_str(value):
        errors.append(ValidationIssue(path, f"'{key}' must be a non-empty string"))
        return None
    return value.strip()


def _require_int(
    obj: dict[str, Any],
    key: str,
    path: str,
    errors: list[ValidationIssue],
    *,
    minimum: int,
    maximum: int | None = None,
) -> int | None:
    value = obj.get(key)
    in_range = _is_int(value) and value >= minimum
    if in_range and maximum is not None:
        in_range = value <= maximum
    if not in_range:
        if maximum is None:
            expectation = f"an integer >= {minimum}"
        else:
            expectation = f"an integer between {minimum} and {maximum}"
        errors.append(ValidationIssue(path, f"'{key}' must be {expectation}"))
        return None
    return value


def _require_str_list(
    obj: dict[str, Any],
    key: str,
    path: str,
    errors: list[ValidationIssue],
) -> tuple[str, ...] | None:
    value = obj.get(key)
    if not isinstance(value, list) or not value:
        errors.append(
            ValidationIssue(path, f"'{key}' must be a non-empty list of strings")
        )
        return None
    result: list[str] = []
    valid = True
    for index, item in enumerate(value):
        if not _is_nonempty_str(item):
            errors.append(
                ValidationIssue(
                    f"{path}.{key}[{index}]", "must be a non-empty string"
                )
            )
            valid = False
        else:
            result.append(item.strip())
    return tuple(result) if valid else None


def _read_json(
    path: Path,
    display_path: str,
    errors: list[ValidationIssue],
) -> dict[str, Any] | None:
    if not path.is_file():
        errors.append(ValidationIssue(display_path, "file not found"))
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        errors.append(ValidationIssue(display_path, f"could not read file: {exc}"))
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        errors.append(
            ValidationIssue(
                display_path,
                f"invalid JSON: {exc.msg} (line {exc.lineno}, column {exc.colno})",
            )
        )
        return None
    if not isinstance(data, dict):
        errors.append(
            ValidationIssue(display_path, "top-level value must be a JSON object")
        )
        return None
    return data


def _resolve_relative(
    root: Path,
    relative: str,
    path: str,
    errors: list[ValidationIssue],
) -> Path | None:
    """Resolve a POSIX-style path and ensure it stays inside the content root."""
    if "\\" in relative or "\x00" in relative:
        errors.append(
            ValidationIssue(
                path, "path must use forward slashes and stay inside content/"
            )
        )
        return None
    relative_path = PurePosixPath(relative)
    if relative_path.is_absolute() or ".." in relative_path.parts:
        errors.append(
            ValidationIssue(path, "path must be relative and stay inside content/")
        )
        return None
    resolved = (root / Path(*relative_path.parts)).resolve()
    if not resolved.is_relative_to(root):
        errors.append(ValidationIssue(path, "path must stay inside content/"))
        return None
    return resolved


def _validate_markdown_ref(
    root: Path,
    relative: str,
    path: str,
    errors: list[ValidationIssue],
    *,
    must_exist: bool,
) -> str | None:
    if PurePosixPath(relative).suffix.lower() != ".md":
        errors.append(ValidationIssue(path, "must reference a .md file"))
        return None
    full_path = _resolve_relative(root, relative, path, errors)
    if full_path is None:
        return None
    if not must_exist:
        return relative
    if not full_path.is_file():
        errors.append(ValidationIssue(path, f"file not found: {relative}"))
        return None
    try:
        text = full_path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        errors.append(ValidationIssue(path, f"could not read file: {exc}"))
        return None
    if not text.strip():
        errors.append(ValidationIssue(path, f"file is empty: {relative}"))
        return None
    return relative


def _parse_project(
    raw: Any,
    index: int,
    root: Path,
    errors: list[ValidationIssue],
) -> Project | None:
    path = f"programme.json:projects[{index}]"
    if not isinstance(raw, dict):
        errors.append(ValidationIssue(path, "must be an object"))
        return None

    before = len(errors)
    _unknown_fields(raw, PROJECT_FIELDS, path, errors)
    project_id = _require_str(raw, "id", path, errors)
    title = _require_str(raw, "title", path, errors)
    description = _require_str(raw, "description", path, errors)
    technologies = _require_str_list(raw, "technologies", path, errors)
    difficulty = _require_str(raw, "difficulty", path, errors)
    learning_outcomes = _require_str_list(raw, "learning_outcomes", path, errors)
    deliverables = _require_str_list(raw, "deliverables", path, errors)

    brief_rel = _require_str(raw, "brief_file", path, errors)
    brief_file: str | None = None
    if brief_rel is not None:
        brief_file = _validate_markdown_ref(
            root,
            brief_rel,
            f"{path}.brief_file",
            errors,
            must_exist=True,
        )

    raw_milestones = raw.get("milestones")
    milestones: list[ProjectMilestone] = []
    if not isinstance(raw_milestones, list) or not raw_milestones:
        errors.append(
            ValidationIssue(path, "'milestones' must be a non-empty list")
        )
    else:
        seen_milestones: set[str] = set()
        for milestone_index, raw_milestone in enumerate(raw_milestones):
            milestone_path = f"{path}.milestones[{milestone_index}]"
            if not isinstance(raw_milestone, dict):
                errors.append(ValidationIssue(milestone_path, "must be an object"))
                continue
            _unknown_fields(raw_milestone, MILESTONE_FIELDS, milestone_path, errors)
            milestone_id = _require_str(raw_milestone, "id", milestone_path, errors)
            milestone_title = _require_str(
                raw_milestone, "title", milestone_path, errors
            )
            if milestone_id is not None:
                if milestone_id in seen_milestones:
                    errors.append(
                        ValidationIssue(
                            milestone_path,
                            f"duplicate milestone id '{milestone_id}'",
                        )
                    )
                else:
                    seen_milestones.add(milestone_id)
            if milestone_id is not None and milestone_title is not None:
                milestones.append(
                    ProjectMilestone(id=milestone_id, title=milestone_title)
                )

    if len(errors) != before:
        return None
    assert project_id is not None
    assert title is not None
    assert description is not None
    assert technologies is not None
    assert difficulty is not None
    assert learning_outcomes is not None
    assert deliverables is not None
    assert brief_file is not None
    return Project(
        id=project_id,
        title=title,
        description=description,
        technologies=technologies,
        difficulty=difficulty,
        learning_outcomes=learning_outcomes,
        deliverables=deliverables,
        brief_file=brief_file,
        milestones=tuple(milestones),
    )


def _parse_projects(
    raw_projects: Any,
    root: Path,
    errors: list[ValidationIssue],
) -> dict[str, Project]:
    if not isinstance(raw_projects, list):
        errors.append(ValidationIssue("programme.json", "'projects' must be a list"))
        return {}
    projects: dict[str, Project] = {}
    for index, raw_project in enumerate(raw_projects):
        project = _parse_project(raw_project, index, root, errors)
        if project is None:
            continue
        if project.id in projects:
            errors.append(
                ValidationIssue(
                    f"programme.json:projects[{index}].id",
                    f"duplicate project id '{project.id}'",
                )
            )
            continue
        projects[project.id] = project
    return projects


def _parse_question(
    raw: Any,
    path: str,
    errors: list[ValidationIssue],
) -> Question | None:
    if not isinstance(raw, dict):
        errors.append(ValidationIssue(path, "must be an object"))
        return None

    before = len(errors)
    _unknown_fields(raw, QUESTION_FIELDS, path, errors)
    question_id = _require_str(raw, "id", path, errors)

    question_type = raw.get("type")
    if not isinstance(question_type, str) or question_type not in QUESTION_TYPES:
        errors.append(
            ValidationIssue(
                path, f"'type' must be one of: {', '.join(sorted(QUESTION_TYPES))}"
            )
        )
        question_type = None

    prompt = _require_str(raw, "prompt", path, errors)
    points = _require_int(raw, "points", path, errors, minimum=1)
    explanation = _require_str(raw, "explanation", path, errors)

    options: list[Option] = []
    answer: str | tuple[str, ...] | bool | None = None
    accepted_answers: tuple[str, ...] = ()

    if question_type in {"single_choice", "multi_choice"}:
        if "accepted_answers" in raw:
            errors.append(
                ValidationIssue(
                    path, "'accepted_answers' is only valid for short_answer questions"
                )
            )
        raw_options = raw.get("options")
        if not isinstance(raw_options, list) or len(raw_options) < 2:
            errors.append(
                ValidationIssue(
                    path, "'options' must be a list of at least two options"
                )
            )
        else:
            option_ids: set[str] = set()
            for option_index, raw_option in enumerate(raw_options):
                option_path = f"{path}.options[{option_index}]"
                if not isinstance(raw_option, dict):
                    errors.append(ValidationIssue(option_path, "must be an object"))
                    continue
                _unknown_fields(raw_option, OPTION_FIELDS, option_path, errors)
                option_id = _require_str(raw_option, "id", option_path, errors)
                option_text = _require_str(raw_option, "text", option_path, errors)
                if option_id is not None:
                    if option_id in option_ids:
                        errors.append(
                            ValidationIssue(
                                option_path, f"duplicate option id '{option_id}'"
                            )
                        )
                    else:
                        option_ids.add(option_id)
                if option_id is not None and option_text is not None:
                    options.append(Option(id=option_id, text=option_text))

        known_option_ids = {option.id for option in options}
        if question_type == "single_choice":
            raw_answer = raw.get("answer")
            if not _is_nonempty_str(raw_answer):
                errors.append(
                    ValidationIssue(
                        path, "'answer' must be the id of the correct option"
                    )
                )
            elif raw_answer.strip() not in known_option_ids:
                errors.append(
                    ValidationIssue(
                        path, "'answer' must match one of the option ids"
                    )
                )
            else:
                answer = raw_answer.strip()
        else:
            raw_answer = raw.get("answer")
            if not isinstance(raw_answer, list) or not raw_answer:
                errors.append(
                    ValidationIssue(
                        path, "'answer' must be a non-empty list of option ids"
                    )
                )
            else:
                normalized_answers: list[str] = []
                valid_answers = True
                for answer_index, item in enumerate(raw_answer):
                    if not _is_nonempty_str(item):
                        errors.append(
                            ValidationIssue(
                                f"{path}.answer[{answer_index}]",
                                "must be a non-empty string",
                            )
                        )
                        valid_answers = False
                    else:
                        normalized_answers.append(item.strip())
                if len(set(normalized_answers)) != len(normalized_answers):
                    errors.append(
                        ValidationIssue(
                            path, "'answer' must not contain duplicate option ids"
                        )
                    )
                    valid_answers = False
                if any(
                    item not in known_option_ids for item in normalized_answers
                ):
                    errors.append(
                        ValidationIssue(
                            path, "'answer' must only contain ids from 'options'"
                        )
                    )
                    valid_answers = False
                if valid_answers:
                    answer = tuple(normalized_answers)

    elif question_type == "true_false":
        if "options" in raw:
            errors.append(
                ValidationIssue(
                    path, "'options' is not valid for true_false questions"
                )
            )
        if "accepted_answers" in raw:
            errors.append(
                ValidationIssue(
                    path,
                    "'accepted_answers' is only valid for short_answer questions",
                )
            )
        raw_answer = raw.get("answer")
        if not isinstance(raw_answer, bool):
            errors.append(
                ValidationIssue(path, "'answer' must be true or false")
            )
        else:
            answer = raw_answer

    elif question_type == "short_answer":
        if "options" in raw:
            errors.append(
                ValidationIssue(
                    path, "'options' is not valid for short_answer questions"
                )
            )
        if "answer" in raw:
            errors.append(
                ValidationIssue(
                    path,
                    "'answer' is not valid for short_answer questions; "
                    "use 'accepted_answers'",
                )
            )
        raw_accepted = raw.get("accepted_answers")
        if not isinstance(raw_accepted, list) or not raw_accepted:
            errors.append(
                ValidationIssue(
                    path, "'accepted_answers' must be a non-empty list of strings"
                )
            )
        else:
            normalized_accepted: list[str] = []
            valid_accepted = True
            for accepted_index, item in enumerate(raw_accepted):
                if not _is_nonempty_str(item):
                    errors.append(
                        ValidationIssue(
                            f"{path}.accepted_answers[{accepted_index}]",
                            "must be a non-empty string",
                        )
                    )
                    valid_accepted = False
                else:
                    normalized_accepted.append(item.strip())
            if valid_accepted:
                accepted_answers = tuple(normalized_accepted)

    if len(errors) != before:
        return None
    assert question_id is not None
    assert question_type is not None
    assert prompt is not None
    assert points is not None
    assert explanation is not None
    return Question(
        id=question_id,
        type=question_type,
        prompt=prompt,
        points=points,
        explanation=explanation,
        options=tuple(options),
        answer=answer,
        accepted_answers=accepted_answers,
    )


def _parse_quiz(
    raw: dict[str, Any],
    path: str,
    errors: list[ValidationIssue],
) -> Quiz | None:
    before = len(errors)
    _unknown_fields(raw, QUIZ_FIELDS, path, errors)
    quiz_id = _require_str(raw, "id", path, errors)
    title = _require_str(raw, "title", path, errors)
    pass_percentage = _require_int(
        raw, "pass_percentage", path, errors, minimum=1, maximum=100
    )

    raw_questions = raw.get("questions")
    questions: list[Question] = []
    if not isinstance(raw_questions, list) or not raw_questions:
        errors.append(ValidationIssue(path, "'questions' must be a non-empty list"))
    else:
        seen_question_ids: set[str] = set()
        for index, raw_question in enumerate(raw_questions):
            question_path = f"{path}.questions[{index}]"
            question = _parse_question(raw_question, question_path, errors)
            if question is None:
                continue
            if question.id in seen_question_ids:
                errors.append(
                    ValidationIssue(
                        f"{question_path}.id",
                        f"duplicate question id '{question.id}'",
                    )
                )
                continue
            seen_question_ids.add(question.id)
            questions.append(question)

    if len(errors) != before:
        return None
    assert quiz_id is not None
    assert title is not None
    assert pass_percentage is not None
    return Quiz(
        id=quiz_id,
        title=title,
        pass_percentage=pass_percentage,
        questions=tuple(questions),
    )


def _parse_activity(
    raw: Any,
    path: str,
    week_number: int,
    day_number: int,
    week_status: str,
    root: Path,
    projects: dict[str, Project],
    errors: list[ValidationIssue],
) -> Activity | None:
    if not isinstance(raw, dict):
        errors.append(ValidationIssue(path, "must be an object"))
        return None

    before = len(errors)
    _unknown_fields(raw, ACTIVITY_FIELDS, path, errors)
    activity_id = _require_str(raw, "id", path, errors)

    activity_type = raw.get("type")
    if not isinstance(activity_type, str) or activity_type not in ACTIVITY_TYPES:
        errors.append(
            ValidationIssue(
                path, f"'type' must be one of: {', '.join(sorted(ACTIVITY_TYPES))}"
            )
        )
        activity_type = None

    title = _require_str(raw, "title", path, errors)
    minutes = _require_int(raw, "minutes", path, errors, minimum=1)

    file_rel: str | None = None
    quiz_obj: Quiz | None = None
    project_id: str | None = None
    milestone_id: str | None = None
    must_exist = week_status == "ready"

    if activity_type in MARKDOWN_ACTIVITY_TYPES:
        if "quiz" in raw:
            errors.append(
                ValidationIssue(
                    path, f"'quiz' is not valid for activity type '{activity_type}'"
                )
            )
        if activity_type == "project_milestone":
            project_id = _require_str(raw, "project_id", path, errors)
            milestone_id = _require_str(raw, "milestone_id", path, errors)
            if project_id is not None:
                project = projects.get(project_id)
                if project is None:
                    errors.append(
                        ValidationIssue(path, f"unknown project_id '{project_id}'")
                    )
                elif milestone_id is not None and not any(
                    milestone.id == milestone_id for milestone in project.milestones
                ):
                    errors.append(
                        ValidationIssue(
                            path,
                            f"unknown milestone_id '{milestone_id}' "
                            f"for project '{project_id}'",
                        )
                    )
        elif "project_id" in raw or "milestone_id" in raw:
            errors.append(
                ValidationIssue(
                    path,
                    "'project_id' and 'milestone_id' are only valid for "
                    "project_milestone activities",
                )
            )

        if "file" in raw:
            raw_file = raw.get("file")
            if not _is_nonempty_str(raw_file):
                errors.append(
                    ValidationIssue(path, "'file' must be a non-empty relative path")
                )
            else:
                file_rel = _validate_markdown_ref(
                    root,
                    raw_file.strip(),
                    f"{path}.file",
                    errors,
                    must_exist=must_exist,
                )
        elif must_exist:
            errors.append(
                ValidationIssue(
                    path, "'file' is required for activities in a ready week"
                )
            )

    elif activity_type == "quiz":
        if "file" in raw:
            errors.append(
                ValidationIssue(
                    path, "'file' is not valid for quiz activities; use 'quiz'"
                )
            )
        if "project_id" in raw or "milestone_id" in raw:
            errors.append(
                ValidationIssue(
                    path,
                    "'project_id' and 'milestone_id' are only valid for "
                    "project_milestone activities",
                )
            )

        if "quiz" in raw:
            raw_quiz = raw.get("quiz")
            if not _is_nonempty_str(raw_quiz):
                errors.append(
                    ValidationIssue(path, "'quiz' must be a non-empty relative path")
                )
            else:
                quiz_rel = raw_quiz.strip()
                quiz_path = _resolve_relative(
                    root, quiz_rel, f"{path}.quiz", errors
                )
                if quiz_path is not None:
                    if quiz_path.suffix.lower() != ".json":
                        errors.append(
                            ValidationIssue(
                                f"{path}.quiz", "must reference a .json file"
                            )
                        )
                    elif must_exist:
                        raw_quiz_data = _read_json(quiz_path, quiz_rel, errors)
                        if raw_quiz_data is not None:
                            quiz_obj = _parse_quiz(raw_quiz_data, quiz_rel, errors)
        elif must_exist:
            errors.append(
                ValidationIssue(
                    path, "'quiz' is required for quiz activities in a ready week"
                )
            )

    if len(errors) != before:
        return None
    assert activity_id is not None
    assert activity_type is not None
    assert title is not None
    assert minutes is not None
    return Activity(
        id=activity_id,
        type=activity_type,
        title=title,
        minutes=minutes,
        week=week_number,
        day=day_number,
        file=file_rel,
        quiz=quiz_obj,
        project_id=project_id,
        milestone_id=milestone_id,
    )


def _parse_day(
    raw: Any,
    path: str,
    week_number: int,
    expected_day: int,
    week_status: str,
    root: Path,
    projects: dict[str, Project],
    errors: list[ValidationIssue],
    warnings: list[ValidationIssue],
) -> Day | None:
    if not isinstance(raw, dict):
        errors.append(ValidationIssue(path, "must be an object"))
        return None

    before = len(errors)
    _unknown_fields(raw, DAY_FIELDS, path, errors)
    day_number = _require_int(raw, "day", path, errors, minimum=1)
    if day_number is not None and day_number != expected_day:
        errors.append(
            ValidationIssue(
                path, f"'day' must be {expected_day} (found {day_number})"
            )
        )
    title = _require_str(raw, "title", path, errors)
    goal = _require_str(raw, "goal", path, errors)

    raw_activities = raw.get("activities")
    activities: list[Activity] = []
    if not isinstance(raw_activities, list) or not raw_activities:
        errors.append(
            ValidationIssue(path, "'activities' must be a non-empty list")
        )
    else:
        for index, raw_activity in enumerate(raw_activities):
            activity = _parse_activity(
                raw_activity,
                f"{path}.activities[{index}]",
                week_number,
                expected_day,
                week_status,
                root,
                projects,
                errors,
            )
            if activity is not None:
                activities.append(activity)

    if len(errors) == before:
        planned_minutes = sum(activity.minutes for activity in activities)
        if planned_minutes != DAILY_MINUTES:
            warnings.append(
                ValidationIssue(
                    path,
                    f"Day {expected_day} plans {planned_minutes} minutes; "
                    f"target is {DAILY_MINUTES}.",
                )
            )

    if len(errors) != before:
        return None
    assert day_number is not None
    assert title is not None
    assert goal is not None
    return Day(
        day=expected_day,
        title=title,
        goal=goal,
        activities=tuple(activities),
    )


def _parse_week(
    raw: dict[str, Any],
    path: str,
    expected_week: int,
    root: Path,
    projects: dict[str, Project],
    errors: list[ValidationIssue],
    warnings: list[ValidationIssue],
) -> Week | None:
    before = len(errors)
    _unknown_fields(raw, WEEK_FIELDS, path, errors)
    week_number = _require_int(raw, "week", path, errors, minimum=1)
    if week_number is not None and week_number != expected_week:
        errors.append(
            ValidationIssue(
                path, f"'week' must be {expected_week} (found {week_number})"
            )
        )
    title = _require_str(raw, "title", path, errors)
    theme = _require_str(raw, "theme", path, errors)
    objectives = _require_str_list(raw, "objectives", path, errors)

    status = raw.get("status")
    if not isinstance(status, str) or status not in WEEK_STATUSES:
        errors.append(
            ValidationIssue(
                path, f"'status' must be one of: {', '.join(sorted(WEEK_STATUSES))}"
            )
        )
        status = None

    raw_days = raw.get("days")
    days: list[Day] = []
    if not isinstance(raw_days, list) or len(raw_days) != DAYS_PER_WEEK:
        errors.append(
            ValidationIssue(
                path, f"'days' must be a list of exactly {DAYS_PER_WEEK} days"
            )
        )
    else:
        for index, raw_day in enumerate(raw_days):
            expected_day = (expected_week - 1) * DAYS_PER_WEEK + index + 1
            day = _parse_day(
                raw_day,
                f"{path}.days[{index}]",
                expected_week,
                expected_day,
                status or "outline",
                root,
                projects,
                errors,
                warnings,
            )
            if day is not None:
                days.append(day)

    if len(errors) != before:
        return None
    assert week_number is not None
    assert title is not None
    assert theme is not None
    assert objectives is not None
    assert status is not None
    return Week(
        week=expected_week,
        title=title,
        theme=theme,
        objectives=objectives,
        status=status,
        days=tuple(days),
    )


def _check_global_rules(
    weeks: list[Week],
    projects: dict[str, Project],
    errors: list[ValidationIssue],
) -> None:
    seen_activity_weeks: dict[str, int] = {}
    seen_quiz_ids: dict[str, str] = {}
    scheduled_milestones: dict[tuple[str, str], list[str]] = {}

    for week in weeks:
        for day in week.days:
            for activity in day.activities:
                if activity.id in seen_activity_weeks:
                    errors.append(
                        ValidationIssue(
                            f"activity:{activity.id}",
                            "duplicate activity id (also used in "
                            f"week {seen_activity_weeks[activity.id]})",
                        )
                    )
                else:
                    seen_activity_weeks[activity.id] = week.week

                if activity.quiz is not None:
                    if activity.quiz.id in seen_quiz_ids:
                        errors.append(
                            ValidationIssue(
                                f"quiz:{activity.quiz.id}",
                                f"duplicate quiz id '{activity.quiz.id}' "
                                "(also used by activity "
                                f"'{seen_quiz_ids[activity.quiz.id]}')",
                            )
                        )
                    else:
                        seen_quiz_ids[activity.quiz.id] = activity.id

                if activity.type == "project_milestone":
                    assert activity.project_id is not None
                    assert activity.milestone_id is not None
                    key = (activity.project_id, activity.milestone_id)
                    scheduled_milestones.setdefault(key, []).append(activity.id)

    for project in projects.values():
        for milestone in project.milestones:
            activity_ids = scheduled_milestones.get((project.id, milestone.id), [])
            milestone_key = f"{project.id}.{milestone.id}"
            if not activity_ids:
                errors.append(
                    ValidationIssue(
                        "programme.json:projects",
                        f"milestone '{milestone_key}' is not scheduled in any week",
                    )
                )
            elif len(activity_ids) > 1:
                errors.append(
                    ValidationIssue(
                        "programme.json:projects",
                        f"milestone '{milestone_key}' is scheduled more than once "
                        f"({', '.join(activity_ids)})",
                    )
                )


GENERAL_PROGRAMME_FIELDS = frozenset(
    {
        "id",
        "title",
        "description",
        "format",
        "schema_version",
        "manifest_version",
        "layout",
        "total_weeks",
        "total_days",
        "days_per_week",
        "daily_minutes",
        "default_week_status",
        "weeks",
        "days",
        "projects",
    }
)
GENERAL_WEEK_FIELDS = frozenset(
    {"week", "title", "theme", "objectives", "status", "days"}
)
GENERAL_DAY_FIELDS = frozenset({"day", "title", "goal", "activities"})


def _is_general_manifest(raw: dict[str, Any]) -> bool:
    """Return True when a manifest opts into the flexible programme format.

    Legacy GSoC packs keep their strict 12-week / 7-day / 90-minute validator.
    New packs can opt in with ``format: "academy-programme"``,
    ``schema_version: 2`` or a similar marker, or by using flat ``days`` or
    inline week objects.  A manifest that looks like a legacy pack is always
    validated by the legacy rules, even when malformed.
    """
    programme_id = raw.get("id")
    if isinstance(programme_id, str) and programme_id.strip() == "gsoc-academy":
        return False
    marker = raw.get(
        "format",
        raw.get("schema_version", raw.get("manifest_version", raw.get("layout"))),
    )
    if marker is not None:
        return str(marker).strip().lower() not in {
            "legacy",
            "v1",
            "1",
            "gsoc-academy",
            "academy-legacy",
        }
    # Without an explicit marker, the built-in GSoC id always uses the strict
    # legacy validator so malformed legacy packs keep their original errors.
    # Any other id opts into the flexible local-programme format.
    if (
        isinstance(programme_id, str)
        and programme_id.strip()
        and programme_id.strip() != "gsoc-academy"
    ):
        return True
    if "days" in raw and "weeks" not in raw:
        return True
    raw_weeks = raw.get("weeks")
    if isinstance(raw_weeks, list) and any(
        isinstance(entry, dict) for entry in raw_weeks
    ):
        return True
    return False


def _validate_legacy_programme(
    root: Path,
    raw_programme: dict[str, Any],
    errors: list[ValidationIssue],
    warnings: list[ValidationIssue],
) -> ValidationResult:
    _unknown_fields(raw_programme, PROGRAMME_FIELDS, "programme.json", errors)
    programme_id = _require_str(raw_programme, "id", "programme.json", errors)
    title = _require_str(raw_programme, "title", "programme.json", errors)
    description = _require_str(
        raw_programme, "description", "programme.json", errors
    )
    total_weeks = _require_int(
        raw_programme, "total_weeks", "programme.json", errors, minimum=1
    )
    days_per_week = _require_int(
        raw_programme, "days_per_week", "programme.json", errors, minimum=1
    )
    daily_minutes = _require_int(
        raw_programme, "daily_minutes", "programme.json", errors, minimum=1
    )

    if total_weeks is not None and total_weeks != TOTAL_WEEKS:
        errors.append(
            ValidationIssue(
                "programme.json", f"'total_weeks' must equal {TOTAL_WEEKS}"
            )
        )
    if days_per_week is not None and days_per_week != DAYS_PER_WEEK:
        errors.append(
            ValidationIssue(
                "programme.json", f"'days_per_week' must equal {DAYS_PER_WEEK}"
            )
        )
    if daily_minutes is not None and daily_minutes != DAILY_MINUTES:
        errors.append(
            ValidationIssue(
                "programme.json", f"'daily_minutes' must equal {DAILY_MINUTES}"
            )
        )

    projects = _parse_projects(raw_programme.get("projects"), root, errors)

    raw_weeks = raw_programme.get("weeks")
    if not isinstance(raw_weeks, list) or len(raw_weeks) != TOTAL_WEEKS:
        errors.append(
            ValidationIssue(
                "programme.json",
                f"'weeks' must be a list of exactly {TOTAL_WEEKS} week file paths",
            )
        )
    weeks_entries: list[Any] = raw_weeks if isinstance(raw_weeks, list) else []

    weeks: list[Week] = []
    seen_week_paths: set[str] = set()
    for index, entry in enumerate(weeks_entries):
        entry_path = f"programme.json:weeks[{index}]"
        if not _is_nonempty_str(entry):
            errors.append(
                ValidationIssue(entry_path, "must be a non-empty relative path")
            )
            continue
        relative_path = entry.strip()
        if relative_path in seen_week_paths:
            errors.append(
                ValidationIssue(
                    entry_path, f"duplicate week path '{relative_path}'"
                )
            )
            continue
        seen_week_paths.add(relative_path)

        week_file = _resolve_relative(root, relative_path, entry_path, errors)
        if week_file is None:
            continue
        raw_week = _read_json(week_file, relative_path, errors)
        if raw_week is None:
            continue
        week = _parse_week(
            raw_week,
            relative_path,
            index + 1,
            root,
            projects,
            errors,
            warnings,
        )
        if week is not None:
            weeks.append(week)

    if not errors:
        _check_global_rules(weeks, projects, errors)
    if not errors and len(weeks) != TOTAL_WEEKS:
        errors.append(
            ValidationIssue(
                "programme.json",
                f"expected {TOTAL_WEEKS} valid weeks, loaded {len(weeks)}",
            )
        )

    if errors:
        return ValidationResult(None, tuple(errors), tuple(warnings))

    assert programme_id is not None
    assert title is not None
    assert description is not None
    assert total_weeks is not None
    assert days_per_week is not None
    assert daily_minutes is not None
    programme = Programme(
        id=programme_id,
        title=title,
        description=description,
        total_weeks=total_weeks,
        days_per_week=days_per_week,
        daily_minutes=daily_minutes,
        weeks=tuple(weeks),
        projects=tuple(projects.values()),
    )
    return ValidationResult(programme, (), tuple(warnings))


def _optional_str(
    obj: dict[str, Any],
    key: str,
    path: str,
    errors: list[ValidationIssue],
    *,
    default: str = "",
) -> str:
    if key not in obj:
        return default
    value = obj.get(key)
    if not isinstance(value, str):
        errors.append(ValidationIssue(path, f"'{key}' must be a string"))
        return default
    return value.strip()


def _optional_str_list(
    obj: dict[str, Any],
    key: str,
    path: str,
    errors: list[ValidationIssue],
) -> tuple[str, ...]:
    if key not in obj:
        return ()
    value = obj.get(key)
    if not isinstance(value, list):
        errors.append(
            ValidationIssue(path, f"'{key}' must be a list of strings")
        )
        return ()
    result: list[str] = []
    for index, item in enumerate(value):
        if not _is_nonempty_str(item):
            errors.append(
                ValidationIssue(
                    f"{path}.{key}[{index}]", "must be a non-empty string"
                )
            )
            continue
        result.append(item.strip())
    return tuple(result)


def _parse_general_day(
    raw: Any,
    path: str,
    week_number: int,
    expected_day: int,
    week_status: str,
    root: Path,
    projects: dict[str, Project],
    daily_minutes: int,
    errors: list[ValidationIssue],
    warnings: list[ValidationIssue],
) -> Day | None:
    if not isinstance(raw, dict):
        errors.append(ValidationIssue(path, "must be an object"))
        return None

    before = len(errors)
    _unknown_fields(raw, GENERAL_DAY_FIELDS, path, errors)
    day_number = expected_day
    if "day" in raw:
        raw_day = _require_int(raw, "day", path, errors, minimum=1)
        if raw_day is not None and raw_day != expected_day:
            errors.append(
                ValidationIssue(
                    path, f"'day' must be {expected_day} (found {raw_day})"
                )
            )
    title = _require_str(raw, "title", path, errors)
    goal = _optional_str(raw, "goal", path, errors)

    raw_activities = raw.get("activities")
    activities: list[Activity] = []
    if not isinstance(raw_activities, list) or not raw_activities:
        errors.append(
            ValidationIssue(path, "'activities' must be a non-empty list")
        )
    else:
        for index, raw_activity in enumerate(raw_activities):
            activity = _parse_activity(
                raw_activity,
                f"{path}.activities[{index}]",
                week_number,
                expected_day,
                week_status,
                root,
                projects,
                errors,
            )
            if activity is not None:
                activities.append(activity)

    if len(errors) == before:
        planned_minutes = sum(activity.minutes for activity in activities)
        if planned_minutes != daily_minutes:
            warnings.append(
                ValidationIssue(
                    path,
                    f"Day {expected_day} plans {planned_minutes} minutes; "
                    f"target is {daily_minutes}.",
                )
            )

    if len(errors) != before:
        return None
    assert title is not None
    return Day(
        day=day_number,
        title=title,
        goal=goal,
        activities=tuple(activities),
    )


def _parse_general_week(
    raw: dict[str, Any],
    path: str,
    expected_week: int,
    first_day_number: int,
    root: Path,
    projects: dict[str, Project],
    daily_minutes: int,
    errors: list[ValidationIssue],
    warnings: list[ValidationIssue],
    *,
    default_status: str,
) -> tuple[Week | None, int]:
    before = len(errors)
    if not isinstance(raw, dict):
        errors.append(ValidationIssue(path, "must be an object"))
        return None, first_day_number
    _unknown_fields(raw, GENERAL_WEEK_FIELDS, path, errors)
    week_number = expected_week
    if "week" in raw:
        raw_week = _require_int(raw, "week", path, errors, minimum=1)
        if raw_week is not None and raw_week != expected_week:
            errors.append(
                ValidationIssue(
                    path, f"'week' must be {expected_week} (found {raw_week})"
                )
            )
    title = _require_str(raw, "title", path, errors)
    theme = _optional_str(raw, "theme", path, errors)
    objectives = _optional_str_list(raw, "objectives", path, errors)

    status = raw.get("status", default_status)
    if not isinstance(status, str) or status not in WEEK_STATUSES:
        errors.append(
            ValidationIssue(
                path, f"'status' must be one of: {', '.join(sorted(WEEK_STATUSES))}"
            )
        )
        status = None

    raw_days = raw.get("days")
    days: list[Day] = []
    next_day = first_day_number
    if not isinstance(raw_days, list) or not raw_days:
        errors.append(
            ValidationIssue(path, "'days' must be a non-empty list")
        )
    else:
        for index, raw_day in enumerate(raw_days):
            expected_day = first_day_number + index
            day = _parse_general_day(
                raw_day,
                f"{path}.days[{index}]",
                expected_week,
                expected_day,
                status or "outline",
                root,
                projects,
                daily_minutes,
                errors,
                warnings,
            )
            next_day = expected_day + 1
            if day is not None:
                days.append(day)

    if len(errors) != before:
        return None, next_day
    assert title is not None
    assert theme is not None
    assert status is not None
    return (
        Week(
            week=week_number,
            title=title,
            theme=theme,
            objectives=objectives,
            status=status,
            days=tuple(days),
        ),
        next_day,
    )


def _validate_general_programme(
    root: Path,
    raw_programme: dict[str, Any],
    errors: list[ValidationIssue],
    warnings: list[ValidationIssue],
) -> ValidationResult:
    _unknown_fields(raw_programme, GENERAL_PROGRAMME_FIELDS, "programme.json", errors)
    programme_id = _require_str(raw_programme, "id", "programme.json", errors)
    title = _require_str(raw_programme, "title", "programme.json", errors)
    description = _optional_str(raw_programme, "description", "programme.json", errors)

    days_per_week = (
        _require_int(
            raw_programme,
            "days_per_week",
            "programme.json",
            errors,
            minimum=1,
        )
        if "days_per_week" in raw_programme
        else 7
    )
    daily_minutes = (
        _require_int(
            raw_programme,
            "daily_minutes",
            "programme.json",
            errors,
            minimum=1,
        )
        if "daily_minutes" in raw_programme
        else DAILY_MINUTES
    )
    declared_total_weeks = (
        _require_int(
            raw_programme,
            "total_weeks",
            "programme.json",
            errors,
            minimum=1,
        )
        if "total_weeks" in raw_programme
        else None
    )
    declared_total_days = (
        _require_int(
            raw_programme,
            "total_days",
            "programme.json",
            errors,
            minimum=1,
        )
        if "total_days" in raw_programme
        else None
    )
    default_status = raw_programme.get("default_week_status", "ready")
    if default_status not in WEEK_STATUSES:
        errors.append(
            ValidationIssue(
                "programme.json",
                "default_week_status must be one of: outline, ready",
            )
        )
        default_status = "ready"

    projects = _parse_projects(raw_programme.get("projects", []), root, errors)

    weeks: list[Week] = []
    if "weeks" in raw_programme and "days" in raw_programme:
        errors.append(
            ValidationIssue(
                "programme.json", "'weeks' and 'days' cannot both be provided"
            )
        )
    elif "days" in raw_programme:
        raw_days = raw_programme.get("days")
        if not isinstance(raw_days, list) or not raw_days:
            errors.append(
                ValidationIssue("programme.json", "'days' must be a non-empty list")
            )
            raw_days = []
        grouped: dict[int, list[Day]] = {}
        day_counter = 0
        for index, raw_day in enumerate(raw_days):
            expected_day = index + 1
            synthetic_week = ((expected_day - 1) // days_per_week) + 1
            day = _parse_general_day(
                raw_day,
                f"programme.json:days[{index}]",
                synthetic_week,
                expected_day,
                default_status,
                root,
                projects,
                daily_minutes,
                errors,
                warnings,
            )
            if day is not None:
                grouped.setdefault(synthetic_week, []).append(day)
                day_counter += 1
        for week_number in sorted(grouped):
            weeks.append(
                Week(
                    week=week_number,
                    title=f"Week {week_number}",
                    theme="",
                    objectives=(),
                    status=default_status,
                    days=tuple(grouped[week_number]),
                )
            )
    elif "weeks" in raw_programme:
        raw_weeks = raw_programme.get("weeks")
        if not isinstance(raw_weeks, list) or not raw_weeks:
            errors.append(
                ValidationIssue(
                    "programme.json", "'weeks' must be a non-empty list"
                )
            )
            raw_weeks = []
        next_day = 1
        for index, entry in enumerate(raw_weeks):
            entry_path = f"programme.json:weeks[{index}]"
            if isinstance(entry, str):
                if not _is_nonempty_str(entry):
                    errors.append(
                        ValidationIssue(
                            entry_path, "must be a non-empty relative path"
                        )
                    )
                    continue
                relative_path = entry.strip()
                week_path = _resolve_relative(
                    root, relative_path, entry_path, errors
                )
                if week_path is None:
                    continue
                raw_week = _read_json(week_path, relative_path, errors)
                if raw_week is None:
                    continue
                week, next_day = _parse_general_week(
                    raw_week,
                    relative_path,
                    index + 1,
                    next_day,
                    root,
                    projects,
                    daily_minutes,
                    errors,
                    warnings,
                    default_status=default_status,
                )
            elif isinstance(entry, dict):
                week, next_day = _parse_general_week(
                    entry,
                    entry_path,
                    index + 1,
                    next_day,
                    root,
                    projects,
                    daily_minutes,
                    errors,
                    warnings,
                    default_status=default_status,
                )
            else:
                errors.append(
                    ValidationIssue(
                        entry_path,
                        "must be a relative path or an inline week object",
                    )
                )
                continue
            if week is not None:
                weeks.append(week)
    else:
        errors.append(
            ValidationIssue(
                "programme.json", "'weeks' or 'days' must be provided"
            )
        )

    if not errors:
        _check_global_rules(weeks, projects, errors)
    actual_days = sum(len(week.days) for week in weeks)
    if (
        declared_total_weeks is not None
        and not errors
        and len(weeks) != declared_total_weeks
    ):
        errors.append(
            ValidationIssue(
                "programme.json",
                f"expected {declared_total_weeks} valid weeks, loaded {len(weeks)}",
            )
        )
    if (
        declared_total_days is not None
        and not errors
        and actual_days != declared_total_days
    ):
        errors.append(
            ValidationIssue(
                "programme.json",
                f"expected {declared_total_days} valid days, loaded {actual_days}",
            )
        )

    if errors:
        return ValidationResult(None, tuple(errors), tuple(warnings))

    assert programme_id is not None
    assert title is not None
    programme = Programme(
        id=programme_id,
        title=title,
        description=description,
        total_weeks=declared_total_weeks if declared_total_weeks is not None else len(weeks),
        days_per_week=days_per_week,
        daily_minutes=daily_minutes,
        weeks=tuple(weeks),
        projects=tuple(projects.values()),
    )
    return ValidationResult(programme, (), tuple(warnings))


def validate_content(content_dir: str | Path) -> ValidationResult:
    """Validate a content pack and return the loaded programme on success."""
    errors: list[ValidationIssue] = []
    warnings: list[ValidationIssue] = []

    content_path = Path(content_dir)
    if not content_path.is_dir():
        errors.append(
            ValidationIssue(str(content_dir), "content directory not found")
        )
        return ValidationResult(None, tuple(errors), ())

    root = content_path.resolve()
    raw_programme = _read_json(root / "programme.json", "programme.json", errors)
    if raw_programme is None:
        return ValidationResult(None, tuple(errors), ())
    if _is_general_manifest(raw_programme):
        return _validate_general_programme(root, raw_programme, errors, warnings)
    return _validate_legacy_programme(root, raw_programme, errors, warnings)


def load_programme(content_dir: str | Path) -> Programme:
    """Load and return the programme, raising on validation errors."""
    result = validate_content(content_dir)
    if result.errors or result.programme is None:
        raise ContentValidationError(result.errors)
    return result.programme


def load_week_resources(
    content_dir: str | Path, week_number: int
) -> str | None:
    """Return a week's optional ``resources.md`` library, if present.

    The file is additive and is not referenced from ``week.json``, so existing
    content packs remain valid without one.  Missing, empty or unreadable files
    simply return ``None``.
    """
    if not _is_int(week_number) or week_number < 1 or week_number > TOTAL_WEEKS:
        return None
    root = Path(content_dir).resolve()
    path = (
        root / "weeks" / f"week-{week_number:02d}" / "resources.md"
    ).resolve()
    if not path.is_relative_to(root):
        return None
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError):
        return None
    return text if text.strip() else None
