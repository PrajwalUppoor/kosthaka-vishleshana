"""The life view: periods by age, dates ahead, the picture, questions, unknown birth times and the sky of a day."""
import re
from dataclasses import replace
from datetime import date, datetime, time, timedelta
from functools import lru_cache

import pytest
import swisseph as swe
from celebrities import EXAMPLES
from fastapi.testclient import TestClient
from test_reading import BANNED

from jyotish.api.app import create_app
from jyotish.calc.chart import Birth, compute_chart
from jyotish.calc.dasha import dasha_tree
from jyotish.calc.sensitivity import sensitivity
from jyotish.calc.transits import sade_sati, sign_runs
from jyotish.constants import SIGNS, YEARS_AHEAD
from jyotish.reading.builder import build_reading
from jyotish.reading.life import ADULT, age, build_life, portrait, rising_choices, stage
from jyotish.reading.untimed import read_untimed
from jyotish.reading.vocabulary import LAGNA, NAKSHATRA

ON = date(2026, 12, 24)
SAMPLE = Birth(datetime(1990, 1, 1, 10), 5.5, 19.076, 72.8777)
PERSON = {"name": "Sample", "gender": "Other", "birth_date": "1990-01-01", "birth_time": "10:00", "place": "Mumbai, India",
          "lat": 19.076, "lon": 72.8777, "timezone": "Asia/Kolkata"}


@lru_cache(maxsize=None)
def life_of(birth, on=ON):
    chart = compute_chart(birth)
    tree = dasha_tree(chart, birth)
    return build_life(chart, tree, build_reading(chart, tree, on), birth.local.date())


def sign_at(body, day):
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    return int(swe.calc_ut(swe.julday(day.year, day.month, day.day, 0), body, swe.FLG_SIDEREAL)[0][0] // 30)


@pytest.mark.parametrize("name, body", [("Jupiter", swe.JUPITER), ("Saturn", swe.SATURN)])
def test_skipping_days_never_misses_a_change_of_sign(name, body):
    first = date(1985, 3, 3)
    runs, expected = sign_runs(name, first.toordinal(), first.toordinal() + 16_000), []
    for n in range(16_001):
        sign = sign_at(body, first + timedelta(days=n))
        if not expected or expected[-1][1] != sign:
            expected.append((first.toordinal() + n, sign))
    assert runs == expected and len(runs) > 20


@pytest.mark.parametrize("key", list(EXAMPLES)[:6])
def test_sade_sati_is_saturn_around_the_birth_moon(key):
    birth = EXAMPLES[key].birth
    chart = compute_chart(birth)
    moon, start = chart.planet("Moon").sign, birth.local.date()
    spans = sade_sati(chart, start, start + timedelta(days=60 * 365))
    near = {(moon - 1) % 12, moon, (moon + 1) % 12}
    inside = [start + timedelta(days=n) for n in range(0, 60 * 365, 5)
              if sign_at(swe.SATURN, start + timedelta(days=n)) in near]
    assert spans and all(any(a <= d <= b for a, b in spans) for d in inside)
    for a, b in spans:
        assert sign_at(swe.SATURN, a) in near and sign_at(swe.SATURN, b) in near
        assert (b - a).days < 9 * 365


@pytest.mark.parametrize("key", EXAMPLES)
def test_periods_run_from_birth_without_gaps_and_carry_the_right_age(key):
    birth = EXAMPLES[key].birth
    born, life = birth.local.date(), life_of(birth)
    assert life.past[0].start == born
    for a, b in zip(life.past, life.past[1:]):
        assert a.end == b.start
    for e in (*life.past, *life.ahead):
        assert e.age_from == age(born, e.start) >= 0 and e.stage == stage(e.age_from) and e.start < e.end
        assert e.title and "Attention" in e.statement.text or e.kind != "period"
        for m in e.moments:
            assert m.age_from >= ADULT and e.start <= m.start < e.end and m.end < ON
    assert sum(e.running for e in life.past) == (life.past[-1].end > ON)


def test_age_changes_on_the_birthday():
    born = date(2000, 2, 29)
    assert [age(born, d) for d in (date(2018, 2, 28), date(2018, 3, 1), date(2020, 2, 29))] == [17, 18, 20]
    assert [stage(n) for n in (0, 5, 12, 18, 25, 30, 99, 104)] == [
        "Earliest years", "Childhood", "Teens", "Early adulthood", "Late twenties", "Thirties", "Nineties", "Later years"]


def test_finished_periods_are_told_in_the_past_tense():
    life = life_of(SAMPLE)
    for e in life.past:
        assert e.running or (e.statement.text.startswith("Attention was on") and "Expect" not in e.statement.text)
    for e in life.ahead:
        assert e.kind != "period" or e.statement.text.startswith("Attention turns to")


@pytest.mark.parametrize("key", EXAMPLES)
def test_everything_said_is_evidenced_and_careful(key):
    life = life_of(EXAMPLES[key].birth)
    said = [e.statement for e in (*life.past, *life.ahead)] + [m.statement for e in life.past for m in e.moments] + life.questions
    for s in said:
        assert s.evidence and s.source.ref and not re.search(BANNED, s.text, re.I), s.title
    for line in life.summary:
        assert line.text and not re.search(BANNED, line.text, re.I)
    assert len({q.title for q in life.questions}) == len(life.questions) >= 6
    said = portrait(compute_chart(EXAMPLES[key].birth))
    assert f"{said.character} {said.shadow}" in LAGNA


@pytest.mark.parametrize("key", EXAMPLES)
def test_the_summary_is_short_enough_to_skim(key):
    life = life_of(EXAMPLES[key].birth)
    assert all(len(line.text) <= 170 for line in life.summary), max(life.summary, key=lambda s: len(s.text))
    for e in life.ahead:
        if e.kind == "window":
            assert e.statement.text.count(".") == 1  # the page itself says that windows are tendencies


@pytest.mark.parametrize("on, running", [(date(2026, 12, 24), {"saturn", "period"}), (date(2030, 10, 1), {"window", "period"}),
                                         (date(2028, 2, 23), {"saturn", "period"}), (date(2028, 2, 24), {"period"})])
def test_whatever_covers_the_date_is_marked_as_running(on, running):
    life = life_of(SAMPLE, on)
    assert {e.kind for e in life.ahead if e.running} == running
    assert all(e.running == (e.start <= on <= e.end) for e in life.ahead)


def test_the_known_chart():
    """Worked out by hand from the dasha table and Saturn's sign changes."""
    life = life_of(SAMPLE)
    now = next(e for e in life.past if e.running)
    assert (now.statement.title, now.start, now.end, now.age_from) == (
        "Saturn / Saturn Antardasha", date(2024, 9, 10), date(2027, 9, 14), 34)
    slow = next(e for e in life.ahead if e.kind == "saturn")
    assert (slow.start.year, slow.end.year) == (2020, 2028)
    assert [x.label for x in life.summary[:3]] == ["Lately", "Right now", "Coming up"]
    assert next(q for q in life.questions if q.title == "Am I in a hard phase?").text.endswith("until February 2028.")


@pytest.mark.parametrize("on", [date(1800, 1, 1), date(1990, 1, 1), date(2105, 1, 1), date(2399, 12, 31)])
def test_dates_far_from_the_birth_still_read(on):
    life = life_of(SAMPLE, on)
    assert all(s.start <= s.end for row in life.picture for s in row.spans)
    if on.year != 1990:
        assert (life.past == []) == (on.year < 1990)
        assert on.year < 2110 or life.ahead == []


def test_the_picture_stays_between_birth_and_the_years_ahead():
    life = life_of(SAMPLE)
    spans = [s for row in life.picture for s in row.spans]
    assert min(s.start for s in spans) == life.born
    assert max(s.end for s in spans) <= ON + timedelta(days=YEARS_AHEAD * 366)


def test_rising_choices_are_what_the_moved_birth_time_gives():
    chart, found = compute_chart(SAMPLE), sensitivity(SAMPLE)
    given, other = rising_choices(chart, found)
    moved = compute_chart(replace(SAMPLE, local=SAMPLE.local - timedelta(seconds=other.seconds)))
    assert (given.when, given.sign, other.when, other.sign) == ("given", "Kumbha", "earlier", SIGNS[moved.lagna.sign])
    assert given.text != other.text
    steady = replace(SAMPLE, local=SAMPLE.local + timedelta(hours=1))
    assert rising_choices(compute_chart(steady), sensitivity(steady)) == []


@pytest.mark.parametrize("day", [date(1990, 1, 1), date(1990, 1, 2), date(1990, 1, 3), date(2000, 2, 29)])
def test_without_a_time_only_what_holds_all_day_is_certain(day):
    birth = Birth(datetime.combine(day, time(12)), 5.5, 19.076, 72.8777)
    found = read_untimed(birth)
    hours = [compute_chart(replace(birth, local=datetime.combine(day, time(h)))) for h in range(24)]
    for place in found.places:
        seen = {SIGNS[c.planet(place.planet).sign] for c in hours}
        assert seen <= {s.split(" ")[0] for s in place.signs}
        assert len(place.signs) == 1 or place.dignity is None
    stars = {c.planet("Moon").nakshatra for c in hours}
    titles = {s.title for s in found.chapter.statements}
    assert {f"Born under {n}" for n in stars} <= titles and stars <= set(NAKSHATRA)


@pytest.fixture
def client(repo, tmp_path):
    return TestClient(create_app(repo, tmp_path), base_url="http://127.0.0.1")


def test_an_unknown_time_is_kept_and_nothing_that_needs_it_is_shown(client):
    body = {**PERSON, "birth_time": None, "time_known": False}
    saved = client.post("/api/v1/people", json=body).json()
    known = client.post("/api/v1/people", json=PERSON).json()
    assert saved["birth_local"] == "1990-01-01" and known["birth_local"] == "1990-01-01T10:00:00"
    chart = client.get(f"/api/v1/people/{saved['id']}/chart").json()
    assert set(chart) == {"person", "untimed"} and chart["person"]["birth_local"] == "1990-01-01"
    for view in ("reading", "life", "timeline", "day"):
        assert client.get(f"/api/v1/people/{saved['id']}/{view}").status_code == 409
        assert client.post(f"/api/v1/analyse/{view}", json=body).status_code == 409
    assert client.get("/api/v1/match", params={"bride": saved["id"], "groom": known["id"]}).status_code == 409
    steady = client.post("/api/v1/people", json={**body, "birth_date": "1990-01-02"}).json()
    moons = {r["person"]["id"]: (r["lagna"], r["moon"], r["nakshatra"]) for r in client.get("/api/v1/people").json()}
    assert moons[saved["id"]] == ("", "", "")  # the Moon changes sign that day
    assert moons[steady["id"]] == ("", "Kumbha", "")
    fixed = client.put(f"/api/v1/people/{saved['id']}", json=PERSON).json()
    assert fixed["birth_local"] == "1990-01-01T10:00:00"


def test_a_forgotten_time_is_not_taken_as_unknown(client):
    body = {k: v for k, v in PERSON.items() if k != "birth_time"}
    assert client.post("/api/v1/analyse/person", json=body).status_code == 422
    assert client.post("/api/v1/analyse/person", json={**body, "time_known": False}).status_code == 200


def test_life_is_the_same_saved_and_unsaved(client):
    saved = client.post("/api/v1/people", json=PERSON).json()
    ask = {"as_of": "2026-12-24"}
    a = client.get(f"/api/v1/people/{saved['id']}/life", params=ask).json()
    assert a == client.post("/api/v1/analyse/life", params=ask, json=PERSON).json() and a["past"]


def test_the_sky_of_a_day(client):
    found = client.post("/api/v1/analyse/sky", json={"on": "1990-01-01"}).json()
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    for name, body in (("Sun", swe.SUN), ("Moon", swe.MOON), ("Saturn", swe.SATURN), ("Rahu", swe.MEAN_NODE)):
        lon = swe.calc_ut(swe.julday(1990, 1, 1, 12), body, swe.FLG_SIDEREAL)[0][0]
        assert abs(next(b for b in found if b["name"] == name)["longitude"] - lon) < 0.01
    assert len(found) == 9
    assert client.post("/api/v1/analyse/sky", json={"on": "1700-01-01"}).status_code == 422
