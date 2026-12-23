import re
from dataclasses import asdict
from datetime import date

import pytest
from celebrities import EXAMPLES
from conftest import birth_of, by_year

from jyotish.calc.chart import compute_chart
from jyotish.calc.dasha import dasha_tree
from jyotish.reading.builder import build_reading
from jyotish.reading.lord_texts import LORD_TEXTS, sloka

TODAY = date(2026, 12, 23)
BANNED = r"\b(will (die|marry|divorce)|guarantee\w*|certainly|cure|disease|death|widow\w*|cancer)\b"


def read(birth, on=TODAY):
    chart = compute_chart(birth)
    return build_reading(chart, dasha_tree(chart, birth), on)


def test_all_144_lord_texts_exist_with_their_sloka():
    assert set(LORD_TEXTS) == {(lord, h) for lord in range(1, 13) for h in range(1, 13)}
    assert (sloka(1, 1), sloka(7, 1), sloka(12, 12)) == ("24.1", "24.73", "24.144")
    assert all(len(text) > 25 for _, text in LORD_TEXTS.values())


def test_reading_covers_every_part_of_the_chart(report):
    r = read(birth_of(report))
    ids = [c.id for c in r.chapters]
    assert ids == ["self", "career", "wealth", "relationships", "wellbeing", "current", "ahead", "yogas", "planets",
                   *[f"house-{h}" for h in range(1, 13)]]
    assert len(next(c for c in r.chapters if c.id == "planets").statements) == 9
    assert len(r.headline) == 4


def test_every_statement_is_evidenced_sourced_and_careful(report):
    for chapter in read(birth_of(report)).chapters:
        for s in chapter.statements:
            assert s.evidence and s.source.ref and s.text, (chapter.id, s.title)
            assert not re.search(BANNED, s.text, re.I), s.text
            assert not set(s.evidence) & set(s.counter), s.title


def test_opposing_factors_soften_a_verse(report):
    for chapter in read(birth_of(report)).chapters:
        for s in chapter.statements:
            if s.source.ref.startswith("BPHS 24.") and s.counter:
                assert s.tone == "mixed", s.title


def test_current_period_matches_the_written_report():
    r = read(by_year(1993), date(2026, 12, 21))
    current = next(c for c in r.chapters if c.id == "current")
    assert current.statements[-1].title == "Jupiter / Moon / Moon Pratyantardasha"


@pytest.mark.parametrize("on", [date(1950, 1, 1), date(2200, 1, 1)])
def test_dates_outside_the_cycle_still_read(on):
    r = read(by_year(1993), on)
    assert next(c for c in r.chapters if c.id == "current").statements == []


def test_dhana_yoga_reaches_the_wealth_chapter():
    birth = EXAMPLES["Bansi Lal"].birth
    chapters = {c.id: [s.title for s in c.statements] for c in read(birth).chapters}
    assert "Dhana yoga of the house lords" in chapters["wealth"] and "Arishta yoga" in chapters["yogas"]


def test_reading_is_deterministic():
    assert asdict(read(by_year(1998))) == asdict(read(by_year(1998)))


def test_harsh_aspect_from_own_or_trine_lord_is_softened():
    r = read(by_year(1993))
    seventh = next(c for c in r.chapters if c.id == "house-7")
    aspects = next(s for s in seventh.statements if s.title.startswith("Aspects"))
    assert aspects.tone == "mixed" and any("Mars rules this house" in c for c in aspects.counter)


def test_verdicts_follow_the_statements_and_name_a_reason(report):
    for c in read(birth_of(report)).chapters:
        if c.verdict:
            up = [s.title for s in c.statements if s.tone == "supportive"]
            down = [s.title for s in c.statements if s.tone == "challenging"]
            expected = "supportive" if len(up) > len(down) else "challenging" if len(down) > len(up) else "mixed"
            assert (c.verdict.tone, c.verdict.supports, c.verdict.strains) == (expected, len(up), len(down))
            reason = {"supportive": up, "challenging": down, "mixed": up}[expected]
            assert not reason or reason[0].split()[-1] in c.verdict.text
