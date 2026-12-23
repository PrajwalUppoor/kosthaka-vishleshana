from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import pytest
from conftest import PROJECT, REPORTS, needs_reports
from fastapi.testclient import TestClient

from jyotish.api.app import create_app
from jyotish.api.schemas import PersonIn
from jyotish.calc.chart import compute_chart
from jyotish.constants import SIGNS
from jyotish.importer import import_reports
from jyotish.storage.people import default_path
from jyotish.storage import places as town_list
from jyotish.storage.places import places

SAMPLE = {"name": "Test Person", "gender": "Other", "birth_date": "2000-01-01", "birth_time": "12:00",
          "place": "Mumbai, India", "lat": 19.076, "lon": 72.8777, "timezone": "Asia/Kolkata"}


@pytest.fixture
def client(repo, tmp_path):
    web = tmp_path / "dist"
    web.mkdir()
    (web / "index.html").write_text("<p>app</p>")
    (tmp_path / "secret.txt").write_text("secret")
    return TestClient(create_app(repo, web), base_url="http://127.0.0.1")


def add(client, **changes):
    return client.post("/api/v1/people", json={**SAMPLE, **changes})


def test_create_read_update_delete(client):
    created = add(client)
    assert created.status_code == 201
    url = f"/api/v1/people/{created.json()['id']}"
    assert client.get(url).json()["tz_offset"] == 5.5
    assert client.put(url, json={**SAMPLE, "name": "Renamed"}).json()["name"] == "Renamed"
    assert client.get("/api/v1/people").json()[0]["person"]["name"] == "Renamed"
    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


@pytest.mark.parametrize("changes,field", [
    ({"birth_date": "2000-02-31"}, "birth_date"), ({"birth_time": "25:00"}, "birth_time"), ({"lat": 95}, "lat"),
    ({"name": "   "}, "name"), ({"timezone": "Mars/Base"}, "form"), ({"timezone": "fixed"}, "form"),
    ({"birth_date": (date.today() + timedelta(days=3)).isoformat()}, "form"), ({"birth_date": "1500-01-01"}, "birth_date"),
    ({"birth_time": "12:00+05:30"}, "birth_time"),
    ({"name": "a\0b"}, "name"), ({"notes": "a\0b"}, "notes"),
])
def test_bad_input_is_explained_and_not_saved(client, changes, field):
    response = add(client, **changes)
    assert response.status_code == 422
    assert field in response.json()["fields"]
    assert client.get("/api/v1/people").json() == []


def test_daylight_saving_is_taken_from_the_birth_date(client):
    place = {"place": "New York, USA", "lat": 40.7128, "lon": -74.006, "timezone": "America/New_York"}
    assert add(client, birth_date="1990-07-01", **place).json()["tz_offset"] == -4
    assert add(client, birth_date="1990-01-01", **place).json()["tz_offset"] == -5


def test_every_divisional_chart_is_served_with_its_name(client):
    vargas = client.get("/api/v1/meta").json()["vargas"]
    assert len(vargas) == 20 and all(v["name"] and v["purpose"] for v in vargas)
    assert [v["code"] for v in vargas if not v["in_bphs"]] == ["D5", "D6", "D8", "D11"]
    view = client.get(f"/api/v1/people/{add(client).json()['id']}/chart").json()
    codes = [v["code"] for v in vargas]
    assert [c["id"] for c in view["vargas"]] == codes[1:]
    assert list(view["sensitivity"]["lagna_holds"]) == codes
    for point in (view["chart"]["lagna"], *view["chart"]["planets"]):
        assert list(point["vargas"]) == codes[1:]


def test_names_are_stored_literally(client):
    for name in ("<img src=x onerror=alert(1)>", "O'Brien \"Q\"; DROP TABLE people;--", "ಪ್ರಜ್ವಲ್"):
        assert add(client, name=name).json()["name"] == name
    assert len(client.get("/api/v1/people").json()) == 3


def test_owners_are_isolated(repo, client):
    pid = add(client).json()["id"]
    assert repo.get("someone-else", pid) is None
    assert repo.list("someone-else") == []
    assert repo.delete("someone-else", pid) is False
    assert client.get(f"/api/v1/people/{pid}").status_code == 200


def test_chart_views(client):
    pid = add(client).json()["id"]
    base = f"/api/v1/people/{pid}"
    chart = client.get(f"{base}/chart").json()
    assert sum(chart["chart"]["sav"]) == 337 and chart["sensitivity"]["level"] in ("stable", "caution", "critical")
    assert len(client.get(f"{base}/reading", params={"as_of": "2030-05-05"}).json()["chapters"]) == 21
    timeline = client.get(f"{base}/timeline").json()
    assert len(timeline["active"]) == 3 and timeline["windows"]["relationship"] is not None
    day = client.get(f"{base}/day", params={"as_of": "2045-01-01"}).json()
    assert len(day["bodies"]) == 9 and day["moment"] == "2045-01-01T12:00:00" and len(day["chapter"]["statements"]) == 10
    assert any(m["body"] == "Moon" for m in day["moves"])
    assert [s["planet"] for s in chart["vimsopaka"]] == ["Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn"]
    assert client.get(f"{base}/reading", params={"as_of": "nonsense"}).status_code == 422


def test_gender_reaches_the_yogas(client):
    # Morarji Desai as published in BPHS vol. 1 p. 225
    birth = dict(birth_date="1896-02-29", birth_time="12:58", lat=20.6, lon=72.9333, timezone="fixed", tz_offset=4.8622)
    for gender, expected in (("Male", True), ("Female", False), ("Other", False)):
        pid = add(client, gender=gender, **birth).json()["id"]
        chapters = client.get(f"/api/v1/people/{pid}/reading").json()["chapters"]
        titles = [s["title"] for c in chapters if c["id"] == "yogas" for s in c["statements"]]
        assert ("Mahabhagya yoga" in titles) == expected, gender


def test_views_before_birth_and_after_the_cycle_still_work(client):
    pid = add(client).json()["id"]
    for day in ("1950-01-01", "2399-12-31"):
        for view in ("reading", "timeline", "day"):
            assert client.get(f"/api/v1/people/{pid}/{view}", params={"as_of": day}).status_code == 200, (day, view)


def test_match(client):
    a, b = add(client).json()["id"], add(client, name="Second", birth_date="1998-05-05").json()["id"]
    result = client.get("/api/v1/match", params={"bride": a, "groom": b}).json()["match"]
    assert result["maximum"] == 36 and sum(k["maximum"] for k in result["kootas"]) == 36
    assert result["total"] == sum(k["score"] for k in result["kootas"])
    assert client.get("/api/v1/match", params={"bride": a, "groom": a}).status_code == 422
    assert client.get("/api/v1/match", params={"bride": a, "groom": "nope"}).status_code == 404


@pytest.mark.parametrize("typed,first", [
    ("bangal", "Bengaluru, Karnataka, India"), ("Mysore", "Mysuru, Karnataka, India"),
    ("hassan", "Hassan, Karnataka, India"), ("  HYDERABAD, tel", "Hyderabad, Telangana, India"),
    ("zurich", "Zürich, Zurich, Switzerland"), ("new y", "New York City, New York, USA"), ("singapore", "Singapore"),
    ("banglore", "Bengaluru, Karnataka, India"), ("Bangalor", "Bengaluru, Karnataka, India"),
    ("hydrabad, telangana", "Hyderabad, Telangana, India"), ("Chenai", "Chennai, Tamil Nadu, India"),
    ("Bengalooru", "Bengaluru, Karnataka, India"), ("kolkatta", "Kolkata, West Bengal, India"),
])
def test_place_search_finds_towns_by_old_new_and_partial_names(client, typed, first):
    assert client.get("/api/v1/places", params={"q": typed}).json()[0]["name"] == first


def test_place_search_edges(client):
    for typed in ("", " ", "b", ",", "qzxqzx", "%", "(", "Bengaluru, Texas"):
        assert client.get("/api/v1/places", params={"q": typed}).json() == [], typed
    assert client.get("/api/v1/places", params={"q": "x" * 121}).status_code == 422
    towns = client.get("/api/v1/places", params={"q": "rampur"}).json()
    assert len(towns) == 8 and len({t["name"] for t in towns}) == 8


def test_searches_arriving_together_share_one_copy_of_the_list(monkeypatch):
    """Render's free machine has 512 MB. A copy for each keystroke once took 785 MB and stopped the app."""
    reads, real = [], town_list.gzip.decompress
    monkeypatch.setattr(town_list.gzip, "decompress", lambda data: reads.append(1) or real(data))
    town_list._read.cache_clear()
    with ThreadPoolExecutor(9) as pool:
        found = list(pool.map(town_list.search, ["ba", "ban", "bang", "banga", "bangal", "bangalo", "bangalor", "bangalore", "bengaluru"]))
    assert len(reads) == 1 and all(found)


def test_every_listed_place_can_be_saved():
    names = set()
    for place, *_ in places():
        PersonIn(**{**SAMPLE, "place": place["name"], **{k: place[k] for k in ("lat", "lon", "timezone")}})
        names.add(place["name"])
    assert len(names) == len(places()) > 50_000


def test_only_local_host_names_are_served(client):
    assert client.get("/api/v1/people", headers={"Host": "evil.example"}).status_code == 400
    reply = client.get("/api/v1/people", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in reply.headers


def test_frontend_fallback_and_path_safety(client):
    assert "app" in client.get("/people/abc").text
    assert "secret" not in client.get("/..%2fsecret.txt").text
    assert client.get("/api/v1/unknown").status_code == 404


def test_importer_adds_each_report_once(repo):
    assert len(import_reports(PROJECT, repo)) == len(REPORTS)
    assert import_reports(PROJECT, repo) == []
    assert len(repo.list("local")) == len(REPORTS)


REPORT = """**Subject:** Male Native — Born **1 January 2000, 12:00:00 IST**, {place} (`19.0760° N, 72.8777° E`)
{extra}
| Body | D1 Sign & Degree | D1 House |
| H1 | H2 |
|---|---|
| 28 | 28 |
"""


def write_report(folder, text):
    (folder / "BPHS_Male_Test_Analysis.md").write_text(text, encoding="utf-8")


def test_importer_takes_the_place_from_the_report(repo, tmp_path):
    write_report(tmp_path, REPORT.format(place="Mumbai, India", extra=""))
    person = import_reports(tmp_path, repo)[0]
    assert (person.place, person.lat, person.lon) == ("Mumbai, India", 19.076, 72.8777)
    assert person.notes.startswith("Imported from")


def test_importer_says_when_a_report_only_assumed_the_place(repo, tmp_path):
    text = REPORT.format(place="", extra="Default Mumbai coordinates").replace("**,  (`", "**\n(`")
    write_report(tmp_path, text)
    person = import_reports(tmp_path, repo)[0]
    assert person.place == "Mumbai" and "no birth city and assumes Mumbai" in person.notes


@pytest.mark.parametrize("old, new, message", [("IST", "EST", "Indian Standard Time"), ("Mumbai, India (", "(", "birth place")])
def test_importer_refuses_what_it_would_have_to_guess(repo, tmp_path, old, new, message):
    write_report(tmp_path, REPORT.format(place="Mumbai, India", extra="").replace(old, new))
    with pytest.raises(ValueError, match=message):
        import_reports(tmp_path, repo)


def test_library_folder_can_be_moved(monkeypatch, tmp_path):
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    assert default_path() == tmp_path / "library.db"
    monkeypatch.delenv("JYOTISH_DATA_DIR")
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    assert default_path() == tmp_path / "local" / "Jyotish" / "library.db"


def test_built_files_are_served_and_a_missing_build_is_explained(repo, client, tmp_path):
    (tmp_path / "dist" / "app.js").write_text("let a = 1")
    assert client.get("/app.js").text == "let a = 1"
    bare = TestClient(create_app(repo, tmp_path / "none"), base_url="http://127.0.0.1").get("/")
    assert bare.status_code == 503 and "start.ps1" in bare.json()["detail"]


def test_meta_serves_the_limits_the_pages_use(client):
    meta = client.get("/api/v1/meta").json()
    assert (meta["first_day"], meta["last_day"]) == ("1800-01-01", "2399-12-31")
    assert (meta["years_ahead"], meta["sav_low"], meta["sav_high"]) == (8, 25, 30)


@needs_reports
def test_no_birth_details_in_source():
    skip = {".venv", "node_modules", "dist", ".git", "__pycache__", ".pytest_cache"}
    files = [f for f in (PROJECT / "jyotish").rglob("*") if f.is_file() and not skip & set(f.parts) and f.suffix != ".gz"]
    text = {f: f.read_text(encoding="utf-8", errors="ignore") for f in files}
    assert len(files) > 50
    for d in (r.local for r in REPORTS):
        for written in (f"{d:%Y-%m-%d}", f"{d:%d/%m/%Y}", f"{d:%d-%m-%Y}", f"{d:%d%m%Y}", f"{d.day}/{d.month}/{d.year}",
                        f"{d.day} {d:%b %Y}", f"{d.day} {d:%B %Y}", f"{d:%B} {d.day}, {d.year}", f"{d.year}, {d.month}, {d.day}"):
            assert not [f.name for f, body in text.items() if written in body]


def test_api_charts_match_the_written_reports(repo, client):
    """Swiss Ephemeris keeps its ayanamsha per thread, and the server answers from worker threads."""
    import_reports(PROJECT, repo)
    for row in client.get("/api/v1/people").json():
        person = repo.get("local", row["person"]["id"])
        served = client.get(f"/api/v1/people/{person.id}/chart").json()["chart"]
        direct = compute_chart(person.birth)
        assert row["lagna"] == SIGNS[direct.lagna.sign]
        assert served["ayanamsha"] == pytest.approx(direct.ayanamsha)
        assert served["lagna"]["degree_text"] == direct.lagna.degree_text
        assert [p["degree_text"] for p in served["planets"]] == [p.degree_text for p in direct.planets]
