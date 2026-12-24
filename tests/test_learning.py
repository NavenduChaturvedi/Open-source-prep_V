from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pytest

from academy import learning
from academy.content import load_programme
from academy.db import connect, init_db
from support import add_project


@pytest.fixture
def connection(tmp_path: Path):
    db_path = tmp_path / "learning.sqlite3"
    init_db(db_path)
    connection = connect(db_path)
    try:
        yield connection
    finally:
        connection.close()


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2026-12-24", date(2026, 12, 24)),
        ("2024-02-29", date(2024, 2, 29)),
    ],
)
def test_parse_iso_date_accepts_strict_dates(value: str, expected: date) -> None:
    assert learning.parse_iso_date(value) == expected


@pytest.mark.parametrize(
    "value",
    ["2026-2-3", "2026/12/24", "20261224", "2026-12-24T00:00:00", "", None, 20261224],
)
def test_parse_iso_date_rejects_bad_formats(value: object) -> None:
    with pytest.raises(ValueError):
        learning.parse_iso_date(value)


@pytest.mark.parametrize("value", ["2026-02-30", "2025-02-29", "2026-13-01"])
def test_parse_iso_date_rejects_invalid_calendar_dates(value: str) -> None:
    with pytest.raises(ValueError):
        learning.parse_iso_date(value)


def test_start_date_is_stored_updated_and_read(
    connection, tmp_path: Path
) -> None:
    assert learning.get_start_date(connection) is None

    assert learning.set_start_date(connection, "2026-12-24") == date(2026, 12, 24)
    assert learning.get_start_date(connection) == date(2026, 12, 24)

    assert learning.set_start_date(connection, "2027-01-05") == date(2027, 1, 5)
    assert learning.get_start_date(connection) == date(2027, 1, 5)
    rows = connection.execute("SELECT COUNT(*) FROM settings").fetchone()[0]
    assert rows == 1

    with pytest.raises(ValueError):
        learning.set_start_date(connection, "not-a-date")
    assert learning.get_start_date(connection) == date(2027, 1, 5)


def test_resolve_schedule_handles_boundaries_and_week_transitions(
    content_pack: Path,
) -> None:
    programme = load_programme(content_pack)
    start = date(2026, 12, 24)

    before = learning.resolve_schedule(
        programme, start, start - timedelta(days=1)
    )
    assert before.status == "before_start"
    assert before.day_number is None
    assert before.week is None
    assert before.day is None

    first = learning.resolve_schedule(programme, start, start)
    assert first.status == "active"
    assert first.day_number == 1
    assert first.week is not None and first.week.week == 1
    assert first.day is not None and first.day.day == 1

    eighth = learning.resolve_schedule(
        programme, start, start + timedelta(days=7)
    )
    assert eighth.status == "active"
    assert eighth.day_number == 8
    assert eighth.week is not None and eighth.week.week == 2
    assert eighth.day is not None and eighth.day.day == 8

    last = learning.resolve_schedule(
        programme, start, start + timedelta(days=83)
    )
    assert last.status == "active"
    assert last.day_number == 84
    assert last.week is not None and last.week.week == 12
    assert last.day is not None and last.day.day == 84

    after = learning.resolve_schedule(
        programme, start, start + timedelta(days=84)
    )
    assert after.status == "after_end"
    assert after.day_number is None
    assert after.week is None
    assert after.day is None


def test_complete_and_undo_activity_rules(
    content_pack: Path, connection
) -> None:
    programme = load_programme(content_pack)
    ready_id = programme.weeks[0].days[0].activities[0].id
    outline_id = programme.weeks[1].days[0].activities[0].id

    with pytest.raises(learning.ActivityNotFoundError):
        learning.complete_activity(connection, programme, "missing")
    with pytest.raises(learning.ActivityNotCompletableError):
        learning.complete_activity(connection, programme, outline_id)
    with pytest.raises(learning.ActivityNotFoundError):
        learning.undo_activity(connection, programme, "missing")
    with pytest.raises(learning.ActivityNotCompletableError):
        learning.undo_activity(connection, programme, outline_id)

    week, day, activity, completed_at, created = learning.complete_activity(
        connection,
        programme,
        ready_id,
        completed_at="2026-12-24T10:00:00Z",
    )
    assert week.week == 1
    assert day.day == 1
    assert activity.id == ready_id
    assert completed_at == "2026-12-24T10:00:00Z"
    assert created is True

    _, _, _, second_timestamp, second_created = learning.complete_activity(
        connection,
        programme,
        ready_id,
        completed_at="2026-12-25T10:00:00Z",
    )
    assert second_created is False
    assert second_timestamp == "2026-12-24T10:00:00Z"
    assert learning.completed_activity_map(connection) == {
        ready_id: "2026-12-24T10:00:00Z"
    }

    _, _, _, removed = learning.undo_activity(connection, programme, ready_id)
    assert removed is True
    assert learning.completed_activity_map(connection) == {}
    _, _, _, removed_again = learning.undo_activity(
        connection, programme, ready_id
    )
    assert removed_again is False


def test_outline_progress_rows_are_ignored(
    content_pack: Path, connection
) -> None:
    programme = load_programme(content_pack)
    outline_activity = programme.weeks[1].days[0].activities[0]
    connection.execute(
        "INSERT INTO activity_progress "
        "(programme_id, activity_id, completed, completed_at, revision, updated_at) "
        "VALUES ('gsoc-academy', ?, 1, ?, 1, ?)",
        (
            outline_activity.id,
            "2026-12-24T10:00:00Z",
            "2026-12-24T10:00:00Z",
        ),
    )
    connection.commit()

    completed = learning.completed_activity_map(connection)
    assert outline_activity.id in completed
    assert (
        learning.activity_completed_at(programme, outline_activity, completed)
        is None
    )


def test_catch_up_returns_incomplete_ready_activities_before_today(
    make_content_pack,
    connection,
) -> None:
    pack = make_content_pack(ready_weeks=(1, 2))
    programme = load_programme(pack)
    start = date(2026, 12, 24)

    assert learning.catch_up_activities(
        connection, programme, start, start - timedelta(days=1)
    ) == []
    assert learning.catch_up_activities(connection, programme, start, start) == []

    # Day 9 is the first day of week 2; days 1-8 are earlier. Week 1 and
    # week 2 are ready, so all eight activities are candidates.
    day_nine = start + timedelta(days=8)
    items = learning.catch_up_activities(connection, programme, start, day_nine)
    assert [item.day.day for item in items] == list(range(1, 9))
    assert all(item.week.is_ready for item in items)

    first_id = items[0].activity.id
    learning.complete_activity(
        connection,
        programme,
        first_id,
        completed_at="2026-12-24T10:00:00Z",
    )
    remaining = learning.catch_up_activities(
        connection, programme, start, day_nine
    )
    assert [item.activity.id for item in remaining] == [
        item.activity.id for item in items[1:]
    ]

    # Well after the programme, only ready-week activities are listed.
    after_end = start + timedelta(days=200)
    late_items = learning.catch_up_activities(
        connection, programme, start, after_end
    )
    assert [item.day.day for item in late_items] == [
        day for day in range(1, 15) if day != 1
    ]


def test_project_progress_groups_milestones_and_counts_ready_weeks(
    make_content_pack,
) -> None:
    pack = make_content_pack(ready_weeks=(1, 2))
    activity_ids = add_project(pack, milestone_days=(1, 8, 15))
    programme = load_programme(pack)

    ready = learning.project_progress(
        programme, {activity_ids[0]: "2026-12-24T10:00:00Z"}
    )
    assert len(ready) == 1
    project = ready[0]
    assert project["id"] == "project-01"
    assert [milestone["id"] for milestone in project["milestones"]] == [
        "m1",
        "m2",
        "m3",
    ]
    assert [milestone["available"] for milestone in project["milestones"]] == [
        True,
        True,
        False,
    ]
    assert [milestone["completed"] for milestone in project["milestones"]] == [
        True,
        False,
        False,
    ]
    assert project["progress"] == {
        "completed": 1,
        "available": 2,
        "total": 3,
        "percent": 33,
    }

    # A stale completion row for an outline-week milestone is not counted.
    stale = learning.project_progress(
        programme,
        {
            activity_ids[0]: "2026-12-24T10:00:00Z",
            activity_ids[2]: "2026-12-24T10:00:00Z",
        },
    )
    assert stale[0]["progress"]["completed"] == 1
    assert stale[0]["milestones"][2]["completed"] is False
    assert stale[0]["milestones"][2]["completed_at"] is None
