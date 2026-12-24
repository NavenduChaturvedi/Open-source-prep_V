from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def week_file(pack: Path, week_number: int) -> Path:
    return pack / "weeks" / f"week-{week_number:02d}" / "week.json"


def sample_quiz(quiz_id: str = "quiz-w01") -> dict[str, Any]:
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
                "explanation": "SECRET-EXPLANATION git status reports the working tree.",
                "options": [
                    {"id": "a", "text": "git log"},
                    {"id": "b", "text": "git status"},
                ],
                "answer": "b",
            },
            {
                "id": "q2",
                "type": "multi_choice",
                "prompt": "Select the Git commands.",
                "points": 2,
                "explanation": "SECRET-EXPLANATION git add and git branch are Git commands.",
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
                "explanation": "SECRET-EXPLANATION a commit records changes.",
                "answer": True,
            },
            {
                "id": "q4",
                "type": "short_answer",
                "prompt": "Type the command to show status.",
                "points": 1,
                "explanation": "SECRET-EXPLANATION git status is the command.",
                "accepted_answers": ["git status", "git  status"],
            },
        ],
    }


def install_quiz_activity(
    pack: Path,
    week_number: int,
    quiz_relative: str,
    quiz_data: dict[str, Any],
    *,
    day_index: int = 0,
) -> None:
    target = week_file(pack, week_number)
    week = read_json(target)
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
    write_json(target, week)
    write_json(pack / quiz_relative, quiz_data)


def add_project(
    pack: Path,
    *,
    milestone_days: tuple[int, ...] = (1, 8, 15),
) -> list[str]:
    """Add a project whose milestones are scheduled on the given days.

    Returns the project milestone activity IDs in milestone order.
    """
    milestone_ids = [f"m{index + 1}" for index in range(len(milestone_days))]
    programme = read_json(pack / "programme.json")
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
                {"id": milestone_id, "title": f"Milestone {milestone_id}"}
                for milestone_id in milestone_ids
            ],
        }
    ]
    write_json(pack / "programme.json", programme)

    brief_path = pack / "projects" / "project-01.md"
    brief_path.parent.mkdir(parents=True, exist_ok=True)
    brief_path.write_text("# Project 01\n\nBrief.\n", encoding="utf-8")

    activity_ids: list[str] = []
    for milestone_id, day_number in zip(milestone_ids, milestone_days):
        week_number = (day_number - 1) // 7 + 1
        target = week_file(pack, week_number)
        week = read_json(target)
        day = week["days"][(day_number - 1) % 7]
        relative_file = (
            f"weeks/week-{week_number:02d}/project-01-{milestone_id}.md"
        )
        markdown_path = pack / relative_file
        markdown_path.parent.mkdir(parents=True, exist_ok=True)
        markdown_path.write_text(
            f"# Milestone {milestone_id}\n\nDo the work.\n", encoding="utf-8"
        )
        activity_id = f"w{week_number:02d}-d{day_number:02d}.{milestone_id}"
        activity_ids.append(activity_id)
        day["activities"] = [
            {
                "id": activity_id,
                "type": "project_milestone",
                "title": f"Milestone {milestone_id}",
                "minutes": 90,
                "file": relative_file,
                "project_id": "project-01",
                "milestone_id": milestone_id,
            }
        ]
        write_json(target, week)

    return activity_ids
