"""Every statement must come from the chart and name its source. Nothing here trusts the text the reading produces.

Positions are worked out again from Swiss Ephemeris, without the app's own chart code, and compared with each sentence.
"""
import re
from dataclasses import replace
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import pytest
import swisseph as swe

from celebrities import EXAMPLES
from jyotish.calc.chart import compute_chart
from jyotish.calc.dasha import dasha_tree
from jyotish.reading import vocabulary
from jyotish.reading.builder import build_reading
from jyotish.reading.day_reading import read_day
from jyotish.reading.layers import read_layers
from jyotish.reading.life import build_life
from jyotish.reading.varga_reading import read_vargas

ON = date(2026, 12, 23)
BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY, "Jupiter": swe.JUPITER,
          "Venus": swe.VENUS, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE}
SIGN = "Mesha Vrishabha Mithuna Karka Simha Kanya Tula Vrishchika Dhanus Makara Kumbha Meena".split()
LORD = "Mars Venus Mercury Moon Sun Mercury Venus Mars Jupiter Saturn Saturn Jupiter".split()
P, S = "|".join([*BODIES, "Ketu"]), "|".join(SIGN)

# Verses compared with the page scans of Santhanam's translation
VERSES = {"3.11-13", "3.12-13", "3.27", "6.33-41", "6.42-53", "7.1-8", "7.6-8", "7.13-16", "7.39-43", "11.2-13", "12.1-2", "26.2-5", "30.1-6", "30.7-12",
          "32.1-12", "32.13-17", "32.22-24", "32.31-34", "34.2-7", "34.2-13", "34.11-12", "34.13-14", "36.1-2", "36.3-4", "36.5-6",
          "37.5", "37.6", "37.7-10", "37.11-13", "38.1-4", "39.6-7", "39.21", "39.28", "39.33-34", "47.3-6", "72.3-6",
          "75.1-2", "80.47-49"}
# The only statements allowed to rest on general tradition alone
TRADITION = (r"Neecha Bhanga for |\w+ debilitated$|Kuja dosha \(2nd house|(Relationship|Career) window: |Sade Sati$|Asked$|Jupiter and Saturn on the \d+\w\w$")


@lru_cache(maxsize=None)
def places(key):
    """Signs of the Lagna and nine planets, from the ephemeris alone."""
    b = EXAMPLES[key].birth
    ut = b.local - timedelta(hours=b.tz_offset)
    jd = swe.julday(ut.year, ut.month, ut.day, ut.hour + ut.minute / 60 + ut.second / 3600)
    swe.set_sid_mode(swe.SIDM_LAHIRI)
    out = {n: int(swe.calc_ut(jd, i, swe.FLG_SIDEREAL)[0][0] // 30) for n, i in BODIES.items()}
    out["Ketu"] = (out["Rahu"] + 6) % 12
    out["Lagna"] = int(swe.houses_ex(jd, b.lat, b.lon, b"W", swe.FLG_SIDEREAL)[1][0] // 30)
    return out


@lru_cache(maxsize=None)
def everything(key):
    e = EXAMPLES[key]
    chart = compute_chart(e.birth)
    tree = dasha_tree(chart, e.birth)
    reading = build_reading(chart, tree, ON, e.gender)
    life = build_life(chart, tree, reading, e.birth.local.date())
    entries = [x for e in (*life.past, *life.ahead) for x in (e, *e.moments)]
    return {"reading": [(c.id, s) for c in reading.chapters for s in c.statements],
            "life": [(x.kind, x.statement) for x in entries],
            "questions": [("questions", replace(q, title="Asked")) for q in life.questions],
            "vargas": [(c.id, s) for c in read_vargas(chart) for s in c.statements],
            "day": [("day", s) for s in read_day(chart, tree, ON, 5.5).chapter.statements],
            "layers": [(x.id, s) for b in read_layers(chart, tree, read_day(chart, tree, ON, 5.5)).bhavas
                       for x in b.layers for s in (*x.statements, b.outcome.timing)]}


@pytest.mark.parametrize("key", EXAMPLES)
def test_every_placement_in_the_reading_is_where_the_ephemeris_puts_it(key):
    sky, checked = places(key), 0

    def house(name):
        return (sky[name] - sky["Lagna"]) % 12 + 1

    parts = everything(key)
    for _, s in (*parts["reading"], *parts["life"], *parts["questions"], *parts["layers"]):
        for line in (s.title, *s.evidence, *s.counter):
            for name, n, sign in re.findall(rf"\b({P}) (?:is )?in the (\d+)\w\w house,? (?:in )?({S})", line):
                assert (house(name), SIGN[sky[name]]) == (int(n), sign), line
                checked += 1
            for name, n in re.findall(rf"^({P}) is in the (\d+)\w\w, a (?:strong|difficult) house$", line):
                assert house(name) == int(n), line
                checked += 1
            for name, n in re.findall(rf"\b({P}) rules the (\d+)\w\w\b", line):
                assert LORD[(sky["Lagna"] + int(n) - 1) % 12] == name, line
                checked += 1
            for n, sign, name in re.findall(rf"is the (\d+)\w\w house, ruled by ({P})()", line):
                assert LORD[(sky["Lagna"] + int(n) - 1) % 12] == sign, line
                checked += 1
    assert checked > 60


@pytest.mark.parametrize("key", EXAMPLES)
def test_every_statement_names_a_checked_source(key):
    for part, items in everything(key).items():
        for chapter, s in items:
            ref, status = s.source.ref, s.source.status
            assert s.evidence, s.title
            if status == "bphs":
                verses = re.findall(r"\b\d+\.\d+(?:-\d+)?", ref)
                assert verses and all(v in VERSES or v.startswith("24.") for v in verses), ref
            elif status == "icas":
                assert ref.startswith("ICAS Predictive Astrology notes, "), ref
            elif status == "textbook":
                assert ref.startswith("P.V.R. Narasimha Rao") and "section" in ref and part != "reading", ref
            else:
                assert status == "tradition" and re.match(TRADITION, s.title), s.title


def test_most_of_the_birth_chart_reading_rests_on_bphs():
    found = [s.source.status for key in EXAMPLES for _, s in everything(key)["reading"]]
    assert found.count("bphs") / len(found) > 0.8


def test_vocabulary_tables_are_complete():
    assert len(vocabulary.SIGN_NATURE) == len(vocabulary.LAGNA) == len(vocabulary.MOON) == 12
    assert len(vocabulary.NAKSHATRA) == 27 and len(vocabulary.PLANETS) == 9 and len(vocabulary.FIELDS) == 7


def test_different_births_get_different_readings():
    texts = [tuple(s.text for part in everything(k).values() for _, s in part) for k in EXAMPLES]
    assert len(set(texts)) == len(EXAMPLES)


def test_limits_are_written_in_one_place():
    root = Path(__file__).parents[2]
    files = [*(root / "server/jyotish").rglob("*.py"), *(root / "web/src").rglob("*.ts*")]
    copies = r"(?:total|n) [<>]=? (?:25|30)\b|1800-01-01|2399-12-31|date\((?:1800|2399)|years: int = \d|next 8 years|(?:<|>=?) ?(?:25|30)\b(?! ?\*)[^\n]*(?:support|weak|'high'|'low')"
    found = [(f.name, m[0]) for f in files if f.name != "constants.py"
             for m in re.finditer(copies, f.read_text(encoding="utf-8"))]
    assert len(files) > 30 and found == []


def test_nothing_in_the_calculation_is_random_or_reads_the_clock():
    root = Path(__file__).parents[1] / "jyotish"
    files = [f for d in ("calc", "rules", "reading", "agent") for f in (root / d).glob("*.py")]
    found = [(f.name, m[0]) for f in files
             for m in re.finditer(r"import random|\.now\(|\.today\(|time\.time|urllib|requests|httpx|openai|anthropic",
                                  f.read_text(encoding="utf-8"))]
    assert len(files) > 12 and found == []
