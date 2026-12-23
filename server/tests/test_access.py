"""The app holds birth details, so nothing may be reachable online without the password."""
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from jyotish import __main__ as launcher
from jyotish.api.access import Access, access_from_environment
from jyotish.api.app import create_app
from jyotish.storage.people import SqlitePeople

SITE, PASSWORD = "chart.example", "correct horse battery"


@pytest.fixture
def app(tmp_path):
    (tmp_path / "index.html").write_text("<p>app</p>")
    return create_app(SqlitePeople(tmp_path / "library.db"), tmp_path, Access((SITE,), PASSWORD))


@pytest.fixture
def visitor(app):
    return TestClient(app, base_url=f"https://{SITE}")


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in ("JYOTISH_HOST", "RENDER_EXTERNAL_HOSTNAME", "JYOTISH_PASSWORD", "JYOTISH_TIMEZONE", "PORT", "JYOTISH_DATABASE_URL",
                 "JYOTISH_DATA_DIR"):
        monkeypatch.delenv(name, raising=False)


@pytest.mark.parametrize("path", ["/", "/people/abc", "/api/v1/people", "/api/v1/meta", "/api/v1/places?q=a", "/openapi.json", "/healthz/"])
def test_every_page_needs_the_password(visitor, path):
    reply = visitor.get(path)
    assert reply.status_code == 401 and reply.headers["www-authenticate"].startswith("Basic")
    assert "app" not in reply.text


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
def test_every_method_needs_the_password(visitor, method):
    assert visitor.request(method, "/api/v1/people").status_code == 401


@pytest.mark.parametrize("header", ["", "Basic", "Basic !!!", "Basic YQ==", "Bearer correct horse battery", "Basic YTo="])
def test_broken_sign_in_is_refused(visitor, header):
    assert visitor.get("/api/v1/people", headers={"Authorization": header}).status_code == 401


def test_only_the_right_password_opens_it(visitor):
    assert visitor.get("/api/v1/people", auth=("me", PASSWORD + "x")).status_code == 401
    reply = visitor.get("/api/v1/people", auth=("anyone", PASSWORD))
    assert reply.status_code == 200 and "strict-transport-security" in reply.headers


def test_health_check_needs_no_password_or_host_name(app):
    reply = TestClient(app, base_url="http://10.0.0.1").get("/healthz")
    assert (reply.status_code, reply.text) == (200, "ok")


def test_other_host_names_are_refused_even_with_the_password(app):
    assert TestClient(app, base_url="https://evil.example").get("/", auth=("me", PASSWORD)).status_code == 400


def test_another_site_cannot_make_changes_with_a_signed_in_browser(visitor):
    for site in ("cross-site", "same-site", "none"):
        assert visitor.delete("/api/v1/people/x", auth=("me", PASSWORD), headers={"Sec-Fetch-Site": site}).status_code == 403
    assert visitor.delete("/api/v1/people/x", auth=("me", PASSWORD), headers={"Sec-Fetch-Site": "same-origin"}).status_code == 404


def test_a_home_computer_stays_local(monkeypatch):
    assert access_from_environment() == Access(("127.0.0.1", "localhost"), None)


@pytest.mark.parametrize("password", [None, "", "short"])
def test_it_will_not_start_online_without_a_real_password(monkeypatch, password):
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", SITE)
    if password is not None:
        monkeypatch.setenv("JYOTISH_PASSWORD", password)
    with pytest.raises(SystemExit, match="JYOTISH_PASSWORD"):
        access_from_environment()


def test_launcher_listens_widely_only_when_online(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(launcher.uvicorn, "run", lambda app, host, port: calls.append((host, port)))
    monkeypatch.setattr(sys, "argv", ["jyotish"])
    launcher.main()
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", SITE)
    monkeypatch.setenv("JYOTISH_PASSWORD", PASSWORD)
    monkeypatch.setenv("PORT", "10000")
    launcher.main()
    assert calls == [("127.0.0.1", 8300), ("0.0.0.0", 10000)]


def test_today_follows_the_chosen_time_zone(monkeypatch):
    from jyotish.api.app import on_date
    for zone in ("Pacific/Kiritimati", "Pacific/Pago_Pago"):  # 25 hours apart, so never the same date
        monkeypatch.setenv("JYOTISH_TIMEZONE", zone)
        assert on_date(None) == datetime.now(ZoneInfo(zone)).date()
