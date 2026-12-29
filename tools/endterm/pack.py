"""Read the supplied course as data only."""
import hashlib
import json
import re
import zipfile


def load(path):
    with zipfile.ZipFile(path) as z:
        files = {i.filename.removeprefix("MAD1_DBMS_ENDTERM/"): z.read(i)
                 for i in z.infolist() if not i.is_dir()}


    def read(path):
        return files[path].decode("utf-8-sig")


    def obj(path):
        return json.loads(read(path))


    manifest = obj("manifest.json")["files"]
    if files.keys() != set(manifest) | {"manifest.json"}:
        raise ValueError("Unexpected archive contents")
    for path, item in manifest.items():
        if hashlib.sha256(files[path]).hexdigest() != item["sha256"]:
            raise ValueError(path)

    course = obj("curriculum.json")
    days = [obj(path) for path in course["schedule_paths"]]
    lessons, questions, answers = {}, {}, {}
    for path in sorted(files):
        if not re.fullmatch(r"courses/(MAD1|DBMS)/lessons/w\d+.json", path):
            continue
        lesson = obj(path)
        text = read(lesson["content_path"])
        # The interactive exercise replaces relative links to raw question/key files.
        text = re.sub(r"(?m)^.*\]\(\.\./.*?\.json\).*$", "", text)
        records = obj(lesson["practice_prompt_path"])["records"]
        lessons[lesson["lesson_id"]] = dict(title=lesson["title"], course=lesson["course"],
            week=lesson["week"], text=text, ids=[q["question_id"] for q in records])
        for q in records:
            questions[q["question_id"]] = {k: q.get(k) for k in
                ("stem_md", "options", "parent_id", "kind", "course", "week")}
        for a in obj(lesson["practice_answer_path"])["records"]:
            answers[a["question_id"]] = {k: a.get(k) for k in ("answer", "hint_md", "explanation_md")}

    assert len(lessons) == 24 and len(questions) == 384 and questions.keys() == answers.keys()
    assert len(days) == 11 and sum(d["focused_minutes"] for d in days) == 3300
    for day in days:
        assert sum(s["minutes"] for s in day["sessions"]) == day["focused_minutes"]
        for session in day["sessions"]:
            assert set(session.get("lesson_ids", [])) <= lessons.keys()
            assert set(session.get("question_ids", [])) <= questions.keys()
            if session.get("question_ids"):
                for row in obj(session["answer_path"])["answers"]:
                    assert answers[row["question_id"]]["answer"] == row["answer"]
    for key, q in questions.items():
        assert not q["parent_id"] or q["parent_id"] in questions
        if q["kind"] in ("mcq", "msq"):
            assert set(answers[key]["answer"]["option_ids"]) <= {o["id"] for o in q["options"]}

    data = dict(days=days, lessons=lessons, questions=questions, answers=answers,
                revision=[read(path) for path in course["revision_paths"]],
                resources=obj(course["resource_path"])["resources"],
                lab={p[15:]: read(p) for p in files if p.startswith("activities/lab/")})
    return course, data
