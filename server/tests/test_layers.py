"""The three layers of each bhava, worked out again from the ephemeris without the app's own chart code."""
import re
from collections import Counter
from datetime import date, datetime, timedelta
from functools import lru_cache
from itertools import product

import pytest
import swisseph as swe
from celebrities import EXAMPLES
from fastapi.testclient import TestClient
from test_grounding import BODIES, LORD, SIGN, places
from test_reading import BANNED

from jyotish.api.app import create_app
from jyotish.calc.chart import compute_chart
from jyotish.calc.dasha import active_periods, dasha_tree
from jyotish.reading.day_reading import read_day
from jyotish.reading.layers import BHAVA_VARGA, decide, read_layers
from jyotish.reading.varga_reading import PLANS, read_vargas
from jyotish.rules.yogas import find_yogas

ON = date(2026, 12, 24)
MALEFIC, NODE = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}, {"Rahu", "Ketu"}
FULL = {"Mars": (4, 7, 8), "Jupiter": (5, 7, 9), "Saturn": (3, 7, 10), "Rahu": (5, 7, 9), "Ketu": (5, 7, 9)}
FRIEND = {"Sun": "Moon Mars Jupiter", "Moon": "Sun Mercury", "Mars": "Sun Moon Jupiter", "Mercury": "Sun Venus",
          "Jupiter": "Sun Moon Mars", "Venus": "Mercury Saturn", "Saturn": "Mercury Venus"}
ENEMY = {"Sun": "Venus Saturn", "Moon": "", "Mars": "Mercury", "Mercury": "Moon", "Jupiter": "Mercury Venus",
         "Venus": "Sun Moon", "Saturn": "Sun Moon Mars"}


@lru_cache(maxsize=None)
def worked(key, on=ON):
    e = EXAMPLES[key]
    chart = compute_chart(e.birth)
    tree = dasha_tree(chart, e.birth)
    day = read_day(chart, tree, on, 5.5)
    return chart, tree, day, read_layers(chart, tree, day, e.gender)


def sees(planet, sign):
    return {(sign + n - 1) % 12 for n in FULL.get(planet, (7,))}


def bodies_of(key):
    return {n: s for n, s in places(key).items() if n != "Lagna"}


@pytest.mark.parametrize("key", EXAMPLES)
def test_position_aspect_and_conjunction_match_the_ephemeris(key):
    sky, lagna, aspects = bodies_of(key), places(key)["Lagna"], 0
    waxing = worked(key)[0].waxing
    lone_mercury = not any(sky[m] == sky["Mercury"] for m in MALEFIC)
    kind = {"Jupiter", "Venus"} | ({"Moon"} if waxing else set()) | ({"Mercury"} if lone_mercury else set())
    for b in worked(key)[3].bhavas:
        sign, layer = (lagna + b.house - 1) % 12, b.layers[0]
        lord = LORD[sign]
        assert (b.lord, layer.first, layer.focus) == (lord, lagna, sign)
        assert {p.name: p.sign for p in layer.bodies} == sky
        got = {k: {(x.planet, x.sign) for x in layer.links if x.kind == k} for k in ("inside", "aspect", "conjunction")}
        assert got["inside"] == {(n, s) for n, s in sky.items() if s == sign}
        assert got["aspect"] == {(n, at) for n, s in sky.items() for at in {sign, sky[lord]} if at in sees(n, s)}
        assert got["conjunction"] == {(n, sky[lord]) for n, s in sky.items() if s == sky[lord] and n != lord}
        for x in layer.links:
            if x.kind == "aspect":
                assert x.tone == ("supportive" if x.planet in kind or x.planet == lord else "challenging"), (b.house, x)
                aspects += 1
    assert aspects > 20


@pytest.mark.parametrize("key", EXAMPLES)
def test_company_is_judged_by_relationship_and_the_nodes_are_not_counted(key):
    seen = 0
    for b in worked(key)[3].bhavas:
        statement = next(s for s in b.layers[0].statements if s.title.startswith("Conjunctions"))
        lines = [*statement.evidence, *statement.counter]
        for x in (x for x in b.layers[0].links if x.kind == "conjunction"):
            line = next(i for i in lines if f"is with {x.planet}" in i)
            seen += 1
            if "which makes" in line:
                continue
            if x.planet in NODE:
                assert x.tone == "neutral" and "not counted" in line
                continue
            # Planets in one sign are temporary enemies, which lowers the natural relationship by one step
            natural = (x.planet in FRIEND[b.lord].split()) - (x.planet in ENEMY[b.lord].split())
            expected = {1: "a neutral", 0: "an enemy", -1: "a great enemy"}[natural]
            assert line.endswith(expected) and x.tone == ("neutral" if natural == 1 else "challenging")
    assert seen or len(set(bodies_of(key).values())) == 9


EXALTED = {"Sun": 0, "Moon": 1, "Mars": 9, "Mercury": 5, "Jupiter": 3, "Venus": 11, "Saturn": 6}


def test_planets_inside_are_judged_by_the_relationship_with_the_lord():
    seen = Counter()
    for key in EXAMPLES:
        sky = bodies_of(key)
        for b in worked(key)[3].bhavas:
            for x in (x for x in b.layers[0].links if x.kind == "inside"):
                if x.planet in NODE:
                    assert x.tone == "neutral"
                    continue
                if x.planet == b.lord or EXALTED[x.planet] == x.sign:
                    score = 1
                elif (EXALTED[x.planet] + 6) % 12 == x.sign:
                    score = -1
                else:  # natural relationship, then one step up or down by where the lord is from the planet
                    near = (sky[b.lord] - sky[x.planet]) % 12 + 1 in (2, 3, 4, 10, 11, 12)
                    score = (b.lord in FRIEND[x.planet].split()) - (b.lord in ENEMY[x.planet].split()) + (1 if near else -1)
                    seen[score] += 1
                assert x.tone == ("supportive" if score > 0 else "challenging" if score < 0 else "neutral"), (key, b.house, x)
    assert all(seen[n] for n in (-2, -1, 0, 1, 2)), seen


def test_a_conjunction_that_makes_a_yoga_takes_its_tone():
    seen = Counter()
    for key, e in EXAMPLES.items():
        chart, _, _, layers = worked(key)
        tones = {(f.name, p): f.tone for f in find_yogas(chart, e.gender) for p in f.planets}
        for b in layers.bhavas:
            statement = next(s for s in b.layers[0].statements if s.title.startswith("Conjunctions"))
            for x in (x for x in b.layers[0].links if x.kind == "conjunction"):
                line = next(i for i in [*statement.evidence, *statement.counter] if f"is with {x.planet}" in i)
                if "which makes " in line:
                    assert x.tone == tones[line.split("which makes ")[1], x.planet]
                    assert (line in statement.counter) == ((x.tone == "supportive") == (statement.tone == "challenging"))
                    seen[x.tone] += 1
    assert seen["supportive"] and seen["challenging"], seen


@pytest.mark.parametrize("key", list(EXAMPLES)[:8])
def test_the_second_layer_marks_the_sign_it_judges(key):
    chart, _, _, layers = worked(key)
    for b in layers.bhavas:
        code, layer = BHAVA_VARGA[b.house], b.layers[1]
        first, signs = chart.lagna.vargas[code].sign, {p.name: p.vargas[code].sign for p in chart.planets}
        # D2 and D60 are read by the lord's part, D6 and D8 by their own 1st house, the rest by the bhava counted in them
        sign = signs[b.lord] if code in ("D2", "D60") else first if code in ("D6", "D8") else (first + b.house - 1) % 12
        assert (layer.first, layer.focus) == (first, sign)
        assert {x.planet for x in layer.links} == ({b.lord} if code in ("D2", "D60") else {n for n, s in signs.items() if s == sign})


@pytest.mark.parametrize("key", list(EXAMPLES)[:8])
def test_the_second_layer_repeats_the_divisional_chart_reading(key):
    chart, _, _, layers = worked(key)
    readings = {c.id: c for c in read_vargas(chart)}
    for b in layers.bhavas:
        code, layer = BHAVA_VARGA[b.house], b.layers[1]
        assert layer.title.startswith(f"{code} ")
        assert {p.name: p.sign for p in layer.bodies} == {p.name: p.vargas[code].sign for p in chart.planets}
        if b.house in (1, 12):
            assert layer.statements and all(b.lord in s.title or "D9" in s.title for s in layer.statements)
        else:
            assert (layer.statements, layer.verdict) == (readings[code].statements, readings[code].verdict)
            assert b.house in PLANS[code].lords or code in ("D6", "D8")


@pytest.mark.parametrize("key", list(EXAMPLES)[:8])
@pytest.mark.parametrize("on", [ON, date(2031, 6, 2)])
def test_gochara_uses_the_sky_of_the_day(key, on):
    _, _, day, layers = worked(key, on)
    noon = datetime(on.year, on.month, on.day, 12) - timedelta(hours=5.5)
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    now = {n: int(swe.calc_ut(swe.julday(noon.year, noon.month, noon.day, noon.hour + noon.minute / 60), i, swe.FLG_SIDEREAL)[0][0] // 30)
           for n, i in BODIES.items()}
    now["Ketu"] = (now["Rahu"] + 6) % 12
    birth, lagna = bodies_of(key), places(key)["Lagna"]
    for b in layers.bhavas:
        layer, sign = b.layers[2], (lagna + b.house - 1) % 12
        assert {p.name: p.sign for p in layer.bodies} == now
        touch, *rest = layer.statements
        points = {sign, birth[b.lord]}
        reached = [{p for p in points if p == now[n] or p in sees(n, now[n])} for n in ("Jupiter", "Saturn")]
        assert (touch.tone == "supportive") == bool(reached[0] & reached[1])
        assert ("Neither" in touch.text) == (not reached[0] and not reached[1])
        assert {s.title.split(" ")[0] for s in rest} == {b.lord, *(n for n, s in now.items() if s == sign)}
        assert all(s in day.chapter.statements for s in rest)


def test_the_outcome_follows_one_fixed_rule():
    tones = ("supportive", "mixed", "challenging")
    for birth, varga, gochara in product(tones, repeat=3):
        charts = {birth, varga}
        expected = ("unclear" if charts in ({"mixed"}, {"supportive", "challenging"}) else
                    "effort" if "challenging" in charts else "later" if gochara == "challenging" else "yes")
        assert decide(birth, varga, gochara) == expected
    # Gochara alone never turns a strained bhava into a yes, or a supported one into a no
    assert {decide("challenging", "challenging", t) for t in tones} == {"effort"}
    assert {decide("supportive", "supportive", t) for t in tones} == {"yes", "later"}


@pytest.mark.parametrize("key", EXAMPLES)
def test_each_verdict_counts_its_own_statements_and_the_words_agree(key):
    chart, tree, day, layers = worked(key)
    running = [p.lord for p in active_periods(tree, day.moment)]
    assert [b.house for b in layers.bhavas] == list(range(1, 13))
    for b in layers.bhavas:
        assert [x.id for x in b.layers] == ["birth", "varga", "gochara"]
        for layer in b.layers:
            tones = Counter(s.tone for s in layer.statements)
            up, down = tones["supportive"], tones["challenging"]
            assert layer.verdict.tone == ("supportive" if up > down else "challenging" if down > up else "mixed")
            assert (layer.verdict.supports, layer.verdict.strains) == (up, down)
            for s in layer.statements:
                assert s.evidence and s.text.endswith(".") and not re.search(BANNED, f"{s.title} {s.text}", re.I)
        out = b.outcome
        assert out.answer == decide(*(x.verdict.tone for x in b.layers))
        assert out.title.startswith({"yes": "Yes", "later": "Yes, but", "unclear": "Unclear", "effort": "No"}[out.answer])
        gochara = {"supportive": "Gochara helps", "mixed": "Gochara does not lean", "challenging": "Gochara is against"}
        assert gochara[b.layers[2].verdict.tone] in out.text
        assert "does not lean on this date, but" not in out.text
        linked = [n for n in running if LORD[(places(key)["Lagna"] + b.house - 1) % 12] == n
                  or places(key)[n] == (places(key)["Lagna"] + b.house - 1) % 12]
        assert [e.split(" ")[0] for e in out.timing.evidence if " runs the " in e] == linked


def test_uncounted_nodes_are_not_said_to_be_at_ease():
    told = [(s, x) for key in EXAMPLES for b in worked(key)[3].bhavas for s in b.layers[0].statements
            for x in ("Rahu", "Ketu") if re.search(r" at ease", s.text) and x in s.title]
    assert told and not any(x in s.text for s, x in told)


def test_sample_signs_are_named_as_the_sky_names_them():
    layer = worked(next(iter(EXAMPLES)))[3].bhavas[0].layers[0]
    assert SIGN[layer.first] in layer.statements[0].evidence[0]


BIRTH = {"name": "Sample", "gender": "Other", "birth_date": "1990-01-01", "birth_time": "10:00", "place": "Mumbai, India",
         "lat": 19.076, "lon": 72.8777, "timezone": "Asia/Kolkata"}


def test_layers_over_the_api(repo):
    client = TestClient(create_app(repo), base_url="http://127.0.0.1")
    kept = client.post("/api/v1/people", json=BIRTH).json()["id"]
    saved = client.get(f"/api/v1/people/{kept}/layers", params={"as_of": "2026-12-24"})
    assert saved.status_code == 200 and len(saved.json()["bhavas"]) == 12
    assert client.post("/api/v1/analyse/layers", params={"as_of": "2026-12-24"}, json=BIRTH).json() == saved.json()
    other = client.get(f"/api/v1/people/{kept}/layers", params={"as_of": "2031-06-02"}).json()
    assert other["bhavas"][6]["layers"][:2] == saved.json()["bhavas"][6]["layers"][:2]
    assert other["bhavas"][6]["layers"][2] != saved.json()["bhavas"][6]["layers"][2]
    timeless = {**BIRTH, "birth_time": None, "time_known": False}
    assert client.post("/api/v1/analyse/layers", json=timeless).status_code == 409
    assert client.get("/api/v1/people/nobody/layers").status_code == 404
