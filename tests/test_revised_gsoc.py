import re
from pathlib import Path
from zipfile import ZipFile

from academy.content import load_programme
from academy.revised_gsoc import PACK, present


def test_revised_lessons_cover_existing_cloud_activities():
    course = load_programme(Path(__file__).resolve().parents[1] / "content")
    rows = [
        dict(activity_key=a.id, day_number=a.day, activity_type=a.type, id=a.id)
        for a in course.activities
    ]
    result = present({
        "programme": {"id": "course"},
        "weeks": [{"week_number": w.week} for w in course.weeks],
        "activities": rows,
    })
    assert len(result["weeks"]) == 10
    assert len(result["activities"]) == 219
    lessons = {a["id"]: a["body_markdown"] for a in result["activities"]
               if a["activity_type"] == "lesson"}
    assert len(lessons) == 70
    assert sum("## Optional lecture" in body for body in lessons.values()) == 8
    assert "## Optional lecture" not in lessons["w01-d01-lesson"]
    for body in lessons.values():
        for heading in ("Try it yourself", "If you get stuck", "Check your work", "Before you move on", "Answer"):
            assert body.count("## " + heading) == 1
    for week in result["weeks"]:
        resources = week["resources_markdown"]
        assert ".md)" not in resources
        assert len(set(re.findall(r"/activities/([\w-]+)", resources)) & lessons.keys()) == 7
    with ZipFile(PACK) as archive:
        assert archive.testzip() is None
        assert {"worksheet.md", "labs/taskforge-lab/.gitignore", "labs/practice/check.py",
                "weeks/week-03/templates/repository-dossier.md"} <= set(archive.namelist())
