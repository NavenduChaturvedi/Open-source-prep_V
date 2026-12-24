from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

import pytest


def _write_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def build_content_pack(root: Path, *, ready_weeks: tuple[int, ...] = (1,)) -> Path:
    """Create a small but structurally complete 12-week content pack."""
    ready = set(ready_weeks)
    root.mkdir(parents=True, exist_ok=True)

    week_paths: list[str] = []
    for week_number in range(1, 13):
        relative_week = f"weeks/week-{week_number:02d}/week.json"
        week_paths.append(relative_week)
        status = "ready" if week_number in ready else "outline"

        days: list[dict[str, Any]] = []
        for offset in range(7):
            day_number = (week_number - 1) * 7 + offset + 1
            slug = f"w{week_number:02d}-d{day_number:02d}"
            activity: dict[str, Any] = {
                "id": f"{slug}.exercise",
                "type": "exercise",
                "title": f"Exercise for day {day_number}",
                "minutes": 90,
            }
            if status == "ready":
                markdown_relative = f"weeks/week-{week_number:02d}/{slug}.md"
                activity["file"] = markdown_relative
                markdown_path = root / markdown_relative
                markdown_path.parent.mkdir(parents=True, exist_ok=True)
                markdown_path.write_text(
                    f"# {slug}\n\nPractice content for day {day_number}.\n",
                    encoding="utf-8",
                )

            days.append(
                {
                    "day": day_number,
                    "title": f"Day {day_number}",
                    "goal": f"Goal for day {day_number}",
                    "activities": [activity],
                }
            )

        _write_json(
            root / relative_week,
            {
                "week": week_number,
                "title": f"Week {week_number}",
                "theme": f"Theme {week_number}",
                "objectives": [f"Objective for week {week_number}"],
                "status": status,
                "days": days,
            },
        )

    _write_json(
        root / "programme.json",
        {
            "id": "gsoc-academy",
            "title": "GSoC Academy",
            "description": "Test curriculum pack.",
            "total_weeks": 12,
            "days_per_week": 7,
            "daily_minutes": 90,
            "weeks": week_paths,
            "projects": [],
        },
    )
    return root


@pytest.fixture
def content_pack(tmp_path: Path) -> Path:
    return build_content_pack(tmp_path / "content")


@pytest.fixture
def make_content_pack(tmp_path: Path) -> Callable[..., Path]:
    def _make(
        *, ready_weeks: tuple[int, ...] = (1,), name: str = "content"
    ) -> Path:
        return build_content_pack(tmp_path / name, ready_weeks=ready_weeks)

    return _make
