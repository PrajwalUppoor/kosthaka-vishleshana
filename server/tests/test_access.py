"""What a stranger, another web site or another computer can and cannot reach."""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from jyotish import __main__ as launcher
from jyotish.api.access import Access, Limiter, access_from_environment
from jyotish.api.app import create_app
from jyotish.storage.people import SqlitePeople

SITE = "chart.example"


@pytest.fixture
def app(tmp_path):
    (tmp_path / "index.html").write_text("<p>app</p>")
    return create_app(SqlitePeople(tmp_path / "library.db"), tmp_path, Access((SITE,), True))


@pytest.fixture
def visitor(app):
    return TestClient(app, base_url=f"https://{SITE}")


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in ("JYOTISH_HOST", "RENDER_EXTERNAL_HOSTNAME", "JYOTISH_TIMEZONE", "PORT", "JYOTISH_DATABASE_URL", "JYOTISH_DATA_DIR"):
        monkeypatch.delenv(name, raising=False)


def test_a_stranger_sees_the_app_but_no_saved_people(visitor):
    assert visitor.get("/").status_code == visitor.get("/api/v1/meta").status_code == 200
    assert "strict-transport-security" in visitor.get("/").headers
    for method, path in (("GET", ""), ("POST", ""), ("GET", "/x"), ("PUT", "/x"), ("DELETE", "/x"), ("GET", "/x/chart"),
                         ("GET", "/x/reading"), ("GET", "/x/timeline"), ("GET", "/x/day")):
        body = {"json": {}} if method in ("POST", "PUT") else {}
        assert visitor.request(method, f"/api/v1/people{path}", **body).status_code in (401, 422), (method, path)
    assert visitor.get("/api/v1/match?bride=a&groom=b").status_code == 401
    assert visitor.get("/openapi.json").text == "<p>app</p>"  # no map of the API


def test_health_check_needs_no_host_name(app):
    reply = TestClient(app, base_url="http://10.0.0.1").get("/healthz")
    assert (reply.status_code, reply.text) == (200, "ok")


def test_other_host_names_are_refused(app):
    assert TestClient(app, base_url="https://evil.example").get("/").status_code == 400


@pytest.mark.parametrize("headers", [{"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"}, {"Sec-Fetch-Site": "none"},
                                     {"Origin": "https://evil.example"}, {"Origin": "null"}])
def test_another_site_cannot_make_changes_through_a_signed_in_browser(visitor, headers):
    for method, path in (("POST", "account/sign-in"), ("POST", "account"), ("DELETE", "people/x"), ("PUT", "people/x")):
        assert visitor.request(method, f"/api/v1/{path}", headers=headers).status_code == 403
    assert visitor.post("/api/v1/account/sign-out", headers={"Sec-Fetch-Site": "same-origin", "Origin": f"https://{SITE}"}).status_code == 204


def test_the_limiter_counts_only_recent_tries():
    at = [0.0]
    limiter = Limiter(lambda: at[0])
    for _ in range(3):
        limiter.check("a", 3, 60)
        limiter.add("a", 60)
    limiter.check("b", 3, 60)
    with pytest.raises(HTTPException, match="429"):
        limiter.check("a", 3, 60)
    at[0] = 60
    limiter.check("a", 3, 60)


def test_a_home_computer_stays_local():
    assert access_from_environment() == Access(("127.0.0.1", "localhost"), False)


def test_launcher_listens_widely_only_when_online(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(launcher.uvicorn, "run", lambda app, host, port: calls.append((host, port)))
    monkeypatch.setattr(sys, "argv", ["jyotish"])
    launcher.main()
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", SITE)
    monkeypatch.setenv("PORT", "10000")
    launcher.main()
    assert calls == [("127.0.0.1", 8300), ("0.0.0.0", 10000)]


def test_today_follows_the_chosen_time_zone(monkeypatch):
    from jyotish.api.app import on_date
    for zone in ("Pacific/Kiritimati", "Pacific/Pago_Pago"):  # 25 hours apart, so never the same date
        monkeypatch.setenv("JYOTISH_TIMEZONE", zone)
        assert on_date(None) == datetime.now(ZoneInfo(zone)).date()
