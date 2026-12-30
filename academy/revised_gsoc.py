"""Present the 2027 lessons over Vaishnavi's existing cloud activity IDs."""

import json
import re
from functools import cache
from pathlib import Path
from zipfile import ZipFile

from .migrations import DEFAULT_PROGRAMME_ID


PACK = Path(__file__).resolve().parents[1] / "content" / "gsoc-2027.zip"
LEARNER = "c2734f88-6b53-482a-8b51-6ecdef868dc9"
ORDER = ("lesson", "exercise", "review", "quiz")


def applies(user_id, programme):
    return user_id == LEARNER and programme.get("client_key") == DEFAULT_PROGRAMME_ID


def metadata(programme):
    return dict(programme, total_days=70, total_activities=219,
                description="10 weeks from your first PowerShell command to an open-source contribution.")


@cache
def _edition():
    days = {}
    weeks = {}
    with ZipFile(PACK) as archive:
        def read(path):
            return archive.read(path).decode("utf-8").strip()

        for entry in json.loads(read("manifest.json")):
            number = entry["global_day"]
            lesson = read(entry["file"])
            practice = lesson[lesson.index("## Try it yourself"):]
            review = practice[practice.index("## Before you move on"):]
            days[number] = {
                "title": entry["title"], "topic": entry["topic"],
                "lesson": lesson, "exercise": practice, "review": review,
                "key": next(a["id"] for a in entry["activities"] if a["type"] == "lesson"),
            }

        for week in range(1, 11):
            folder = f"weeks/week-{week:02d}"
            overview = read(f"{folder}/overview.md").split("## This week")[0].strip()
            title, intro = overview.split("\n\n", 1)
            resources = "\n\n".join([intro, read(f"{folder}/revision.md"),
                                       read(f"{folder}/resources.md")])
            first = (week - 1) * 7
            resources = re.sub(
                r"\]\(day-0([1-7])\.md\)",
                lambda m: f"](/activities/{days[first + int(m[1])]['key']})",
                resources,
            )
            weeks[week] = {
                "guided_practice": True,
                "title": title.removeprefix("# "),
                "theme": intro.split("\n\n")[0],
                "objectives": [days[first + i]["title"] for i in range(1, 8)],
                "resources_markdown": resources,
            }
    return days, weeks


def present(curriculum, *, include_bodies=True):
    days, weeks = _edition()
    programme = metadata(curriculum["programme"])
    download = f"[Download labs, worksheet and course files (ZIP)](/api/programmes/{programme['id']}/materials)"
    visible_weeks = []
    for row in curriculum["weeks"]:
        if row["week_number"] in weeks:
            week = {**row, **weeks[row["week_number"]]}
            week["resources_markdown"] = download + "\n\n" + week["resources_markdown"]
            visible_weeks.append(week)

    activities = []
    for row in curriculum["activities"]:
        day = days.get(row["day_number"])
        if not day:
            continue  # Weeks 11 and 12 were empty outlines.
        item = dict(row, day_title=day["title"], day_goal=day["topic"])
        kind = row["activity_type"]
        if kind != "quiz":
            prefix = {"lesson": "", "exercise": "Practice · ", "review": "Review · "}[kind]
            item.update(title=prefix + day["title"], body_markdown=day[kind] + "\n\n" + download if include_bodies else None)
        activities.append(item)
    activities.sort(key=lambda a: (a["day_number"], ORDER.index(a["activity_type"])))
    programme["total_activities"] = len(activities)
    return dict(curriculum, programme=programme, weeks=visible_weeks, activities=activities)
