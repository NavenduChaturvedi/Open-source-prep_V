"""Convert the verified End-term pack into insert-only Academy rows. No network access."""
import json
import uuid
from pack import load

KEY = "iitm-mad1-dbms-endterm-2027-01-10"
PID = str(uuid.uuid5(uuid.NAMESPACE_URL, KEY))
VERSION = "endterm-2027-v1"


def uid(name):
    return str(uuid.uuid5(uuid.UUID(PID), name))


def build(path, owner):
    course, data = load(path)
    if course["curriculum_id"] != KEY or str(uuid.UUID(owner)) != owner:
        raise ValueError("Unexpected course or user")
    common = dict(owner_id=owner, programme_id=PID)
    programme = dict(id=PID, owner_id=owner, client_key=KEY, title="End-term prep · MAD1 + DBMS",
        description="11 days · 55 focused hours · Exam 10 January 2027 · Generated practice sets",
        total_days=11, total_activities=60, days_per_week=7, daily_minutes=300, content_version=VERSION)
    weeks, activities, quizzes, sets = [], [], [], []
    for n, title in enumerate(("Foundations and problem solving", "Revision and timed rehearsals"), 1):
        weeks.append(dict(**common, id=uid("week"+str(n)), week_number=n, status="ready",
                          title=title, theme="MAD1 + DBMS", objectives=[]))

    def add_quiz(key, title, ids, day, minutes, activity=None):
        quiz_id = uid("quiz/"+key)
        quizzes.append(dict(**common, id=quiz_id, quiz_key=key, activity_id=activity,
                            title=title, pass_percentage=70, content_version=VERSION))
        questions, grading = [], {}
        for qid in ids:
            q = data["questions"][qid]
            kind = q["kind"]
            if kind == "comprehension_parent":
                continue
            answer = data["answers"][qid]
            a = answer["answer"]
            value = {"mcq": lambda: a["option_ids"][0], "msq": lambda: a["option_ids"],
                     "nat": lambda: a["value"], "sql": lambda: a["reference_query"]}[kind]()
            grading[qid] = dict(kind=kind, value=value, tolerance=a.get("tolerance", 0),
                                explanation=answer["explanation_md"])
            prompt = q["stem_md"]
            if q["parent_id"]:
                prompt = data["questions"][q["parent_id"]]["stem_md"]+"\n\n"+prompt
            questions.append(dict(id=qid, prompt=prompt, points=int(kind!="sql"),
                question_type={"mcq":"single_choice","msq":"multi_choice","nat":"numeric","sql":"sql"}[kind],
                options=[dict(id=o["id"], text=o["text_md"]) for o in q["options"] or []]))
        if not any(q["points"] for q in questions) or len(questions)!=len(grading):
            raise ValueError(key)
        sets.append(dict(quiz_id=quiz_id, questions=questions, grading=grading, day_number=day, minutes=minutes))

    labels = {"spaced_review":"Spaced recall", "error_log":"Error log",
              "supplied_assessment":"Daily practice", "timed_rehearsal":"Timed rehearsal",
              "review":"Correct missed questions"}
    lessons = data["lessons"]
    for day, d in enumerate(data["days"],1):
        names = []
        for s in d["sessions"]:
            if s["type"] == "lesson_and_practical":
                names.append(lessons[s["lesson_ids"][0]]["title"].split(" — ")[-1])
        for index,s in enumerate(d["sessions"],1):
            key, kind = s["session_id"], s["type"]
            label = s["course"] if s["course"]!="both" else "MAD1 + DBMS"
            body = s["work"]
            typ = "review"
            if kind=="lesson_and_practical":
                typ = "lesson"
                lid = s["lesson_ids"][0]
                lesson = lessons[lid]
                title = label+" · "+lesson["title"]
                add_quiz(lid, title+" practice", lesson["ids"], day, 0)
                body += "\n\n"+lesson["text"]+"\n\n## Practice\n[Open this lesson’s practice set](/quizzes/"+lid+")"
            else:
                title = label+" · "+labels[kind]
                if s.get("question_ids"):
                    typ = "quiz"
                    add_quiz(key, title+" · Day "+str(day), s["question_ids"], day, s["minutes"], uid(key))
                elif kind=="error_log":
                    body += "\n\n"+data["revision"][2]
                elif kind=="review":
                    body += "\n\n"+data["revision"][int(label=="DBMS")]
                elif kind=="spaced_review":
                    body += "\n\n"+"\n".join("- ["+lessons[l]["title"]+"](/quizzes/"+l+")" for l in s["lesson_ids"])
            activities.append(dict(**common, id=uid(key), week_id=weeks[(day-1)//7]["id"],
                activity_key=key, day_number=day, title=title, activity_type=typ,
                estimated_minutes=s["minutes"], body_markdown=body,
                references_json=[{"session_order":index}],day_title=" · ".join(names) or "Final rehearsals",
                day_goal=d["date"]+" · "+d["break_guidance"]))
    if [len(activities),len(sets),sum(len(s["questions"]) for s in sets if not s["minutes"])] != [60,36,360]:
        raise ValueError("Incomplete curriculum")
    return {"public.programmes":[programme], "public.programme_weeks":weeks,
            "public.activities":activities, "public.curriculum_quizzes":quizzes,
            "private.endterm_sets":sets,
            "public.learner_curriculum_assignments":[common],
            "public.learner_programme_settings":[dict(**common,start_date=course["study_start"])]}


def inserts(rows):
    # Explicit columns preserve server defaults. Course text is a JSON literal, never SQL.
    for table,batch in rows.items():
        cols = ",".join(batch[0])
        literal = json.dumps(batch, ensure_ascii=False, separators=(",", ":"))
        if "$academy$" in literal:
            raise ValueError("Invalid delimiter")
        yield (f"insert into {table} ({cols}) select {cols} from "
               f"jsonb_populate_recordset(null::{table},$academy${literal}$academy$::jsonb);")
