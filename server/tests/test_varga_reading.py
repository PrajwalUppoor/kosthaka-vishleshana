"""The written reading of each divisional chart."""
import re
from datetime import datetime

import pytest
from celebrities import EXAMPLES
from conftest import birth_of
from test_reading import BANNED

from jyotish.calc.chart import Birth, compute_chart
from jyotish.calc.vargas import SHASHTIAMSAS, VARGAS, shashtiamsa
from jyotish.reading.varga_reading import read_vargas

# The birth worked through in the ICAS notes. Its divisional charts are checked sign by sign in test_vargas.py.
# Lagna Vrishabha, so the lords are Venus 1 6, Mercury 2 5, Moon 3, Sun 4, Mars 7 12, Jupiter 8 11, Saturn 9 10.
NOTES = Birth(datetime(2019, 1, 1, 16, 37), 5.5, 12.9716, 77.5946)
UP, MID, DOWN = "supportive", "mixed", "challenging"


def chapters(birth):
    return {c.id: c for c in read_vargas(compute_chart(birth))}


def statements(birth, code):
    return {s.title: s for s in chapters(birth)[code].statements}


# Worked out by hand from the charts printed in the notes, before the code was written
EXPECTED = {
    "D3": {  # Lagna Makara
        "Rising sign of the D3": DOWN,            # Ketu inside; its lord Saturn is debilitated in Mesha
        "3rd lord Moon in the D3": DOWN,          # Mithuna, the 6th
        "3rd house of the D3": MID,               # Meena: Jupiter in its own sign, but Mars is there too
        "11th house of the D3": MID,              # Vrishchika: empty; its lord Mars in the 3rd, neither strong nor weak
        "Mars, significator of siblings, in the D3": MID,  # Meena, the 3rd
    },
    "D9": {  # Lagna Kanya
        "Rising sign of the D9": DOWN,            # Saturn inside; its lord Mercury in the 8th
        "7th lord Mars in the D9": DOWN,          # Simha, the 12th
        "7th house of the D9": UP,                # empty; its lord Jupiter in its own sign in the 4th
        "Venus, significator of marriage, in the D9": UP,  # Mithuna, the 10th
        "Strength of the planets in the D9": UP,  # Moon exalted, Sun and Jupiter in their own signs
    },
    "D10": {  # Lagna Tula
        "Rising sign of the D10": MID,            # Ketu inside; its lord Venus in the 10th
        "10th lord Saturn in the D10": DOWN,      # Vrishabha, the 8th
        "10th house of the D10": UP,              # Venus inside; its lord the Moon in the 9th
        "Sun, significator of standing, in the D10": DOWN,  # with Saturn in the 8th
        "Strength of the planets in the D10": UP,  # Mars exalted, Jupiter in its own sign
    },
    "D12": {  # Lagna Meena
        "4th lord Sun in the D12": UP,            # Mithuna, the 4th. The Sun also signifies the father, but is read once
        "9th lord Saturn in the D12": UP,
        "Moon, significator of the mother, in the D12": UP,  # Karka, its own sign
        "4th house of the D12": MID,              # Jupiter inside with the Sun and Saturn
    },
    "D24": {  # Lagna Mesha
        "Rising sign of the D24": UP,             # empty; its lord Mars in its own sign
        "2nd lord Mercury in the D24": UP,        # Simha, the 5th
        "4th lord Sun in the D24": DOWN,          # Kanya, the 6th
        "4th house of the D24": MID,              # Venus inside; its lord the Moon in the 12th
        "Jupiter, significator of learning, in the D24": DOWN,  # Kanya, the 6th
    },
}


@pytest.mark.parametrize("code", EXPECTED)
def test_against_hand_worked_charts(code):
    found = statements(NOTES, code)
    assert {title: found[title].tone for title in EXPECTED[code]} == EXPECTED[code]


def test_every_divisional_chart_is_read_in_order(chart):
    # The birth chart is the subject of the full reading, so it is not repeated here
    read = read_vargas(chart)
    assert [c.id for c in read] == [c for c in VARGAS if c != "D1"]
    assert all(c.statements and c.verdict and VARGAS[c.id].name in c.title for c in read)


@pytest.mark.parametrize("key", EXAMPLES)
def test_statements_are_evidenced_sourced_careful_and_not_repeated(key):
    for c in read_vargas(compute_chart(EXAMPLES[key].birth)):
        titles = [s.title for s in c.statements]
        assert len(titles) == len(set(titles)), (c.id, titles)
        for s in c.statements:
            assert s.evidence and s.source.ref and s.text, (c.id, s.title)
            assert not re.search(BANNED, " ".join([s.title, s.text, c.intro, c.verdict.text]), re.I), s.text
            assert not set(s.evidence) & set(s.counter), s.title
            # A chart that BPHS does not have must not claim BPHS as its source
            assert VARGAS[c.id].in_bphs or "BPHS" not in s.source.ref, (c.id, s.title)


def test_no_planet_is_counted_twice_for_one_subject(chart):
    for c in read_vargas(chart):
        named = [n for s in c.statements if " lord " in s.title or "significator" in s.title
                 for n in re.findall(r"^(?:.* lord )?(\w+)(?:,| in )", s.title)]
        assert named or c.id == "D60"
        assert len(named) == len(set(named)), (c.id, named)


def test_hora_reads_planets_by_the_hora_they_work_in():
    # BPHS 7.13-16. Slide 192 of the notes: Mercury and Jupiter are in the Sun's hora.
    found = statements(NOTES, "D2")
    assert found["2nd lord Mercury in the Sun’s hora"].tone == UP       # Mercury works in both
    assert found["11th lord Jupiter in the Sun’s hora"].tone == UP      # Jupiter, Sun and Mars work in the Sun's
    assert not any("house of the D2" in t or "Rising" in t for t in found)  # two signs cannot make twelve houses
    # Indira Gandhi, Karka Lagna: the Sun at 4 deg Vrishchika rules the 2nd, Venus at 21 deg Dhanus the 11th
    found = statements(EXAMPLES["Indira Gandhi"].birth, "D2")
    assert found["2nd lord Sun in the Moon’s hora"].tone == MID
    assert found["11th lord Venus in the Moon’s hora"].tone == UP


def test_kalamsa_rule():
    # BPHS 7.6-8: the house whose lord is in a benefic's kalamsa flourishes. It is silent about the rest.
    found = statements(NOTES, "D16")
    assert found["4th lord Sun in the D16"].tone == MID  # Simha, its own sign, and the Sun is no benefic
    others = found["Houses helped through the D16"]
    # Venus in Karka, Mercury in Dhanus, Moon in Mesha, Mars in Meena, Jupiter in Vrishabha, Saturn in Kanya. The Moon is
    # waning and Mercury sits with the Sun and Saturn, so only the signs of Jupiter and Venus count (BPHS 3.11).
    assert others.tone == "neutral"
    assert [e.split(",")[0] for e in others.evidence] == ["Mars", "Mercury", "Jupiter"]


NAMES = """Ghora Rakshasa Deva Kubera Yaksha Kinnara Bhrashta Kulaghna Garala Vahni Maya Purishaka Apampathi Marut Kaala
Sarpa Amrita Indu Mridu Komala Heramba Brahma Vishnu Maheswara Deva Ardra Kalinasa Kshiteesa Kamalakara Gulika Mrithyu
Kaala Davagni Ghora Yama Kantaka Sudha Amrita Poornachandra Vishadagdha Kulanasa Vamsakshaya Utpata Kaala Saumya Komala
Seetala Karaladamshtra Chandramukhi Praveena Kalapavaka Dandayudha Nirmala Saumya Kroora Atiseetala Amrita Payodhi
Bhramana Chandrarekha""".split()
MALEFIC = {1, 2, 7, 8, 9, 10, 11, 12, 15, 16, 30, 31, 32, 33, 34, 35, 36, 40, 41, 42, 43, 44, 48, 51, 52, 55, 59}


def test_shashtiamsa_table():
    # Printed pages 83 to 86 of BPHS: the order runs forwards in odd signs and backwards in even signs
    assert [n for n, _ in SHASHTIAMSAS] == NAMES
    assert {i + 1 for i, (_, good) in enumerate(SHASHTIAMSAS) if not good} == MALEFIC
    for part in range(60):
        middle = part / 2 + .25
        expected = (NAMES[part], part + 1 not in MALEFIC)
        assert shashtiamsa(middle) == expected                 # Mesha
        assert shashtiamsa(30 + 30 - middle) == expected       # Vrishabha
    assert shashtiamsa(0)[0] == "Ghora" and shashtiamsa(30)[0] == "Chandrarekha"
    assert shashtiamsa(1.5)[0] == "Kubera" and shashtiamsa(59.999)[0] == "Ghora"


def test_shashtiamsa_reading():
    # BPHS 7.6-8. By hand from the printed degrees and the book's table, e.g. Venus at 29 deg 49 of Tula is the 60th.
    found = statements(NOTES, "D60")
    assert {t: s.tone for t, s in found.items() if ", lord of " in t} == {
        "Sun, lord of the 4th, in Ghora": DOWN, "Moon, lord of the 3rd, in Chandramukhi": UP,
        "Mars, lord of the 7th and 12th, in Karaladamshtra": DOWN, "Mercury, lord of the 2nd and 5th, in Ghora": DOWN,
        "Jupiter, lord of the 8th and 11th, in Deva": UP, "Venus, lord of the 1st and 6th, in Chandrarekha": UP,
        "Saturn, lord of the 9th and 10th, in Yama": DOWN}
    # Nothing here rests on the D60 Lagna, which a minute or two of birth time can change
    assert not any("house of the D60" in " ".join([s.text, *s.evidence, *s.counter]) for s in found.values())


def test_strong_and_weak_planets(report):
    chart = compute_chart(birth_of(report))
    for c in read_vargas(chart):
        if c.id == "D2":
            continue
        s = next(s for s in c.statements if s.title.startswith("Strength of"))
        strong = {p.name for p in chart.planets if p.vargas[c.id].dignity in ("own", "exalted")}
        weak = {p.name for p in chart.planets if p.vargas[c.id].dignity == "debilitated"}
        expected = ("neutral" if not strong | weak else UP if len(strong) > len(weak)
                    else DOWN if len(weak) > len(strong) else MID)
        assert s.tone == expected
        lines = " ".join([*s.evidence, *s.counter])
        assert all(name in lines for name in strong | weak)


def test_sentences_name_the_sun_and_moon_properly():
    assert "what the Sun promises for education" in statements(NOTES, "D24")["4th lord Sun in the D24"].text
    for e in EXAMPLES.values():
        for c in read_vargas(compute_chart(e.birth)):
            for s in c.statements:
                assert not re.search(r"(^|promises for |what )(Sun|Moon)\b", s.text), s.text


def test_a_malefic_in_its_own_sign_helps_the_house_it_is_in():
    # Tilak's D9 has Vrishchika rising with Mars, its lord, alone in it
    rising = statements(EXAMPLES["Bal Gangadhar Tilak"].birth, "D9")["Rising sign of the D9"]
    assert rising.tone == UP and rising.evidence[1:] == ["Mars is inside, in its own sign"] and not rising.counter


def test_the_intro_says_what_was_looked_at():
    intros = {code: c.intro for code, c in chapters(NOTES).items()}
    assert intros["D24"] == "Judged for education, through the 2nd and 4th lords of the birth chart and this chart’s own houses."
    assert intros["D11"] == "Judged for recovery from loss, through the 1st lord of the birth chart and this chart’s own houses."
    assert intros["D60"].startswith("Judged for every area of life by the nature of the sixtieth part")


def test_health_chart_says_it_is_not_medical_advice(chart):
    assert "not medical advice" in next(c for c in read_vargas(chart) if c.id == "D6").intro
