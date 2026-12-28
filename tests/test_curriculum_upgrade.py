from __future__ import annotations

import json
import re
from pathlib import Path

from academy import create_app
from academy.api import _week_resources_markdown
from academy.cloud_import import build_import_payload
from academy.content import load_programme, load_week_resources


ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content"
NAVENDU = "2e96642d-e75c-4114-9fa0-b969c9b68983"
VAISHNAVI = "c2734f88-6b53-482a-8b51-6ecdef868dc9"


def test_all_daily_lessons_embed_their_resource_section() -> None:
    programme = load_programme(CONTENT_DIR)
    for week in programme.weeks[:9]:
        resources = load_week_resources(CONTENT_DIR, week.week)
        assert resources is not None
        assert resources.startswith(f"# Week {week.week} ")
        assert re.search(r"\[[^\]]+\]\(https://[^)]+\)", resources)

        for day in week.days:
            lesson_path = CONTENT_DIR / "weeks" / f"week-{week.week:02d}" / f"day-{day.day - (week.week - 1) * 7:02d}.md"
            text = lesson_path.read_text(encoding="utf-8")
            heading = "## Assigned lecture and learning resources"
            assert text.count(heading) == 1, lesson_path
            section = text.split(heading, 1)[1]
            assert re.search(r"\[[^\]]+\]\(https://[^)]+\)", section), lesson_path
            if week.week in (4, 5):
                assert len(re.findall(r"^#{1,6}\s+.*Deep dive.*$", text, re.M | re.I)) == 1
            if week.week in (6, 7):
                assert len(re.findall(r"^## (?:Practical build|Practical lab|Capstone) ", text, re.M)) == 1
                assert "**Session target:** 90 minutes" in text
            if week.week in (8, 9):
                assert "**Session target:** 90 minutes" in text, lesson_path
                assert "**Global day:** " in text, lesson_path
                for required_heading in (
                    r"^## Learning objectives$",
                    r"^## 90-minute session plan$",
                    r"^## Key terminology$",
                    r"^## \d+\. Common mistakes and debugging$",
                    r"^## \d+\. Practical (?:task|capstone)",
                    r"^## Acceptance criteria$",
                    r"^## Deliverables$",
                    r"^## Evidence to submit$",
                    r"^## Reflection$",
                ):
                    assert re.search(required_heading, text, re.M), (
                        lesson_path,
                        required_heading,
                    )
                assert "```" in text, lesson_path
                assert re.search(r"^### Step \d+", text, re.M), lesson_path
                assert "Checkpoint" in text, lesson_path
                assert len(text) >= 10_000, lesson_path
            # Every activity for the day points at the same upgraded lesson.
            for activity in day.activities:
                if activity.file:
                    assert activity.file == f"weeks/week-{week.week:02d}/{lesson_path.name}"


def test_week_resources_are_available_to_the_week_api(tmp_path: Path) -> None:
    app = create_app(
        {
            "DATABASE": str(tmp_path / "resources.sqlite3"),
            "CONTENT_DIR": str(CONTENT_DIR),
            "TESTING": True,
        }
    )
    with app.app_context():
        for week_number in (1, 2, 3, 4, 5, 6, 7, 8, 9):
            markdown = _week_resources_markdown(week_number)
            assert markdown == load_week_resources(CONTENT_DIR, week_number)
            assert markdown and "https://" in markdown
        assert _week_resources_markdown(11) is None
        assert _week_resources_markdown(99) is None


def test_weeks_4_and_5_preserve_supplied_urls_exactly() -> None:
    expected = {
        4: {
            "https://docs.python.org/3/howto/argparse.html",
            "https://docs.python.org/3/howto/functional.html",
            "https://docs.python.org/3/howto/functional.html#generators",
            "https://docs.python.org/3/library/csv.html",
            "https://docs.python.org/3/library/json.html",
            "https://docs.python.org/3/library/pathlib.html",
            "https://docs.python.org/3/library/typing.html",
            "https://docs.python.org/3/tutorial/",
            "https://docs.python.org/3/tutorial/controlflow.html#defining-functions",
            "https://docs.python.org/3/tutorial/datastructures.html",
            "https://docs.python.org/3/tutorial/errors.html",
            "https://docs.python.org/3/tutorial/inputoutput.html#reading-and-writing-files",
            "https://docs.python.org/3/tutorial/modules.html",
            "https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU",
            "https://www.youtube.com/watch?v=9Os0o3wzS_I",
            "https://www.youtube.com/watch?v=NIWwJbo-9_8",
            "https://www.youtube.com/watch?v=QVdf0LgmICw",
            "https://www.youtube.com/watch?v=Uh2ebFW8OYM",
            "https://www.youtube.com/watch?v=W8KRzm-HUcc",
            "https://www.youtube.com/watch?v=bD05uGo_sVI",
            "https://www.youtube.com/watch?v=daefaLgNkw0",
            "https://www.youtube.com/watch?v=q5uM4VKywbA",
        },
        5: {
            "https://code.visualstudio.com/docs/python/debugging",
            "https://docs.pytest.org/en/stable/getting-started.html",
            "https://docs.pytest.org/en/stable/how-to/fixtures.html",
            "https://docs.pytest.org/en/stable/how-to/monkeypatch.html",
            "https://docs.pytest.org/en/stable/how-to/parametrize.html",
            "https://docs.pytest.org/en/stable/how-to/tmp_path.html",
            "https://docs.python.org/3/howto/logging-cookbook.html",
            "https://docs.python.org/3/howto/logging.html",
            "https://docs.python.org/3/library/pdb.html",
            "https://docs.python.org/3/library/venv.html",
            "https://packaging.python.org/en/latest/guides/writing-pyproject-toml/",
            "https://packaging.python.org/en/latest/tutorials/installing-packages/",
            "https://packaging.python.org/en/latest/tutorials/packaging-projects/",
            "https://www.youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU",
            "https://www.youtube.com/watch?v=-ARI4Cz-awo",
            "https://www.youtube.com/watch?v=6tNS--WetLI",
            "https://www.youtube.com/watch?v=APOPm01BVrk",
            "https://www.youtube.com/watch?v=cHYq1MRoyI0",
            "https://www.youtube.com/watch?v=jxmzY9soFXg",
        },
    }
    for week_number, urls in expected.items():
        week_dir = CONTENT_DIR / "weeks" / f"week-{week_number:02d}"
        files = sorted(week_dir.glob("day-*.md")) + [week_dir / "resources.md"]
        actual = set()
        for path in files:
            actual.update(
                re.findall(
                    r"\]\((https?://[^)\s]+)\)",
                    path.read_text(encoding="utf-8"),
                )
            )
        assert actual == urls


def test_weeks_6_and_7_preserve_supplied_urls_exactly() -> None:
    expected = {
        6: {
            "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Messages",
            "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Methods",
            "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Status",
            "https://docs.github.com/en/rest/repos/repos#get-a-repository",
            "https://docs.github.com/en/rest/using-the-rest-api/rate-limits-for-the-rest-api",
            "https://docs.github.com/en/rest/using-the-rest-api/using-pagination-in-the-rest-api",
            "https://docs.sqlalchemy.org/en/20/orm/quickstart.html",
            "https://docs.sqlalchemy.org/en/20/orm/session_basics.html",
            "https://docs.sqlalchemy.org/en/20/tutorial/",
            "https://flask-migrate.readthedocs.io/en/latest/",
            "https://flask-sqlalchemy.palletsprojects.com/en/stable/quickstart/",
            "https://flask.palletsprojects.com/en/stable/patterns/appfactories/",
            "https://flask.palletsprojects.com/en/stable/quickstart/",
            "https://spec.openapis.org/oas/v3.1.1.html",
            "https://www.youtube.com/watch?v=cYWiDiIUxQc",
            "https://www.youtube.com/watch?v=tb8gHvYlCFs",
            "https://www.youtube.com/watch?v=z3YMz-Gocmw",
        },
        7: {
            "https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html",
            "https://cheatsheetseries.owasp.org/cheatsheets/Transport_Layer_Security_Cheat_Sheet.html",
            "https://developer.mozilla.org/en-US/docs/Glossary/HTTPS",
            "https://opendsa.cs.vt.edu/OpenDSA/Books/Catalog/html/BST.html",
            "https://opendsa.cs.vt.edu/OpenDSA/Books/nyu/csci-ua102/spring-2021/section_5/html/SearchIntro.html",
            "https://redis.io/docs/latest/develop/use/keyspace/",
            "https://visualgo.net/en/sorting",
            "https://www.geeksforgeeks.org/computer-organization-architecture/memory-hierarchy-design-and-its-characteristics/",
            "https://www.mongodb.com/docs/manual/data-modeling/",
            "https://www.postgresql.org/docs/current/indexes-types.html",
            "https://www.postgresql.org/docs/current/tutorial-transactions.html",
            "https://www.sqlite.org/atomiccommit.html",
            "https://www.sqlite.org/eqp.html",
            "https://www.sqlite.org/lang_createindex.html",
            "https://www.sqlite.org/queryplanner.html",
            "https://youtube.com/playlist?list=PL-osiE80TeTt2d9bfVyTiXJA-UTHn6WwU",
        },
    }
    for week_number, urls in expected.items():
        week_dir = CONTENT_DIR / "weeks" / f"week-{week_number:02d}"
        files = sorted(week_dir.glob("day-*.md")) + [week_dir / "resources.md"]
        actual = set()
        for path in files:
            actual.update(
                re.findall(
                    r"\]\((https?://[^)\s]+)\)",
                    path.read_text(encoding="utf-8"),
                )
            )
        assert actual == urls


def test_weeks_6_and_7_preserve_activity_ids_structure_and_metadata() -> None:
    programme = load_programme(CONTENT_DIR)
    for week_number, expected_title in ((6, "SQLAlchemy and REST APIs"), (7, "Backend Systems")):
        week = programme.weeks[week_number - 1]
        assert week.title == expected_title
        assert [day.day for day in week.days] == list(
            range(36 if week_number == 6 else 43, 43 if week_number == 6 else 50)
        )
        week_dir = CONTENT_DIR / "weeks" / f"week-{week_number:02d}"
        raw = json.loads((week_dir / "week.json").read_text(encoding="utf-8"))
        raw_days = {day["day"]: day for day in raw["days"]}
        assert set(raw_days) == {day.day for day in week.days}
        for day in week.days:
            assert sum(activity.minutes for activity in day.activities) == 90
            local_day = day.day - (week_number - 1) * 7
            expected_ids = {
                f"w{week_number:02d}-d{local_day:02d}-lesson",
                f"w{week_number:02d}-d{local_day:02d}-exercise",
            }
            if week_number == 7 or local_day < 7:
                expected_ids.add(f"w{week_number:02d}-d{local_day:02d}-review")
            if local_day == 7:
                expected_ids.add(f"w{week_number:02d}-d{local_day:02d}-quiz")
            assert {activity.id for activity in day.activities} == expected_ids
            raw_activities = {
                item["id"]: item for item in raw_days[day.day]["activities"]
            }
            for activity in day.activities:
                if activity.type == "quiz":
                    assert activity.quiz is not None
                    assert activity.quiz.id == f"gsoc-week-{week_number:02d}-review"
                    assert raw_activities[activity.id]["quiz"] == (
                        f"weeks/week-{week_number:02d}/quiz-week-{week_number:02d}.json"
                    )
                elif activity.file:
                    assert activity.file == f"weeks/week-{week_number:02d}/day-{local_day:02d}.md"


def test_weeks_6_and_7_quizzes_match_the_practical_curriculum() -> None:
    programme = load_programme(CONTENT_DIR)
    expected = {
        6: {
            "id": "gsoc-week-06-review",
            "title": "Week 6 — SQLAlchemy and REST APIs",
            "question_ids": [f"q{number:02d}" for number in range(1, 22)],
            "topics": [
                "SQLAlchemy",
                "Session",
                "create_all",
                "rollback",
                "OpenAPI",
                "timeout",
                "mock",
                "flush",
            ],
        },
        7: {
            "id": "gsoc-week-07-review",
            "title": "Week 7 — Backend Systems",
            "question_ids": [f"w07-q{number:02d}" for number in range(1, 22)],
            "topics": [
                "latency",
                "throughput",
                "binary search",
                "dictionary",
                "EXPLAIN QUERY PLAN",
                "composite index",
                "replication",
                "backup",
                "SQL injection",
                "allow-list",
                "timeout",
            ],
        },
    }
    for week_number, spec in expected.items():
        week = programme.weeks[week_number - 1]
        quiz_activity = next(
            activity
            for day in week.days
            for activity in day.activities
            if activity.type == "quiz"
        )
        quiz = quiz_activity.quiz
        assert quiz is not None
        assert quiz.id == spec["id"]
        assert quiz.title == spec["title"]
        assert quiz.pass_percentage == 70
        assert [question.id for question in quiz.questions] == spec["question_ids"]
        assert len(quiz.questions) == 21
        assert all(question.points == 1 for question in quiz.questions)
        assert {question.type for question in quiz.questions} <= {
            "single_choice",
            "multi_choice",
            "true_false",
            "short_answer",
        }
        corpus = "\n".join(
            " ".join(
                [
                    question.prompt,
                    question.explanation,
                    *[option.text for option in question.options],
                ]
            )
            for question in quiz.questions
        )
        for topic in spec["topics"]:
            assert topic.lower() in corpus.lower(), (week_number, topic)
        for stale_term in ("gh-explorer", "RepoShelf"):
            assert stale_term.lower() not in corpus.lower(), (week_number, stale_term)


def test_weeks_6_and_7_supporting_docs_match_the_practical_curriculum() -> None:
    expected = {
        6: {
            "week_label": "Week 6",
            "topic_label": "SQLAlchemy and REST APIs",
            "required": ["RepoExplorer", "SQLAlchemy", "Flask", "REST", "GitHub"],
            "stale": ["gh-explorer", "GitHub API Explorer", "RepoShelf"],
        },
        7: {
            "week_label": "Week 7",
            "topic_label": "Backend Systems",
            "required": ["RepoExplorer", "EXPLAIN QUERY PLAN", "index", "security"],
            "stale": ["RepoShelf", "Databases, SQL and Python Integration"],
        },
    }
    for week_number, spec in expected.items():
        week_dir = CONTENT_DIR / "weeks" / f"week-{week_number:02d}"
        for name in ("overview.md", "README.md", "revision.md"):
            text = (week_dir / name).read_text(encoding="utf-8")
            header = text[:300]
            assert spec["week_label"] in header, (week_number, name)
            assert spec["topic_label"] in header, (week_number, name)
            if name in ("overview.md", "README.md"):
                for required in spec["required"]:
                    assert required.lower() in text.lower(), (
                        week_number,
                        name,
                        required,
                    )
            for stale in spec["stale"]:
                assert stale.lower() not in text.lower(), (week_number, name, stale)


def test_cloud_import_payload_carries_the_upgraded_lessons() -> None:
    payload = build_import_payload(
        navendu_owner_id=NAVENDU,
        vaishnavi_owner_id=VAISHNAVI,
    )
    upgraded = {
        row["activity_key"]: row["body_markdown"]
        for row in payload["activities"]
        if row.get("body_markdown")
    }
    checked = 0
    for week_number in (1, 2, 3, 4, 5, 6, 7, 8, 9):
        for day_number in range(1, 8):
            keys = [
                key
                for key in upgraded
                if key.startswith(
                    f"w{week_number:02d}-d{day_number:02d}-"
                )
            ]
            assert keys, (week_number, day_number)
            for key in keys:
                assert "## Assigned lecture and learning resources" in upgraded[key]
                if week_number in (4, 5):
                    assert "Deep dive" in upgraded[key]
                if week_number in (6, 7):
                    assert re.search(
                        r"^## (?:Practical build|Practical lab|Capstone) ",
                        upgraded[key],
                        re.M,
                    )
                if week_number in (8, 9):
                    assert "## Learning objectives" in upgraded[key]
                    assert "## Deliverables" in upgraded[key]
                    assert "## 90-minute session plan" in upgraded[key]
                checked += 1
    assert checked >= 100

    quiz_rows = {
        row["quiz_key"]: row for row in payload["curriculum_quizzes"]
    }
    assert quiz_rows["gsoc-week-06-review"]["title"] == (
        "Week 6 — SQLAlchemy and REST APIs"
    )
    assert quiz_rows["gsoc-week-07-review"]["title"] == "Week 7 — Backend Systems"
    assert quiz_rows["gsoc-week-08-review"]["title"] == (
        "Week 8 — Understanding an Unfamiliar Codebase"
    )
    assert quiz_rows["gsoc-week-09-review"]["title"] == (
        "Week 9 — From Issue to Open-Source Contribution"
    )
    question_rows = payload["curriculum_quiz_questions"]
    week7_questions = [
        row for row in question_rows if row["quiz_id"] == quiz_rows["gsoc-week-07-review"]["id"]
    ]
    assert len(week7_questions) == 21
    assert any("EXPLAIN QUERY PLAN" in row["prompt"] for row in week7_questions)
    week6_questions = [
        row for row in question_rows if row["quiz_id"] == quiz_rows["gsoc-week-06-review"]["id"]
    ]
    assert len(week6_questions) == 21
    assert any("OpenAPI" in row["prompt"] for row in week6_questions)
    week8_questions = [
        row for row in question_rows if row["quiz_id"] == quiz_rows["gsoc-week-08-review"]["id"]
    ]
    assert len(week8_questions) == 21
    assert [row["question_key"] for row in week8_questions] == [
        f"w08-q{number:02d}" for number in range(1, 22)
    ]
    assert any("MockTransport" in row["prompt"] for row in week8_questions)
    week9_questions = [
        row for row in question_rows if row["quiz_id"] == quiz_rows["gsoc-week-09-review"]["id"]
    ]
    assert len(week9_questions) == 21
    assert [row["question_key"] for row in week9_questions] == [
        f"w09-q{number:02d}" for number in range(1, 22)
    ]
    assert any("follow_redirects" in row["prompt"] for row in week9_questions)


def test_weeks_8_and_9_preserve_activity_ids_structure_and_metadata() -> None:
    programme = load_programme(CONTENT_DIR)
    expected = {
        8: {
            "title": "Understanding an Unfamiliar Codebase",
            "first_day": 50,
            "theme_terms": ["reconnaissance", "architecture", "execution tracing"],
        },
        9: {
            "title": "From Issue to Open-Source Contribution",
            "first_day": 57,
            "theme_terms": ["issue", "regression", "validation"],
        },
    }
    for week_number, spec in expected.items():
        week = programme.weeks[week_number - 1]
        assert week.title == spec["title"]
        assert week.status == "ready"
        assert [day.day for day in week.days] == list(
            range(spec["first_day"], spec["first_day"] + 7)
        )
        assert week.objectives
        assert len(week.objectives) >= (6 if week_number == 8 else 7)
        theme_lower = week.theme.lower()
        for term in spec["theme_terms"]:
            assert term in theme_lower, (week_number, term)

        week_dir = CONTENT_DIR / "weeks" / f"week-{week_number:02d}"
        raw = json.loads((week_dir / "week.json").read_text(encoding="utf-8"))
        assert set(raw) == {"week", "title", "theme", "objectives", "status", "days"}
        assert raw["week"] == week_number
        assert raw["title"] == spec["title"]
        raw_days = {day["day"]: day for day in raw["days"]}
        assert set(raw_days) == {day.day for day in week.days}

        for day in week.days:
            local_day = day.day - (week_number - 1) * 7
            expected_ids = {
                f"w{week_number:02d}-d{local_day:02d}-lesson",
                f"w{week_number:02d}-d{local_day:02d}-exercise",
                f"w{week_number:02d}-d{local_day:02d}-review",
            }
            if local_day == 7:
                expected_ids.add(f"w{week_number:02d}-d{local_day:02d}-quiz")
            assert {activity.id for activity in day.activities} == expected_ids
            assert sum(activity.minutes for activity in day.activities) == 90
            minutes_by_type = {
                activity.type: activity.minutes for activity in day.activities
            }
            if local_day == 7:
                assert minutes_by_type == {
                    "lesson": 30,
                    "exercise": 30,
                    "review": 15,
                    "quiz": 15,
                }
            else:
                assert minutes_by_type == {
                    "lesson": 30,
                    "exercise": 45,
                    "review": 15,
                }

            raw_activities = {
                item["id"]: item for item in raw_days[day.day]["activities"]
            }
            assert set(raw_activities) == expected_ids
            for activity in day.activities:
                if activity.type == "quiz":
                    assert activity.quiz is not None
                    assert activity.quiz.id == f"gsoc-week-{week_number:02d}-review"
                    assert raw_activities[activity.id]["quiz"] == (
                        f"weeks/week-{week_number:02d}/quiz-week-{week_number:02d}.json"
                    )
                else:
                    assert activity.file == (
                        f"weeks/week-{week_number:02d}/day-{local_day:02d}.md"
                    )
                    assert raw_activities[activity.id]["file"] == activity.file


def test_weeks_8_and_9_quizzes_match_the_revision() -> None:
    programme = load_programme(CONTENT_DIR)
    expected = {
        8: {
            "id": "gsoc-week-08-review",
            "title": "Week 8 — Understanding an Unfamiliar Codebase",
            "topics": [
                "reconnaissance",
                "architecture",
                "mocktransport",
                "commit sha",
                "port 8000",
                "coverage",
                "earliest divergence",
                "dossier",
                "httpx",
            ],
        },
        9: {
            "id": "gsoc-week-09-review",
            "title": "Week 9 — From Issue to Open-Source Contribution",
            "topics": [
                "triage",
                "proceed",
                "defer",
                "closes #123",
                "regression",
                "earliest divergence",
                "validation",
                "simulation",
                "follow_redirects",
                "httpx",
            ],
        },
    }
    for week_number, spec in expected.items():
        week = programme.weeks[week_number - 1]
        quiz_activity = next(
            activity
            for day in week.days
            for activity in day.activities
            if activity.type == "quiz"
        )
        quiz = quiz_activity.quiz
        assert quiz is not None
        assert quiz.id == spec["id"]
        assert quiz.title == spec["title"]
        assert quiz.pass_percentage == 70
        assert [question.id for question in quiz.questions] == [
            f"w{week_number:02d}-q{number:02d}" for number in range(1, 22)
        ]
        assert len(quiz.questions) == 21
        assert all(question.points == 1 for question in quiz.questions)
        assert {question.type for question in quiz.questions} == {"single_choice"}
        for question in quiz.questions:
            assert len(question.options) == 4
            assert [option.id for option in question.options] == [
                "a",
                "b",
                "c",
                "d",
            ]
            assert question.answer in {"a", "b", "c", "d"}
            assert question.explanation.strip()
            assert len(question.prompt) >= 60

        corpus = "\n".join(
            " ".join(
                [
                    question.prompt,
                    question.explanation,
                    *[option.text for option in question.options],
                ]
            )
            for question in quiz.questions
        ).lower()
        for topic in spec["topics"]:
            assert topic in corpus, (week_number, topic)
        assert "stackoverflow.com/help/minimal-reproducible-example" not in corpus


def test_weeks_8_and_9_lessons_define_complete_90_minute_practical_structure() -> None:
    for week_number in (8, 9):
        week_dir = CONTENT_DIR / "weeks" / f"week-{week_number:02d}"
        lessons = sorted(week_dir.glob("day-*.md"))
        assert len(lessons) == 7
        for path in lessons:
            text = path.read_text(encoding="utf-8")
            assert "**Session target:** 90 minutes" in text, path
            plan = text.split("## 90-minute session plan", 1)[1].split("\n## ", 1)[0]
            minutes = [
                int(match.group(1))
                for line in plan.splitlines()
                if (match := re.match(r"^\| [^|]+ \| (\d+) \|", line))
            ]
            assert minutes, path
            assert sum(minutes) == 90, (path, minutes)
            if path.name == "day-07.md":
                assert minutes == [30, 30, 15, 15], path
            else:
                assert minutes == [30, 45, 15], path
            assert text.count("## Assigned lecture and learning resources") == 1, path
            resources = text.split("## Assigned lecture and learning resources", 1)[1]
            assert len(re.findall(r"\[[^\]]+\]\(https://[^)]+\)", resources)) >= 5, path
            practical = re.search(
                r"^## \d+\. Practical (?:task|capstone)[^\n]*\n(.*?)^## Acceptance criteria",
                text,
                re.M | re.S,
            )
            assert practical is not None, path
            steps = re.findall(r"^### Step \d+", practical.group(1), re.M)
            assert len(steps) >= 5, path
            assert "Checkpoint" in text, path
            assert "## Deliverables" in text, path
            assert "## Acceptance criteria" in text, path
            assert "## Evidence to submit" in text, path
            assert "## Reflection" in text, path


def test_weeks_8_and_9_supporting_docs_and_templates_match_the_revision() -> None:
    expected = {
        8: {
            "week_label": "Week 8",
            "topic_label": "Understanding an Unfamiliar Codebase",
            "supported_terms": ["httpx", "investigation", "test"],
            "template": "investigation-report-template.md",
            "template_terms": [
                "Commit SHA inspected",
                "Architecture map",
                "Execution trace",
                "Test map",
                "Debugging / reproduction investigation",
                "Contribution shortlist",
                "Handoff test",
            ],
            "resource_urls": [
                "https://github.com/encode/httpx",
                "https://github.com/encode/httpx/blob/master/docs/contributing.md",
                "https://www.python-httpx.org/",
            ],
        },
        9: {
            "week_label": "Week 9",
            "topic_label": "From Issue to Open-Source Contribution",
            "supported_terms": ["httpx", "contribution", "review"],
            "templates": {
                "issue-assessment-template.md": [
                    "Five-candidate screening",
                    "proceed",
                    "ask first",
                    "defer",
                    "Snapshot commit SHA",
                ],
                "reproduction-template.md": [
                    "Given / When / Then",
                    "Earliest divergence",
                    "Expected result",
                    "Actual result",
                ],
                "pull-request-template.md": [
                    "SIMULATION / DRAFT LABEL",
                    "Summary",
                    "Motivation",
                    "Implementation",
                    "Testing and validation",
                    "Risks / limitations",
                    "Related issue",
                ],
            },
            "resource_urls": [
                "https://github.com/encode/httpx",
                "https://github.com/encode/httpx/blob/master/docs/contributing.md",
                "https://github.com/encode/httpx/blob/master/.github/PULL_REQUEST_TEMPLATE.md",
                "https://docs.pytest.org/en/stable/",
            ],
        },
    }
    for week_number, spec in expected.items():
        week_dir = CONTENT_DIR / "weeks" / f"week-{week_number:02d}"
        for name in ("overview.md", "README.md", "revision.md"):
            text = (week_dir / name).read_text(encoding="utf-8")
            header = text[:300]
            assert spec["week_label"] in header, (week_number, name)
            assert spec["topic_label"] in header, (week_number, name)
            if name in ("overview.md", "README.md"):
                for term in spec["supported_terms"]:
                    assert term in text.lower(), (week_number, name, term)
            assert "stackoverflow.com/help/minimal-reproducible-example" not in text

        if "template" in spec:
            template_text = (week_dir / spec["template"]).read_text(encoding="utf-8")
            for term in spec["template_terms"]:
                assert term in template_text, (week_number, spec["template"], term)
        else:
            for template_name, terms in spec["templates"].items():
                template_text = (week_dir / template_name).read_text(encoding="utf-8")
                for term in terms:
                    assert term in template_text, (
                        week_number,
                        template_name,
                        term,
                    )

        resources = (week_dir / "resources.md").read_text(encoding="utf-8")
        assert resources.startswith(f"# Week {week_number} ")
        assert "](https://" in resources
        for url in spec["resource_urls"]:
            assert f"]({url})" in resources, (week_number, url)

        for path in [*sorted(week_dir.glob("day-*.md")), week_dir / "resources.md"]:
            text = path.read_text(encoding="utf-8")
            assert "](http://" not in text, path
            assert (
                "stackoverflow.com/help/minimal-reproducible-example" not in text
            ), path
            assert re.search(r"\[[^\]]+\]\(https://[^)]+\)", text), path
