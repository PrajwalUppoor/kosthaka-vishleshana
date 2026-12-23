"""Accounts: each person's saved people are theirs alone, and secrets are never stored or sent back."""
import re

import pytest
from fastapi.testclient import TestClient

from jyotish.api.access import Access
from jyotish.api.account import COOKIE
from jyotish.api.app import create_app
from jyotish.importer import owner_for
from jyotish.storage import accounts as store
from jyotish.storage.people import LOCAL_OWNER

SITE, PASSWORD = "chart.example", "a long enough one"
PERSON = {"name": "Test Person", "gender": "Other", "birth_date": "2000-01-01", "birth_time": "12:00", "place": "Mumbai, India",
          "lat": 19.076, "lon": 72.8777, "timezone": "Asia/Kolkata"}
VIEWS = ("", "/chart", "/reading", "/timeline", "/day")


@pytest.fixture
def app(repo, tmp_path):
    return create_app(repo, tmp_path, Access((SITE,), True))


@pytest.fixture
def browser(app):
    return lambda: TestClient(app, base_url=f"https://{SITE}")


def join(client, username="asha", password=PASSWORD):
    reply = client.post("/api/v1/account", json={"username": username, "password": password})
    assert reply.status_code == 201, reply.text
    return reply.json()["recovery_code"]


def enter(client, username="asha", password=PASSWORD):
    return client.post("/api/v1/account/sign-in", json={"username": username, "password": password}).status_code


def save(client, **changes):
    return client.post("/api/v1/people", json={**PERSON, **changes}).json()["id"]


def test_each_account_reaches_only_its_own_people(browser):
    asha, banu, stranger = browser(), browser(), browser()
    join(asha), join(banu, "banu")
    hers, theirs = save(asha), save(banu, name="Other Person")
    assert [r["person"]["id"] for r in asha.get("/api/v1/people").json()] == [hers]
    for client, status in ((banu, 404), (stranger, 401)):
        for view in VIEWS:
            assert client.get(f"/api/v1/people/{hers}{view}").status_code == status, view
        assert client.put(f"/api/v1/people/{hers}", json=PERSON).status_code == status
        assert client.delete(f"/api/v1/people/{hers}").status_code == status
    assert banu.get(f"/api/v1/match?bride={hers}&groom={theirs}").status_code == 404
    for body in ({"bride": hers, "groom": PERSON}, {"bride": PERSON, "groom": hers}):
        assert banu.post("/api/v1/analyse/match", json=body).status_code == 404
        assert stranger.post("/api/v1/analyse/match", json=body).status_code == 401
    assert asha.get(f"/api/v1/people/{hers}").json()["name"] == "Test Person"


def test_people_are_there_again_after_signing_in_elsewhere(browser):
    first, second = browser(), browser()
    join(first)
    save(first)
    assert enter(second) == 200 and len(second.get("/api/v1/people").json()) == 1
    assert enter(browser(), " ASHA ") == 200  # capitals and spaces from a phone keyboard do not matter


def test_signing_out_ends_the_session_on_the_server_too(browser):
    client = browser()
    join(client)
    token = client.cookies[COOKIE]
    assert client.post("/api/v1/account/sign-out").status_code == 204
    assert client.get("/api/v1/account").json() == {"accounts": True, "username": None}
    assert browser().get("/api/v1/people", headers={"Cookie": f"{COOKIE}={token}"}).status_code == 401


def test_an_expired_or_invented_session_is_refused(browser, repo):
    client = browser()
    join(client)
    assert client.get("/api/v1/people").status_code == 200
    repo.execute("UPDATE jyotish.sessions SET expires_at = %s", ("2020-01-01T00:00:00+00:00",))
    assert client.get("/api/v1/people").status_code == 401
    assert browser().get("/api/v1/people", headers={"Cookie": f"{COOKIE}=made-up"}).status_code == 401


def test_the_cookie_cannot_be_read_by_scripts_or_sent_unencrypted(browser):
    cookie = browser().post("/api/v1/account", json={"username": "asha", "password": PASSWORD}).headers["set-cookie"].lower()
    assert cookie.startswith("__host-") and all(part in cookie for part in ("httponly", "secure", "samesite=lax", "path=/"))
    assert "domain" not in cookie


def test_nothing_secret_is_stored(browser, repo):
    client = browser()
    code = join(client)
    rows = str(repo.execute("SELECT * FROM jyotish.accounts") + repo.execute("SELECT * FROM jyotish.sessions"))
    for secret in (PASSWORD, code, code.replace("-", ""), client.cookies[COOKIE]):
        assert secret not in rows
    assert store.hash_password(PASSWORD) != store.hash_password(PASSWORD)  # salted


def test_wrong_and_unknown_names_get_the_same_answer(browser):
    join(browser())
    replies = [browser().post("/api/v1/account/sign-in", json={"username": u, "password": "not the right one"}) for u in ("asha", "nobody")]
    assert [r.status_code for r in replies] == [403, 403] and replies[0].json() == replies[1].json()


@pytest.mark.parametrize("username, password, status", [
    ("ab", PASSWORD, 422), ("a" * 31, PASSWORD, 422), ("has space", PASSWORD, 422), ("-asha", PASSWORD, 422), ("asha\n", PASSWORD, 201),
    ("ಆಶಾ", PASSWORD, 422), ("asha", "short", 422), ("asha", "x" * 201, 422), ("longusername", "LongUsername", 422), ("asha", "a\0" * 9, 422),
    ("asha", "ಉದ್ದವಾದ ಗುಪ್ತಪದ", 201)])
def test_names_and_passwords_are_checked(browser, username, password, status):
    client = browser()
    assert client.post("/api/v1/account", json={"username": username, "password": password}).status_code == status
    if status == 201:
        assert enter(browser(), username, password) == 200


def test_a_name_can_be_taken_only_once(browser):
    join(browser())
    reply = browser().post("/api/v1/account", json={"username": "ASHA", "password": "another long one"})
    assert reply.status_code == 409 and enter(browser()) == 200


def test_the_recovery_code_works_once_and_signs_out_everywhere(browser):
    old, new = browser(), browser()
    code = join(old)
    save(old)
    assert re.fullmatch(r"([A-Z2-9]{5}-){3}[A-Z2-9]{5}", code)
    ask = lambda c, given: c.post("/api/v1/account/recover", json={"username": "asha", "code": given, "password": "a brand new one"})
    assert ask(browser(), "AAAAA-AAAAA-AAAAA-AAAAA").status_code == ask(browser(), "").status_code == 403
    reply = ask(new, code.lower().replace("-", " "))
    assert reply.status_code == 200 and reply.json()["recovery_code"] != code
    assert old.get("/api/v1/people").status_code == 401 and len(new.get("/api/v1/people").json()) == 1
    assert ask(browser(), code).status_code == 403
    assert enter(browser()) == 403 and enter(browser(), password="a brand new one") == 200


def test_changing_the_password_needs_the_old_one(browser):
    here, elsewhere = browser(), browser()
    join(here), enter(elsewhere)
    change = lambda current: here.put("/api/v1/account/password", json={"current": current, "password": "a brand new one"}).status_code
    assert change("wrong wrong wrong") == 403 and change(PASSWORD) == 204
    assert here.get("/api/v1/people").status_code == 200 and elsewhere.get("/api/v1/people").status_code == 401
    assert enter(browser()) == 403 and enter(browser(), password="a brand new one") == 200


def test_deleting_an_account_removes_its_people_and_no_one_elses(browser, repo):
    asha, banu = browser(), browser()
    join(asha), join(banu, "banu")
    save(asha), save(banu)
    assert asha.post("/api/v1/account/delete", json={"current": "wrong wrong wrong"}).status_code == 403
    assert asha.post("/api/v1/account/delete", json={"current": PASSWORD}).status_code == 204
    assert asha.get("/api/v1/people").status_code == 401 and enter(browser()) == 403
    assert repo.execute("SELECT count(*) FROM jyotish.people") == [(1,)] and len(banu.get("/api/v1/people").json()) == 1


def test_guessing_is_slowed_down(browser):
    join(browser())
    at = lambda place, name="asha", password="not the right one": browser().post(
        "/api/v1/account/sign-in", json={"username": name, "password": password}, headers={"CF-Connecting-IP": place}).status_code
    assert [at("1.1.1.1") for _ in range(21)] == [403] * 20 + [429]
    assert at("1.1.1.1", password=PASSWORD) == 429  # even the right one must wait
    assert at("2.2.2.2", password=PASSWORD) == 200  # someone else is not held up
    assert [at("2.2.2.2") for _ in range(20)] == [403] * 20
    assert at("3.3.3.3") == 429  # many places guessing one name


def test_making_many_accounts_is_slowed_down(browser):
    made = [browser().post("/api/v1/account", json={"username": f"user{i}", "password": PASSWORD}).status_code for i in range(11)]
    assert made == [201] * 10 + [429]


def test_an_account_holds_a_limited_number_of_people(browser, monkeypatch):
    monkeypatch.setattr("jyotish.api.app.MOST_PEOPLE", 2)
    client = browser()
    join(client)
    save(client), save(client)
    assert client.post("/api/v1/people", json=PERSON).status_code == 409


def test_unsaved_analysis_equals_the_saved_one_and_keeps_nothing(browser, repo):
    guest, member = browser(), browser()
    join(member)
    saved = save(member)
    for view, query in (("chart", ""), ("reading", "?as_of=2026-12-23"), ("timeline", "?as_of=2026-12-23"), ("day", "?as_of=2026-12-23")):
        ours = guest.post(f"/api/v1/analyse/{view}{query}", json=PERSON).json()
        theirs = member.get(f"/api/v1/people/{saved}/{view}{query}").json()
        if view == "chart":
            assert ours.pop("person")["id"] == "" and theirs.pop("person")
        assert ours == theirs, view
    row = guest.post("/api/v1/analyse/row", json=PERSON).json()
    assert row["lagna"] == member.get("/api/v1/people").json()[0]["lagna"]
    other = {**PERSON, "birth_date": "1998-05-05"}
    both = guest.post("/api/v1/analyse/match", json={"bride": PERSON, "groom": other}).json()["match"]
    assert member.post("/api/v1/analyse/match", json={"bride": saved, "groom": other}).json()["match"] == both
    assert repo.execute("SELECT count(*) FROM jyotish.people") == [(1,)]


def test_unsaved_details_are_checked_like_saved_ones(browser):
    for path in ("person", "chart", "day"):
        reply = browser().post(f"/api/v1/analyse/{path}", json={**PERSON, "birth_date": "1500-01-01"})
        assert reply.status_code == 422 and "birth_date" in reply.json()["fields"]


def test_endless_analysis_is_slowed_down(app, browser):
    for _ in range(240):
        app.state.limiter.add("analyse testclient", 300)
    assert browser().post("/api/v1/analyse/person", json=PERSON).status_code == 429


def test_a_home_computer_has_no_accounts_and_needs_none(repo, tmp_path):
    home = TestClient(create_app(repo, tmp_path), base_url="http://127.0.0.1")
    assert home.get("/api/v1/account").json() == {"accounts": False, "username": None}
    assert home.post("/api/v1/account", json={"username": "asha", "password": PASSWORD}).status_code == 404
    assert home.get("/api/v1/people").json() == [] and home.post("/api/v1/analyse/chart", json=PERSON).status_code == 200


def test_problems_are_explained_in_plain_words(browser):
    for body, field, message in [({"username": "asha", "password": "short"}, "password", "Use at least 10 characters"),
                                 ({"username": "a" * 31, "password": PASSWORD}, "username", "Use at most 30 characters"),
                                 ({"username": "a b", "password": PASSWORD}, "username", "Use only letters a to z")]:
        assert browser().post("/api/v1/account", json=body).json()["fields"][field].startswith(message)


def test_the_importer_fills_only_the_named_account(browser, repo):
    join(browser())
    assert owner_for(repo, "Asha", online=True) == store.Accounts(repo).find("asha").id
    assert owner_for(repo, None, online=False) == LOCAL_OWNER
    for name, online in [(None, True), ("nobody", True), ("asha", False)]:
        with pytest.raises(SystemExit):
            owner_for(repo, name, online)
