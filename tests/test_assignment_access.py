"""Exercise Flask, real account sessions and cloud adapters with synthetic HTTP responses."""
from contextlib import closing
from unittest.mock import patch

import pytest

from academy import account, db, outbox
from academy.sync.client import SyncPermissionError
from test_account import FakeSupabase, _login, _make_app

P = "11111111-1111-4111-8111-111111111111"
Q = "22222222-2222-4222-8222-222222222222"
BASE = f"/api/programmes/{P}"
OTHER = f"/api/programmes/{Q}"


class LearningCloud(FakeSupabase):
    def __init__(self):
        super().__init__()
        self.progress = {}
        self.attempts = {}

    def _rest(self, request, path, query, body):
        uid = self._user_for_bearer(request)
        if uid is None:
            return self._json(401, {})
        pid = query.get("programme_id", "").removeprefix("eq.")
        if path == "/rest/v1/rpc/get_learner_assigned_programmes":
            return self._json(200, [{"id": p} for p in sorted(self.assignments[uid])])
        if path == "/rest/v1/programme_weeks":
            return self._json(200, [{"id": pid, "week_number": 1, "status": "ready",
                                     "title": "Week", "theme": "", "objectives": []}])
        if path == "/rest/v1/activities":
            return self._json(200, [
                {"id": pid + key, "activity_key": key, "week_id": pid, "day_number": 1,
                 "title": key, "activity_type": key} for key in ("exercise", "quiz")
            ])
        if path == "/rest/v1/activity_progress":
            if request.method == "POST":
                if body["owner_id"] != uid:
                    return self._json(403, {})
                self.progress[uid, body["activity_id"]] = body
                return self._json(201, [body])
            assert query["owner_id"] == f"eq.{uid}"
            return self._json(200, [row for (owner, _), row in self.progress.items()
                                    if owner == uid and row["completed"]])
        if path == "/rest/v1/curriculum_quizzes":
            return self._json(200, [{"id": pid + "review", "activity_id": pid + "quiz",
                                     "quiz_key": "review", "title": "Review", "pass_percentage": 70}])
        if path == "/rest/v1/rpc/get_curriculum_quiz":
            return self._json(200, {
                "title": "Review", "id": body["p_quiz_id"], "activity_id": "quiz",
                "pass_percentage": 70, "answers": "private", "questions": [{
                    "id": "q", "question_type": "single_choice", "points": 1, "prompt": "Pick",
                    "answer": "private", "explanation": "private",
                    "options": [{"id": "a", "text": "One", "correct": True}],
                }],
            })
        if path == "/rest/v1/rpc/submit_curriculum_quiz_attempt":
            key = (uid, body["p_quiz_id"])
            attempt = {"id": str(len(self.attempts)), "answers": body["p_answers"]}
            self.attempts.setdefault(key, []).append(attempt)
            return self._json(200, attempt)
        if path == "/rest/v1/rpc/list_curriculum_quiz_attempts":
            return self._json(200, self.attempts.get((uid, body["p_quiz_id"]), []))
        if path == "/rest/v1/curriculum_quiz_attempts":
            assert query["owner_id"] == f"eq.{uid}"
            assert "answers" not in query["select"]
            return self._json(200, [
                dict(row, quiz_id=quiz_id)
                for (owner, quiz_id), attempts in self.attempts.items()
                if owner == uid and quiz_id in query["quiz_id"]
                for row in attempts
            ])
        return super()._rest(request, path, query, body)


@pytest.fixture
def learners(content_pack, tmp_path):
    cloud = LearningCloud()
    clients = []
    for name in ("one", "two"):
        email = name + "@example.test"
        uid = cloud.add_user(email, "fixture-password")
        cloud.assignments[uid] = {P, Q} if name == "one" else {P}
        app, client, database = _make_app(content_pack, tmp_path, server=cloud,
                                          db_path=tmp_path / (name + ".sqlite3"))
        login = _login(client, email, "fixture-password")
        assert login.status_code == 200
        client.environ_base["HTTP_X_CSRF_TOKEN"] = login.get_json()["csrf_token"]
        clients.append((client, uid, database))
    return cloud, *clients


def test_summary_history_and_reader_request_budget(learners):
    cloud, (a, uid, _), (b, _, _) = learners
    cloud.attempts[uid, P + "review"] = [{"score": 1, "passed": True, "answers": "private"}]
    cloud.attempts[uid, Q + "review"] = [{"score": 2}]
    route = BASE + "/programme?view=summary&history=scores"
    cloud.requests.clear()
    result = a.get(route)
    assert result.status_code == 200
    assert b"private" not in result.data
    assert [row["score"] for row in result.get_json()["quiz_history"]["review"]] == [1]
    assert len([r for r in cloud.requests if r["path"].endswith("/programmes")]) == 1
    assert len([r for r in cloud.requests if r["path"].endswith("/curriculum_quiz_attempts")]) == 1
    assert all("body_markdown" not in r["query"].get("select", "") for r in cloud.requests)
    assert b.get(route).get_json()["quiz_history"] == {"review": []}
    assert b.get(OTHER + "/programme?view=summary&history=scores").status_code == 404
    cloud.requests.clear()
    activity = a.get(BASE + "/activities/exercise?context=week").get_json()
    assert activity["week_context"]["days"][0]["activities"][0]["id"] == "exercise"
    bodies = [r["query"] for r in cloud.requests if "body_markdown" in r["query"].get("select", "")]
    assert len(bodies) == 1 and bodies[0]["activity_key"] == "eq.exercise"


def test_progress_start_dates_and_history_follow_account_and_assignment(learners):
    cloud, (a, uid, _), (b, _, _) = learners
    assert a.get("/api/programmes").get_json()["count"] == 2
    assert a.get(BASE + "/programme").get_json()["programme_id"] == P
    assert b.get("/api/programmes").get_json()["programmes"] == [{"id": P}]
    date = {"start_date": "2027-01-09"}
    assert a.put(BASE + "/settings/start-date", json=date).get_json() == date
    activity = "/activities/exercise"
    assert a.post(BASE + activity + "/complete").get_json()["completed"] is True
    assert a.get(BASE + activity).get_json()["completed"] is True
    quiz = a.get(BASE + "/quizzes/review")
    assert quiz.status_code == 200
    for forbidden in (b"private", b'"answer"', b'"answers"', b'"correct"', b'"explanation"'):
        assert forbidden not in quiz.data
    assert quiz.get_json()["questions"][0]["type"] == "single_choice"
    history = "/quizzes/" + quiz.get_json()["id"] + "/attempts"
    result = a.post(BASE + history, json={"answers": {"q": "a"}})
    assert result.status_code == 201
    for client, url in ((a, OTHER), (b, BASE)):
        assert client.get(url + activity).get_json()["completed"] is False
        assert client.get(url + "/settings/start-date").get_json() == {"start_date": None}
        assert client.get(url + history).get_json()["attempts"] == []

    cloud.assignments[uid].remove(P)
    assert a.get(BASE + history).status_code == 404
    assert a.delete(BASE + activity + "/complete").status_code == 404
    cloud.assignments[uid].add(P)
    assert a.get(BASE + "/settings/start-date").get_json() == date
    assert a.get(BASE + history).get_json()["attempts"] == [result.get_json()]
    assert a.get(BASE + activity).get_json()["completed"] is True
    assert a.delete(BASE + activity + "/complete").status_code == 200
    assert a.get(BASE + activity).get_json()["completed"] is False


def test_all_curriculum_routes_require_session_selection_and_assignment(learners):
    cloud, _, (client, _, _) = learners
    guest = client.application.test_client()
    routes = [
        ("GET", path) for path in (
            "/programme", "/weeks/1", "/days/1", "/activities/exercise", "/today",
            "/catch-up", "/settings/start-date", "/projects", "/projects/x",
            "/quizzes/review", "/quizzes/review/attempts", "/attempts/x",
        )
    ] + [
        ("PUT", "/settings/start-date"), ("POST", "/activities/exercise/complete"),
        ("DELETE", "/activities/exercise/complete"), ("POST", "/quizzes/review/attempts"),
    ]
    cloud.requests.clear()
    for method, suffix in routes:
        assert guest.open(BASE + suffix, method=method).status_code == 401
        missing = client.open("/api" + suffix, method=method)
        assert missing.status_code == 400, suffix
        assert missing.get_json()["error"]["code"] == "programme_selection_required"
        denied = client.open(OTHER + suffix, method=method)
        assert denied.status_code == 404, suffix
        assert denied.get_json()["error"]["code"] == "programme_not_found"
    assert client.get(OTHER).status_code == 404
    assert {r["path"] for r in cloud.requests} == {"/rest/v1/learner_curriculum_assignments"}
    assert not cloud.attempts and not cloud.progress and not cloud.start_dates


def test_bound_outbox_and_visibility(learners):
    cloud, (client, uid, database), (_, other, _) = learners
    visibility = BASE + "/visibility"
    shared = f"/api/shared/programmes/{P}/visibility"
    status = "/api/internal/outbox?programme_id=" + P
    body = {"shared": True, "connection_id": "fixture"}
    guest = client.application.test_client()
    assert guest.get(status).status_code == 401
    for url in (visibility, shared):
        assert guest.put(url, json=body).status_code == 401
        assert client.put(url, json=body, headers={"X-CSRF-Token": ""}).status_code == 403
    for url in ("/api/visibility", "/api/shared/visibility"):
        assert client.put(url).get_json()["error"]["code"] == "programme_selection_required"
    for query in ("", "?programme_id=", "?programme_id=%20"):
        assert client.get("/api/internal/outbox" + query).status_code == 400
    assert client.get(status + "&programme_id=" + Q).status_code == 400
    assert client.get("/api/internal/outbox?programme_id=gsoc-academy").status_code == 409

    with closing(db.connect(database)) as conn:
        conn.execute("UPDATE programmes SET cloud_programme_id=? WHERE id='gsoc-academy'", (P,))
        conn.commit()
        with patch.object(account.AccountService, "set_shared_visibility") as remote:
            for reason, expected in (("unassigned", 404), ("mismatch", 403)):
                if reason == "unassigned":
                    cloud.assignments[uid].remove(P)
                else:
                    cloud.assignments[uid].add(P)
                    conn.execute("UPDATE sync_state SET value=? WHERE key='cloud_user_id'", (other,))
                    conn.commit()
                assert client.get(status).status_code == expected
                assert client.put(visibility, json={"shared": True}).status_code == expected
                assert client.put(shared, json=body).status_code == expected
                remote.assert_not_called()
                assert not outbox.is_programme_shared(conn, "gsoc-academy")
            conn.execute("UPDATE sync_state SET value=? WHERE key='cloud_user_id'", (uid,))
            conn.commit()
            remote.side_effect = SyncPermissionError()
            assert client.put(shared, json=body).status_code == 403
            assert not outbox.is_programme_shared(conn, "gsoc-academy")
            remote.side_effect = None
            remote.return_value = {"shared": True}
            assert client.put(shared, json=body).status_code == 200
            remote.assert_called_with(uid, programme_id=P, connection_id="fixture", shared=True)
            assert outbox.is_programme_shared(conn, "gsoc-academy")
            assert client.put("/api/programmes/gsoc-academy/visibility",
                              json={"shared": False}).status_code == 200
            assert not outbox.is_programme_shared(conn, "gsoc-academy")
            with patch.object(outbox, "outbox_summary", wraps=outbox.outbox_summary) as summary:
                assert client.get(status).get_json()["total"] == 0
                assert summary.call_args.kwargs == {"programme_id": "gsoc-academy"}


@pytest.mark.parametrize("method", ["POST", "DELETE"])
def test_assignment_admin_contract_with_login(learners, method, monkeypatch):
    _, (admin, uid, _), (learner, other, _) = learners
    path = "/api/admin/assignments"
    data = {"owner_id": other, "programme_id": Q}
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    for client in (admin, learner):
        client.application.config["ADMIN_USER_IDS"] = uid
    with patch("academy.account.httpx.Client") as transport:
        guest = admin.application.test_client()
        assert guest.open(path, method=method, json=data).status_code == 401
        assert learner.open(path, method=method, json={**data, "owner_id": uid}).status_code == 403
        missing = admin.open(path, method=method, json={"owner_id": other})
        assert missing.status_code == 400
        assert missing.get_json()["error"]["code"] == "programme_selection_required"
        assert admin.open(path, method=method, json=data).status_code == 503
        transport.assert_not_called()
