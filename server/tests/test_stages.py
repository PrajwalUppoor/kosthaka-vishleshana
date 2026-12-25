"""Desa-Kala-Patra: whatever is said about a date fits the person's age on that date.

Reported by a reader: "Feb 1969 to Sep 1971, age 5 to 7 ... The strongest theme was partnership: marriage, business partners".
"""
import re
from datetime import date, timedelta
from functools import lru_cache

import pytest
from celebrities import EXAMPLES
from fastapi.testclient import TestClient
from test_reading import BANNED

from jyotish.api.app import create_app
from jyotish.calc.chart import compute_chart
from jyotish.calc.dasha import active_periods, dasha_tree
from jyotish.reading.builder import birthday, build_reading, period_statement
from jyotish.reading.day_reading import read_day
from jyotish.reading.layers import GROWN, read_layers
from jyotish.reading.life import build_life, stage
from jyotish.reading.stages import ADULT, ELDER, LATER, REF, TEEN, age, gist_for, house_words, topic
from jyotish.reading.vocabulary import HOUSES, TOPICS
from jyotish.rules.gochara import FROM_MOON

# Subjects nobody should read about a child or a teenager
GROWN_UP = re.compile(r"marriage|marital|marry|spouse|husband|wife|partner|business|\btrade\b|career|profession|\bjob\b|income|"
                      r"\bchildren\b|property|shared money|longevity|expenses?\b|\bdaily work\b|\bgains\b", re.I)
NOTE = "Worded for age "


@lru_cache(maxsize=None)
def base(key):
    e = EXAMPLES[key]
    chart = compute_chart(e.birth)
    return chart, dasha_tree(chart, e.birth), e.birth.local.date(), e.birth.tz_offset


def on_age(born, years):
    return born + timedelta(days=round(years * 365.25) + 2)


@lru_cache(maxsize=None)
def life_at(key, years):
    chart, tree, born, _ = base(key)
    return build_life(chart, tree, build_reading(chart, tree, on_age(born, years)), born)


def said(entry):
    return f"{entry.title}. {entry.statement.text}"


def test_every_house_has_words_for_every_age():
    for years in range(0, 121):
        for h in range(1, 13):
            title, covers, short = house_words(h, years)
            assert title and covers and short and short == short.lower() and topic(h, years) == short
            assert not re.search(BANNED, f"{title} {covers} {short}", re.I)
            if years < ADULT:
                assert not GROWN_UP.search(f"{title} {covers} {short}"), (years, h)
            elif years < ELDER:
                assert (title, covers, short) == (*HOUSES[h], TOPICS[h])
        assert len({topic(h, years) for h in range(1, 13)}) == 12  # a list of subjects never names one twice


@pytest.mark.parametrize("before, after", [(TEEN - 1, TEEN), (ADULT - 1, ADULT), (ELDER - 1, ELDER)])
def test_words_change_exactly_at_each_stage(before, after):
    assert [house_words(h, before) for h in range(1, 13)] != [house_words(h, after) for h in range(1, 13)]
    assert stage(TEEN - 1) == "Childhood" and stage(TEEN) == stage(ADULT - 1) == "Teens" and stage(ADULT) == "Early adulthood"


@pytest.mark.parametrize("key", EXAMPLES)
def test_no_period_of_childhood_or_the_teens_speaks_of_adult_subjects(key):
    _, _, born, _ = base(key)
    young = grown = old = 0
    for e in life_at(key, 85).past:
        if e.age_from < ADULT:
            young += 1
            assert not GROWN_UP.search(said(e)), (e.age_from, said(e))
            assert not {"career", "money", "relationships"} & set(e.areas)
            assert all(m.age_from >= ADULT for m in e.moments)  # a period can begin at 17 and hold a window at 18
        else:
            grown += e.age_from < ELDER
            old += e.age_from >= ELDER
        noted = [x for x in e.statement.evidence if x.startswith(NOTE)]
        now = 85 if e.running else e.age_from
        assert len(noted) == (not ADULT <= now < ELDER)
        assert all(REF in x and x.startswith(f"{NOTE}{age(born, on_age(born, 85)) if e.running else e.age_from},") for x in noted)
    assert young > 5 and grown > 15 and old > 5


def test_the_reported_kind_of_period():
    """A period aged 5 to 11 whose lord sits in the 7th: about company, never marriage. The same lord as an adult: marriage."""
    child = adult = 0
    for key in EXAMPLES:
        chart = base(key)[0]
        for e in life_at(key, 85).past:
            lord = e.statement.title.split(" / ")[1].split(" ")[0]
            if chart.planet(lord).house != 7:
                continue
            if 5 <= e.age_from < TEEN:
                child += 1
                assert "strongest theme was getting along with others: playmates, sharing, outings." in e.statement.text
            elif ADULT <= e.age_from < ELDER:
                adult += 1
                assert "strongest theme was partnership: marriage, business partners, trade." in e.statement.text
    assert child >= 2 and adult >= 20


@pytest.mark.parametrize("key", EXAMPLES)
def test_only_the_words_depend_on_age_and_never_the_judgement(key):
    chart, tree, _, _ = base(key)
    for m in tree.periods[:5]:
        for a in m.sub:
            told = [period_statement(chart, [m, a], years, over) for years in (6, 15, 40, 70) for over in (True, False)]
            for s in told:
                assert (s.title, s.tone, s.source, s.counter) == (told[4].title, told[4].tone, told[4].source, told[4].counter)
                assert [x for x in s.evidence if not x.startswith(NOTE)] == told[4].evidence


def test_a_running_period_is_worded_for_the_age_today_and_a_past_one_for_the_age_then():
    crossed = 0
    for key in EXAMPLES:
        chart, tree, born, _ = base(key)
        birthday_18 = next(d for n in range(3) if age(born, d := date(born.year + 18, born.month, min(born.day, 28)) + timedelta(days=n + max(born.day - 28, 0))) == 18)
        def told(on):
            life = build_life(chart, tree, build_reading(chart, tree, on), born)
            return next(e for e in life.past if e.start <= birthday_18 < e.end or e.running and e.start == birthday_18)
        day_before, that_day = birthday_18 - timedelta(days=1), birthday_18
        e = told(that_day)
        if e.start >= day_before or e.end <= that_day + timedelta(days=1):
            continue
        houses = [h for h in (chart.planet(e.statement.title.split(" / ")[1].split(" ")[0]).house,) if h in (2, 5, 7, 10)]
        if not houses:
            continue
        crossed += 1
        title = house_words(houses[0], ADULT)[0].lower()
        assert title not in told(day_before).statement.text and title in e.statement.text
        assert title not in told(e.end + timedelta(days=30)).statement.text  # over now, and it began before 18
    assert crossed >= 3


@pytest.mark.parametrize("key", EXAMPLES)
@pytest.mark.parametrize("years", [3, 9, 15])
def test_a_reading_for_a_child_keeps_to_their_age(key, years):
    chart, tree, born, tz = base(key)
    on = on_age(born, years)
    reading = build_reading(chart, tree, on)
    chapters = {c.id: c for c in reading.chapters}
    for s in chapters["current"].statements:
        assert not GROWN_UP.search(s.text), s.text
    for line in reading.headline[1:]:
        assert not GROWN_UP.search(line), line
    for s in chapters["ahead"].statements:  # the next years can reach adult life, so each is judged by its own start
        window = re.search(r"window: (\w{3} \d{4})", s.title)
        if window:
            year = int(window[1].split()[1])
            assert year >= born.year + ADULT, s.title
        else:
            start = next(a.start.date() for m in tree.periods for a in m.sub
                         if f"{a.start:%d %b %Y} to {a.end:%d %b %Y}" == s.evidence[0])
            assert bool(GROWN_UP.search(s.text)) <= (age(born, start) >= ADULT), s.text
    for c in ("career", "wealth", "relationships", "house-7", "house-10"):
        assert chapters[c].intro.startswith(LATER)
    assert not chapters["self"].intro.startswith(LATER)
    for s in read_day(chart, tree, on, tz).chapter.statements:
        printed, _, touches = s.text.partition("In this chart it touches")
        assert not GROWN_UP.search(touches), s.text
        assert not re.search(r"marri|marital|relationships|children|career", printed), s.text  # "gains" or "expense" can be the family's
    life = life_at(key, years)
    for e in life.ahead:
        assert e.age_from >= ADULT or e.kind == "saturn" or not GROWN_UP.search(said(e)), said(e)
        assert e.kind != "window" or e.age_from >= ADULT
    for line in life.summary:
        if line.label in ("Work", "Money", "Relationships"):
            assert line.text.startswith(LATER)
        elif line.label in ("Lately", "Right now"):
            assert not GROWN_UP.search(line.text), line.text
    for q in life.questions:
        if q.title in ("What kind of work suits me?", "What keeps a relationship going?"):
            assert q.text.startswith(LATER)


@pytest.mark.parametrize("key", EXAMPLES)
def test_a_reading_for_an_adult_is_left_as_it_was(key):
    chart, tree, born, tz = base(key)
    on = on_age(born, 35)
    reading, life = build_reading(chart, tree, on), life_at(key, 35)
    assert not any(c.intro.startswith(LATER) for c in reading.chapters)
    assert not any(LATER in x.text for x in (*life.summary, *life.questions))
    everything = [s for c in reading.chapters for s in c.statements] + read_day(chart, tree, on, tz).chapter.statements
    assert not any(x.startswith(NOTE) for s in everything for x in s.evidence)


@pytest.mark.parametrize("name", FROM_MOON)
def test_printed_transit_results_are_retold_for_the_young_only(name):
    for good, gist in FROM_MOON[name]:
        assert gist_for(gist, ADULT) == gist_for(gist, 70) == gist
        young = gist_for(gist, 8)
        assert young and not re.search(r"marri|marital|relationships|children|career", young), gist


@pytest.mark.parametrize("key", EXAMPLES)
def test_layers_never_say_yes_to_marriage_or_a_career_for_a_child(key):
    chart, tree, born, tz = base(key)

    def outcomes(years):
        return {b.house: b.outcome for b in read_layers(chart, tree, read_day(chart, tree, on_age(born, years), tz)).bhavas}
    for years in (6, 14):
        for house, out in outcomes(years).items():
            assert (REF in " ".join(out.timing.evidence)) == (house in GROWN)
            if house in GROWN:
                assert out.answer != "yes" and "adult life" in out.text and f"age {years}" in out.text
                assert out.title.startswith({"later": "Yes, but", "unclear": "Unclear", "effort": "No"}[out.answer])
    assert not any("adult life" in out.text for out in outcomes(30).values())


def test_some_children_do_get_yes_but_not_now():
    seen = [b.outcome.answer for key in EXAMPLES for b in read_layers(*base(key)[:2], read_day(
        *base(key)[:2], on_age(base(key)[2], 8), base(key)[3])).bhavas if b.house in GROWN]
    assert seen.count("later") >= 5 and len(set(seen)) == 3


@pytest.mark.parametrize("key", EXAMPLES)
def test_the_first_period_starts_at_birth(key):
    chart, tree, born, _ = base(key)
    assert birthday(tree) == born and active_periods(tree, tree.periods[0].start)


@pytest.mark.parametrize("born, on, years", [
    (date(2000, 2, 29), date(2018, 2, 28), 17), (date(2000, 2, 29), date(2018, 3, 1), 18), (date(1964, 3, 1), date(1969, 2, 28), 4),
    (date(1964, 3, 1), date(1969, 3, 1), 5), (date(2020, 1, 1), date(2020, 1, 1), 0)])
def test_age_is_counted_in_completed_years(born, on, years):
    assert age(born, on) == years


def test_a_child_over_the_api(repo, tmp_path):
    client = TestClient(create_app(repo, tmp_path), base_url="http://127.0.0.1")
    child = {"name": "Child", "gender": "Other", "birth_date": "2019-01-01", "birth_time": "10:00", "place": "Mumbai, India",
             "lat": 19.076, "lon": 72.8777, "timezone": "Asia/Kolkata"}
    ask = {"as_of": "2026-12-25"}
    life = client.post("/api/v1/analyse/life", params=ask, json=child).json()
    assert life["past"] and not any(GROWN_UP.search(f"{e['title']} {e['statement']['text']}") for e in life["past"])
    layers = client.post("/api/v1/analyse/layers", params=ask, json=child).json()
    assert layers["bhavas"][6]["outcome"]["answer"] != "yes" and "age 7" in layers["bhavas"][6]["outcome"]["text"]
    grown = client.post("/api/v1/analyse/life", params={"as_of": "2050-12-25"}, json=child).json()
    assert any(GROWN_UP.search(e["statement"]["text"]) for e in grown["past"] if e["age_from"] >= ADULT)
    assert "Desa-Kala-Patra" in client.get("/api/v1/meta").json()["glossary"]
