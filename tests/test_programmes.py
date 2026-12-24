from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from academy import create_app
from academy.content import validate_content
from academy.db import connect
from support import (
    install_quiz_activity,
    read_json,
    sample_quiz,
    write_json,
)

CORRECT_ANSWERS = {
    "q1": "b",
    "q2": ["a", "c"],
    "q3": True,
    "q4": "git status",
}


def _write_general_pack(
    root: Path,
    *,
    programme_id: str,
    title: str,
    days_per_week: int = 2,
    daily_minutes: int = 30,
    days: list[dict[str, Any]] | None = None,
) -> Path:
    root.mkdir(parents=True, exist_ok=True)
    if days is None:
        days = []
        for number in (1, 2, 3):
            relative = f"days/day-{number:02d}.md"
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                f"# Day {number}\n\nIndependent programme content.\n",
                encoding="utf-8",
            )
            days.append(
                {
                    "day": number,
                    "title": f"Day {number}",
                    "goal": f"Goal {number}",
                    "activities": [
                        {
                            "id": (
                                "w01-d01.exercise"
                                if number == 1
                                else f"{programme_id}-day-{number}"
                            ),
                            "type": "lesson",
                            "title": f"Lesson {number}",
                            "minutes": daily_minutes,
                            "file": relative,
                        }
                    ],
                }
            )
    total_weeks = ((len(days) - 1) // days_per_week) + 1
    write_json(
        root / "programme.json",
        {
            "id": programme_id,
            "title": title,
            "description": "Second local programme for isolation tests.",
            "format": "academy-programme",
            "total_weeks": total_weeks,
            "total_days": len(days),
            "days_per_week": days_per_week,
            "daily_minutes": daily_minutes,
            "days": days,
        },
    )
    return root


def test_generalised_loader_accepts_flexible_flat_day_pack(tmp_path: Path) -> None:
    pack = _write_general_pack(
        tmp_path / "mad1",
        programme_id="mad1-sprint",
        title="MAD1 Sprint",
        days_per_week=2,
        daily_minutes=30,
    )

    result = validate_content(pack)

    assert result.ok, [str(issue) for issue in result.errors]
    assert result.programme is not None
    programme = result.programme
    assert programme.id == "mad1-sprint"
    assert programme.total_days == 3
    assert programme.total_weeks == 2
    assert programme.days_per_week == 2
    assert programme.daily_minutes == 30
    assert [week.week for week in programme.weeks] == [1, 2]
    assert [len(week.days) for week in programme.weeks] == [2, 1]
    assert [day.day for day in programme.weeks[0].days] == [1, 2]
    assert programme.weeks[1].days[0].day == 3
    assert programme.weeks[0].days[0].activities[0].id == "w01-d01.exercise"


def test_generalised_loader_accepts_inline_weeks_without_format_marker(
    tmp_path: Path,
) -> None:
    pack = tmp_path / "flexible"
    pack.mkdir()
    (pack / "lesson.md").write_text("# Lesson\n\nBody.\n", encoding="utf-8")
    write_json(
        pack / "programme.json",
        {
            "id": "dbms-practice",
            "title": "DBMS Practice",
            "total_weeks": 2,
            "days_per_week": 1,
            "daily_minutes": 20,
            "weeks": [
                {
                    "week": 1,
                    "title": "Foundations",
                    "theme": "Relational basics",
                    "objectives": ["Read a schema"],
                    "status": "ready",
                    "days": [
                        {
                            "day": 1,
                            "title": "Day 1",
                            "activities": [
                                {
                                    "id": "dbms.lesson.1",
                                    "type": "lesson",
                                    "title": "Schemas",
                                    "minutes": 20,
                                    "file": "lesson.md",
                                }
                            ],
                        }
                    ],
                },
                {
                    "week": 2,
                    "title": "Queries",
                    "status": "outline",
                    "days": [
                        {
                            "day": 2,
                            "title": "Day 2",
                            "activities": [
                                {
                                    "id": "dbms.lesson.2",
                                    "type": "lesson",
                                    "title": "SELECT",
                                    "minutes": 20,
                                }
                            ],
                        }
                    ],
                },
            ],
        },
    )

    result = validate_content(pack)

    assert result.ok, [str(issue) for issue in result.errors]
    assert result.programme is not None
    assert result.programme.id == "dbms-practice"
    assert result.programme.total_days == 2
    assert result.programme.weeks[1].status == "outline"


def test_generalised_loader_rejects_missing_ready_markdown(tmp_path: Path) -> None:
    pack = _write_general_pack(
        tmp_path / "broken",
        programme_id="broken-pack",
        title="Broken",
    )
    (pack / "days" / "day-02.md").unlink()

    result = validate_content(pack)

    assert not result.ok
    assert any("file not found" in issue.message for issue in result.errors)


def test_generalised_loader_does_not_relax_legacy_gsoc_validation(
    content_pack: Path,
) -> None:
    programme_path = content_pack / "programme.json"
    programme = read_json(programme_path)
    # Even with a flexible marker, the built-in GSoC id must keep strict
    # legacy 12-week/7-day/90-minute validation.
    programme["format"] = "academy-programme"
    programme["total_weeks"] = 2
    programme["days_per_week"] = 5
    programme["daily_minutes"] = 45
    write_json(programme_path, programme)

    result = validate_content(content_pack)

    assert not result.ok
    messages = [issue.message for issue in result.errors]
    assert "'total_weeks' must equal 12" in messages
    assert "'days_per_week' must equal 7" in messages
    assert "'daily_minutes' must equal 90" in messages


def _make_app(make_content_pack, tmp_path: Path, *, second_pack: Path | None = None):
    legacy_pack = make_content_pack(ready_weeks=(1,), name="legacy-content")
    config: dict[str, Any] = {
        "DATABASE": str(tmp_path / "programmes.sqlite3"),
        "CONTENT_DIR": str(legacy_pack),
        "TESTING": True,
    }
    if second_pack is not None:
        config["PROGRAMME_DIRS"] = [str(second_pack)]
    app = create_app(config)
    return app, app.test_client(), legacy_pack


def test_second_programme_is_registered_and_isolated_from_legacy_data(
    make_content_pack, tmp_path: Path
) -> None:
    second_pack = _write_general_pack(
        tmp_path / "mad1",
        programme_id="mad1-sprint",
        title="MAD1 Sprint",
    )
    _app, client, legacy_pack = _make_app(
        make_content_pack, tmp_path, second_pack=second_pack
    )

    listing = client.get("/api/programmes").get_json()
    assert listing["count"] == 2
    assert [item["id"] for item in listing["programmes"]] == [
        "gsoc-academy",
        "mad1-sprint",
    ]
    assert listing["programmes"][0]["is_default"] is True
    assert listing["programmes"][1]["title"] == "MAD1 Sprint"
    assert listing["programmes"][1]["total_days"] == 3
    assert listing["programmes"][1]["days_per_week"] == 2
    assert listing["programmes"][1]["daily_minutes"] == 30

    assert client.get("/api/programmes/mad1-sprint").get_json()["id"] == "mad1-sprint"
    assert client.get("/api/programmes/missing").status_code == 404
    assert client.get("/api/programmes/missing/programme").status_code == 404

    legacy_before = client.get("/api/programme").get_json()
    mad_before = client.get("/api/programmes/mad1-sprint/programme").get_json()
    assert legacy_before["id"] == "gsoc-academy"
    assert mad_before["id"] == "mad1-sprint"
    assert mad_before["total_weeks"] == 2
    assert mad_before["start_date"] is None

    # Per-programme start dates.
    assert client.put(
        "/api/settings/start-date", json={"start_date": "2026-01-05"}
    ).status_code == 200
    assert client.put(
        "/api/programmes/mad1-sprint/settings/start-date",
        json={"start_date": "2026-03-10"},
    ).status_code == 200
    assert client.get("/api/settings/start-date").get_json() == {
        "start_date": "2026-01-05"
    }
    assert client.get(
        "/api/programmes/mad1-sprint/settings/start-date"
    ).get_json() == {"start_date": "2026-03-10"}
    assert client.get("/api/programmes/mad1-sprint/programme").get_json()[
        "start_date"
    ] == "2026-03-10"

    # Same activity ID in both programmes completes and undoes independently.
    first = client.post("/api/activities/w01-d01.exercise/complete")
    second = client.post(
        "/api/programmes/mad1-sprint/activities/w01-d01.exercise/complete"
    )
    assert first.status_code == 200 and first.get_json()["completed"] is True
    assert second.status_code == 200 and second.get_json()["completed"] is True

    legacy_week = client.get("/api/weeks/1").get_json()
    mad_week = client.get("/api/programmes/mad1-sprint/weeks/1").get_json()
    assert legacy_week["progress"]["completed"] == 1
    assert mad_week["progress"]["completed"] == 1
    assert legacy_week["days"][0]["activities"][0]["id"] == "w01-d01.exercise"
    assert mad_week["days"][0]["activities"][0]["id"] == "w01-d01.exercise"

    connection = connect(tmp_path / "programmes.sqlite3")
    try:
        rows = connection.execute(
            "SELECT programme_id, activity_id, completed FROM activity_progress "
            "ORDER BY programme_id"
        ).fetchall()
    finally:
        connection.close()
    assert [tuple(row) for row in rows] == [
        ("gsoc-academy", "w01-d01.exercise", 1),
        ("mad1-sprint", "w01-d01.exercise", 1),
    ]

    # Undo in the legacy programme leaves the second programme's progress.
    undone = client.delete("/api/activities/w01-d01.exercise/complete")
    assert undone.status_code == 200
    assert undone.get_json()["completed"] is False
    assert client.get("/api/weeks/1").get_json()["progress"]["completed"] == 0
    assert client.get(
        "/api/programmes/mad1-sprint/weeks/1"
    ).get_json()["progress"]["completed"] == 1

    # The legacy route still aliases only gsoc-academy.
    legacy_programme = client.get("/api/programme").get_json()
    assert legacy_programme["id"] == "gsoc-academy"
    assert len(legacy_programme["weeks"]) == 12
    assert client.get("/api/programmes/mad1-sprint/days/3").status_code == 200
    assert client.get("/api/programmes/mad1-sprint/weeks/2").status_code == 200
    assert client.get("/api/programmes/mad1-sprint/weeks/3").status_code == 404


def test_quiz_attempts_are_scoped_per_programme_with_internal_attempt_ref(
    make_content_pack, tmp_path: Path
) -> None:
    legacy_pack = make_content_pack(ready_weeks=(1,), name="quiz-legacy")
    install_quiz_activity(
        legacy_pack,
        1,
        "weeks/week-01/quiz-w01.json",
        sample_quiz("quiz-w01"),
        day_index=0,
    )
    second_pack = _write_general_pack(
        tmp_path / "quiz-second",
        programme_id="second-programme",
        title="Second Programme",
        daily_minutes=30,
        days=[
            {
                "day": 1,
                "title": "Day 1",
                "activities": [
                    {
                        "id": "w01-d01.quiz",
                        "type": "quiz",
                        "title": "Week quiz",
                        "minutes": 30,
                        "quiz": "quiz/shared.json",
                    }
                ],
            }
        ],
    )
    write_json(second_pack / "quiz" / "shared.json", sample_quiz("quiz-w01"))

    app = create_app(
        {
            "DATABASE": str(tmp_path / "quiz-programmes.sqlite3"),
            "CONTENT_DIR": str(legacy_pack),
            "PROGRAMME_DIRS": [str(second_pack)],
            "TESTING": True,
        }
    )
    client = app.test_client()

    legacy_response = client.post(
        "/api/quizzes/quiz-w01/attempts",
        json={"answers": CORRECT_ANSWERS, "submission_id": "legacy-key"},
    )
    second_response = client.post(
        "/api/programmes/second-programme/quizzes/quiz-w01/attempts",
        json={"answers": CORRECT_ANSWERS, "submission_id": "second-key"},
    )
    assert legacy_response.status_code == 201
    assert second_response.status_code == 201
    legacy_attempt = legacy_response.get_json()
    second_attempt = second_response.get_json()
    assert legacy_attempt["id"] != second_attempt["id"]
    for attempt in (legacy_attempt, second_attempt):
        assert "programme_id" not in attempt
        assert "attempt_ref" not in attempt
        assert attempt["passed"] is True

    connection = connect(tmp_path / "quiz-programmes.sqlite3")
    try:
        rows = connection.execute(
            "SELECT id, programme_id, attempt_ref FROM quiz_attempts ORDER BY id"
        ).fetchall()
        uuid7 = re.compile(
            r"^[0-9a-f]{8}-[0-9a-f]{4}-7[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
        )
        assert len(rows) == 2
        assert all(uuid7.fullmatch(row["attempt_ref"]) for row in rows)
        assert {row["programme_id"] for row in rows} == {
            "gsoc-academy",
            "second-programme",
        }
    finally:
        connection.close()

    legacy_list = client.get("/api/quizzes/quiz-w01/attempts").get_json()
    second_list = client.get(
        "/api/programmes/second-programme/quizzes/quiz-w01/attempts"
    ).get_json()
    assert legacy_list["count"] == 1
    assert legacy_list["attempts"][0]["id"] == legacy_attempt["id"]
    assert second_list["count"] == 1
    assert second_list["attempts"][0]["id"] == second_attempt["id"]

    assert client.get(f"/api/attempts/{second_attempt['id']}").status_code == 404
    assert (
        client.get(
            f"/api/programmes/second-programme/attempts/{legacy_attempt['id']}"
        ).status_code
        == 404
    )
    assert (
        client.get(
            f"/api/programmes/second-programme/attempts/{second_attempt['id']}"
        ).status_code
        == 200
    )

    # Quiz completion progress stays scoped to its programme too.
    assert client.get("/api/weeks/1").get_json()["progress"]["completed"] == 1
    assert client.get(
        "/api/programmes/second-programme/weeks/1"
    ).get_json()["progress"]["completed"] == 1
    assert client.get("/api/programme").get_json()["id"] == "gsoc-academy"


def test_page_shell_exposes_programme_switcher(make_content_pack, tmp_path: Path) -> None:
    second_pack = _write_general_pack(
        tmp_path / "switcher-second",
        programme_id="switcher-second",
        title="Switcher Second",
    )
    app = create_app(
        {
            "DATABASE": str(tmp_path / "switcher.sqlite3"),
            "CONTENT_DIR": str(make_content_pack(ready_weeks=(1,), name="switcher-legacy")),
            "PROGRAMME_DIRS": [str(second_pack)],
            "TESTING": True,
        }
    )
    client = app.test_client()
    body = client.get("/settings").get_data(as_text=True)
    assert 'id="programme-switcher"' in body
    assert 'aria-label="Active programme"' in body
    script = (
        Path(__file__).resolve().parent.parent
        / "academy"
        / "static"
        / "js"
        / "app.js"
    ).read_text(encoding="utf-8")
    assert "scopedApiPath" in script
    assert "/api/programmes" in script
