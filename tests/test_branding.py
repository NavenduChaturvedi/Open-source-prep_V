"""Check the rendered identity without contacting a live learning workspace."""

import json
import re
from urllib.parse import urljoin

from test_account import FakeSupabase, _login, _make_app


def test_lumora_page_shells(content_pack, tmp_path):
    cloud = FakeSupabase()
    cloud.add_user("learner@example.test", "fixture-password")
    _, client, _ = _make_app(content_pack, tmp_path, server=cloud)
    signin = client.get("/").get_data(as_text=True)
    assert "<title>Sign in · LUMORA</title>" in signin
    assert "Your space. Your journey. Your growth." in signin
    assert 'id="signin-form"' in signin
    assert _login(client, "learner@example.test", "fixture-password").status_code == 200
    for path in (
        "/", "/curriculum", "/weeks/1", "/activities/demo", "/quizzes/demo",
        "/progress", "/question-banks", "/question-banks/demo", "/shared", "/settings",
    ):
        page = client.get(path)
        assert page.status_code == 200, path
        html = page.get_data(as_text=True)
        assert re.search(r"<title>[^<]+LUMORA</title>", html), path
        assert 'aria-label="LUMORA home"' in html
        assert 'id="signin-form"' not in html
        assert "GSoC Academy" not in html  # Titles arrive separately via the API.


def test_brand_links_and_manifest(content_pack, tmp_path):
    _, client, _ = _make_app(content_pack, tmp_path, server=FakeSupabase())
    html = client.get("/").get_data(as_text=True)
    assets = set(re.findall(r'/static/brand/[^"]+', html))
    assert "/static/brand/favicon.svg" in assets
    assert "/static/brand/social.png" in assets
    manifest = "/static/brand/site.webmanifest"
    assert manifest in assets
    data = json.loads(client.get(manifest).data)
    assert data["name"] == "LUMORA"
    assert {icon["sizes"] for icon in data["icons"]} == {"192x192", "512x512"}
    assets.update(urljoin(manifest, icon["src"]) for icon in data["icons"])
    for path in assets:
        with client.get(path) as response:
            assert response.status_code == 200 and response.data, path
