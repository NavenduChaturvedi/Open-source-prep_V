from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from academy.content import (
    SCORING_VERSION,
    TOTAL_DAYS,
    TOTAL_WEEKS,
    ContentValidationError,
    load_programme,
    validate_content,
)
from academy.validate_content import main as validate_main


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def _programme_file(pack: Path) -> Path:
    return pack / "programme.json"


def _week_file(pack: Path, week_number: int = 1) -> Path:
    return pack / "weeks" / f"week-{week_number:02d}" / "week.json"


def _sample_quiz(quiz_id: str = "quiz-w01", *, single_answer: str = "b") -> dict:
    return {
        "id": quiz_id,
        "title": "Week 1 check",
        "pass_percentage": 70,
        "questions": [
            {
                "id": "q1",
                "type": "single_choice",
                "prompt": "Which command shows the working tree status?",
                "points": 2,
                "explanation": "git status reports the working tree and index.",
                "options": [
                    {"id": "a", "text": "git log"},
                    {"id": "b", "text": "git status"},
                ],
                "answer": single_answer,
            },
            {
                "id": "q2",
                "type": "multi_choice",
                "prompt": "Select the Git commands.",
                "points": 2,
                "explanation": "git add and git branch are Git commands.",
                "options": [
                    {"id": "a", "text": "git add"},
                    {"id": "b", "text": "not-a-command"},
                    {"id": "c", "text": "git branch"},
                ],
                "answer": ["a", "c"],
            },
            {
                "id": "q3",
                "type": "true_false",
                "prompt": "A commit records a snapshot.",
                "points": 1,
                "explanation": "A commit records a snapshot of tracked changes.",
                "answer": True,
            },
            {
                "id": "q4",
                "type": "short_answer",
                "prompt": "Type the command to show status.",
                "points": 1,
                "explanation": "git status is the command.",
                "accepted_answers": ["git status", "git  status"],
            },
        ],
    }


def _install_quiz_activity(
    pack: Path,
    week_number: int,
    quiz_relative: str,
    quiz_data: dict,
    *,
    day_index: int = 0,
) -> None:
    week_file = _week_file(pack, week_number)
    week = _read(week_file)
    day = week["days"][day_index]
    day["activities"] = [
        {
            "id": f"w{week_number:02d}-d{day['day']:02d}.quiz",
            "type": "quiz",
            "title": "Week quiz",
            "minutes": 90,
            "quiz": quiz_relative,
        }
    ]
    _write(week_file, week)

    quiz_path = pack / quiz_relative
    quiz_path.parent.mkdir(parents=True, exist_ok=True)
    _write(quiz_path, quiz_data)


def _add_project(
    pack: Path,
    *,
    schedule_milestones: tuple[str, ...] = ("m1", "m2"),
) -> None:
    programme = _read(_programme_file(pack))
    programme["projects"] = [
        {
            "id": "project-01",
            "title": "Developer Workflow Starter",
            "description": "Practise the basic Git and CLI workflow.",
            "technologies": ["Git", "CLI"],
            "difficulty": "Beginner",
            "learning_outcomes": ["Make a commit", "Inspect history"],
            "deliverables": ["A small repository with two commits"],
            "brief_file": "projects/project-01.md",
            "milestones": [
                {"id": "m1", "title": "Initialise and commit"},
                {"id": "m2", "title": "Inspect history"},
            ],
        }
    ]
    _write(_programme_file(pack), programme)

    brief_path = pack / "projects" / "project-01.md"
    brief_path.parent.mkdir(parents=True, exist_ok=True)
    brief_path.write_text("# Project 01\n\nBrief.\n", encoding="utf-8")

    week_file = _week_file(pack, 1)
    week = _read(week_file)
    for index, milestone_id in enumerate(schedule_milestones):
        day = week["days"][index]
        relative_file = f"weeks/week-01/project-01-{milestone_id}.md"
        (pack / relative_file).write_text(
            f"# Milestone {milestone_id}\n\nDo the work.\n", encoding="utf-8"
        )
        day["activities"] = [
            {
                "id": f"w01-d{day['day']:02d}.{milestone_id}",
                "type": "project_milestone",
                "title": f"Milestone {milestone_id}",
                "minutes": 90,
                "file": relative_file,
                "project_id": "project-01",
                "milestone_id": milestone_id,
            }
        ]
    _write(week_file, week)


def test_valid_pack_loads_all_weeks_and_days(content_pack: Path) -> None:
    result = validate_content(content_pack)

    assert result.ok
    assert result.errors == ()
    assert result.warnings == ()

    programme = result.programme
    assert programme is not None
    assert programme.id == "gsoc-academy"
    assert len(programme.weeks) == TOTAL_WEEKS == 12
    assert [week.week for week in programme.weeks] == list(range(1, 13))
    assert programme.weeks[0].status == "ready"
    assert programme.weeks[0].is_ready
    assert all(week.status == "outline" for week in programme.weeks[1:])

    days = [day for week in programme.weeks for day in week.days]
    assert len(days) == TOTAL_DAYS == 84
    assert [day.day for day in days] == list(range(1, 85))
    assert all(day.planned_minutes == 90 for day in days)
    assert programme.daily_minutes == 90

    activities = programme.activities
    assert len(activities) == 84
    assert activities[0].file == "weeks/week-01/w01-d01.md"
    assert activities[7].file is None  # Week 2 is outline.
    assert load_programme(content_pack) == programme


def test_ready_week_requires_content_file(content_pack: Path) -> None:
    week_file = _week_file(content_pack)
    week = _read(week_file)
    del week["days"][0]["activities"][0]["file"]
    _write(week_file, week)

    result = validate_content(content_pack)

    assert not result.ok
    assert result.programme is None
    assert any(
        "file" in issue.message and "required" in issue.message
        for issue in result.errors
    )
    with pytest.raises(ContentValidationError) as exc_info:
        load_programme(content_pack)
    assert exc_info.value.errors == result.errors


def test_missing_and_empty_markdown_files_are_errors(content_pack: Path) -> None:
    target = content_pack / "weeks" / "week-01" / "w01-d03.md"
    target.write_text("  \n", encoding="utf-8")

    result = validate_content(content_pack)
    assert not result.ok
    assert any("file is empty" in issue.message for issue in result.errors)

    target.unlink()
    result = validate_content(content_pack)
    assert not result.ok
    assert any("file not found" in issue.message for issue in result.errors)


@pytest.mark.parametrize(
    "bad_path",
    ["../outside.md", "..\\..\\outside.md", "/absolute.md"],
)
def test_content_paths_must_stay_inside_content(
    content_pack: Path, bad_path: str
) -> None:
    week_file = _week_file(content_pack)
    week = _read(week_file)
    week["days"][0]["activities"][0]["file"] = bad_path
    _write(week_file, week)

    result = validate_content(content_pack)

    assert not result.ok
    assert any("inside content" in issue.message for issue in result.errors)


def test_day_minutes_off_target_is_warning_not_error(content_pack: Path) -> None:
    week_file = _week_file(content_pack)
    week = _read(week_file)
    week["days"][0]["activities"][0]["minutes"] = 60
    _write(week_file, week)

    result = validate_content(content_pack)

    assert result.ok
    assert result.programme is not None
    assert result.programme.weeks[0].days[0].planned_minutes == 60
    assert len(result.warnings) == 1
    assert "60" in result.warnings[0].message
    assert "90" in result.warnings[0].message


def test_duplicate_activity_id_is_rejected(content_pack: Path) -> None:
    week_file = _week_file(content_pack, 2)
    week = _read(week_file)
    week["days"][0]["activities"][0]["id"] = "w01-d01.exercise"
    _write(week_file, week)

    result = validate_content(content_pack)

    assert not result.ok
    assert any("duplicate activity id" in issue.message for issue in result.errors)


def test_unknown_activity_field_is_rejected(content_pack: Path) -> None:
    week_file = _week_file(content_pack)
    week = _read(week_file)
    week["days"][0]["activities"][0]["est_minutes"] = 90
    _write(week_file, week)

    result = validate_content(content_pack)

    assert not result.ok
    assert any(
        "unknown field 'est_minutes'" in issue.message for issue in result.errors
    )


def test_week_must_contain_exactly_seven_days(make_content_pack) -> None:
    pack = make_content_pack(name="bad-week")
    week_file = _week_file(pack)
    week = _read(week_file)
    week["days"] = week["days"][:6]
    _write(week_file, week)

    result = validate_content(pack)

    assert not result.ok
    assert any("exactly 7 days" in issue.message for issue in result.errors)


def test_programme_must_list_twelve_weeks(content_pack: Path) -> None:
    programme = _read(_programme_file(content_pack))
    programme["weeks"] = programme["weeks"][:11]
    _write(_programme_file(content_pack), programme)

    result = validate_content(content_pack)

    assert not result.ok
    assert any(
        "exactly 12 week file paths" in issue.message for issue in result.errors
    )


def test_missing_content_directory_and_programme_are_reported(
    tmp_path: Path,
) -> None:
    missing = validate_content(tmp_path / "does-not-exist")
    assert not missing.ok
    assert missing.programme is None
    assert "content directory not found" in missing.errors[0].message

    empty = tmp_path / "empty"
    empty.mkdir()
    no_programme = validate_content(empty)
    assert not no_programme.ok
    assert any(
        issue.path == "programme.json" and "file not found" in issue.message
        for issue in no_programme.errors
    )


def test_ready_quiz_loads_all_supported_question_types(content_pack: Path) -> None:
    _install_quiz_activity(
        content_pack,
        1,
        "weeks/week-01/quiz-w01.json",
        _sample_quiz(),
    )

    result = validate_content(content_pack)

    assert result.ok
    assert result.programme is not None
    activity = result.programme.weeks[0].days[0].activities[0]
    assert activity.type == "quiz"
    quiz = activity.quiz
    assert quiz is not None
    assert quiz.id == "quiz-w01"
    assert quiz.pass_percentage == 70
    assert [question.type for question in quiz.questions] == [
        "single_choice",
        "multi_choice",
        "true_false",
        "short_answer",
    ]

    single, multi, true_false, short_answer = quiz.questions
    assert [option.id for option in single.options] == ["a", "b"]
    assert single.answer == "b"
    assert multi.answer == ("a", "c")
    assert true_false.answer is True
    assert short_answer.answer is None
    assert short_answer.accepted_answers == ("git status", "git  status")
    assert SCORING_VERSION == 1


def test_outline_week_may_plan_a_quiz_without_a_quiz_file(
    content_pack: Path,
) -> None:
    week_file = _week_file(content_pack, 2)
    week = _read(week_file)
    week["days"][0]["activities"] = [
        {
            "id": "w02-d08.quiz",
            "type": "quiz",
            "title": "Planned quiz",
            "minutes": 90,
        }
    ]
    _write(week_file, week)

    result = validate_content(content_pack)

    assert result.ok
    assert result.programme is not None
    activity = result.programme.weeks[1].days[0].activities[0]
    assert activity.type == "quiz"
    assert activity.quiz is None


def test_quiz_answer_must_match_an_option(content_pack: Path) -> None:
    _install_quiz_activity(
        content_pack,
        1,
        "weeks/week-01/quiz-w01.json",
        _sample_quiz(single_answer="z"),
    )

    result = validate_content(content_pack)

    assert not result.ok
    assert result.programme is None
    assert any(
        "'answer' must match one of the option ids" in issue.message
        for issue in result.errors
    )


def test_quiz_rejects_duplicate_question_ids_and_wrong_answer_field(
    make_content_pack,
) -> None:
    pack = make_content_pack(name="bad-quiz")
    quiz = _sample_quiz()
    quiz["questions"][1]["id"] = "q1"
    quiz["questions"][3]["answer"] = "git status"
    _install_quiz_activity(pack, 1, "weeks/week-01/quiz-w01.json", quiz)

    result = validate_content(pack)

    assert not result.ok
    messages = [issue.message for issue in result.errors]
    assert any("duplicate question id 'q1'" in message for message in messages)
    assert any(
        "'answer' is not valid for short_answer questions" in message
        for message in messages
    )


def test_duplicate_quiz_ids_across_weeks_are_rejected(make_content_pack) -> None:
    pack = make_content_pack(ready_weeks=(1, 2), name="duplicate-quiz")
    _install_quiz_activity(
        pack,
        1,
        "weeks/week-01/quiz-dup.json",
        _sample_quiz("quiz-dup"),
    )
    _install_quiz_activity(
        pack,
        2,
        "weeks/week-02/quiz-dup.json",
        _sample_quiz("quiz-dup"),
    )

    result = validate_content(pack)

    assert not result.ok
    assert any("duplicate quiz id 'quiz-dup'" in issue.message for issue in result.errors)


def test_project_and_scheduled_milestones_load(content_pack: Path) -> None:
    _add_project(content_pack)

    result = validate_content(content_pack)

    assert result.ok
    assert result.programme is not None
    project = result.programme.projects[0]
    assert project.id == "project-01"
    assert [milestone.id for milestone in project.milestones] == ["m1", "m2"]
    assert project.brief_file == "projects/project-01.md"

    milestone_activities = [
        activity
        for week in result.programme.weeks
        for day in week.days
        for activity in day.activities
        if activity.type == "project_milestone"
    ]
    assert [(a.project_id, a.milestone_id) for a in milestone_activities] == [
        ("project-01", "m1"),
        ("project-01", "m2"),
    ]


def test_unscheduled_project_milestone_is_rejected(content_pack: Path) -> None:
    _add_project(content_pack, schedule_milestones=("m1",))

    result = validate_content(content_pack)

    assert not result.ok
    assert any(
        "milestone 'project-01.m2' is not scheduled in any week" in issue.message
        for issue in result.errors
    )


def test_validate_cli_reports_success_and_failure(
    content_pack: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert validate_main([str(content_pack)]) == 0
    output = capsys.readouterr().out
    assert "OK: 12 weeks, 84 activities, 1 ready, 11 outline." in output

    _week_file(content_pack).write_text("{ not valid json", encoding="utf-8")
    assert validate_main([str(content_pack)]) == 1
    output = capsys.readouterr().out
    assert "FAILED:" in output
    assert "invalid JSON" in output
