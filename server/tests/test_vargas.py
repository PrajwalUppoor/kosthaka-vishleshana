"""The divisional charts against printed sources that were typed in from the page, not from the code:

- the tables ("speculums") of BPHS chapter 6, Santhanam's edition, volume 1, printed pages 69 to 84;
- the charts worked through in the ICAS mathematical astrology notes, slides 192 to 221, for one birth;
- the rules and worked examples of P.V.R. Narasimha Rao, "Vedic Astrology: An Integrated Approach", section 6.2. It is
  the only source here for D5, D6, D8 and D11, which BPHS and the notes do not have.
"""
from dataclasses import replace
from datetime import datetime, timedelta
from fractions import Fraction

import pytest
from conftest import birth_of

from jyotish.calc.chart import Birth, compute_chart
from jyotish.calc.sensitivity import sensitivity
from jyotish.calc.vargas import VARGAS, varga_sign
from jyotish.constants import NINE

# One line per division, one column per birth sign, signs numbered 1 (Mesha) to 12 (Meena) as in the book.
# From D16 on, a line serves every twelfth division: the first line is also the 13th, 25th and so on.
TABLES = {
    "D3": """1 2 3 4 5 6 7 8 9 10 11 12
             5 6 7 8 9 10 11 12 1 2 3 4
             9 10 11 12 1 2 3 4 5 6 7 8""",
    "D4": """1 2 3 4 5 6 7 8 9 10 11 12
             4 5 6 7 8 9 10 11 12 1 2 3
             7 8 9 10 11 12 1 2 3 4 5 6
             10 11 12 1 2 3 4 5 6 7 8 9""",
    "D7": """1 8 3 10 5 12 7 2 9 4 11 6
             2 9 4 11 6 1 8 3 10 5 12 7
             3 10 5 12 7 2 9 4 11 6 1 8
             4 11 6 1 8 3 10 5 12 7 2 9
             5 12 7 2 9 4 11 6 1 8 3 10
             6 1 8 3 10 5 12 7 2 9 4 11
             7 2 9 4 11 6 1 8 3 10 5 12""",
    "D9": """1 10 7 4 1 10 7 4 1 10 7 4
             2 11 8 5 2 11 8 5 2 11 8 5
             3 12 9 6 3 12 9 6 3 12 9 6
             4 1 10 7 4 1 10 7 4 1 10 7
             5 2 11 8 5 2 11 8 5 2 11 8
             6 3 12 9 6 3 12 9 6 3 12 9
             7 4 1 10 7 4 1 10 7 4 1 10
             8 5 2 11 8 5 2 11 8 5 2 11
             9 6 3 12 9 6 3 12 9 6 3 12""",
    "D10": """1 10 3 12 5 2 7 4 9 6 11 8
              2 11 4 1 6 3 8 5 10 7 12 9
              3 12 5 2 7 4 9 6 11 8 1 10
              4 1 6 3 8 5 10 7 12 9 2 11
              5 2 7 4 9 6 11 8 1 10 3 12
              6 3 8 5 10 7 12 9 2 11 4 1
              7 4 9 6 11 8 1 10 3 12 5 2
              8 5 10 7 12 9 2 11 4 1 6 3
              9 6 11 8 1 10 3 12 5 2 7 4
              10 7 12 9 2 11 4 1 6 3 8 5""",
    "D12": """1 2 3 4 5 6 7 8 9 10 11 12
              2 3 4 5 6 7 8 9 10 11 12 1
              3 4 5 6 7 8 9 10 11 12 1 2
              4 5 6 7 8 9 10 11 12 1 2 3
              5 6 7 8 9 10 11 12 1 2 3 4
              6 7 8 9 10 11 12 1 2 3 4 5
              7 8 9 10 11 12 1 2 3 4 5 6
              8 9 10 11 12 1 2 3 4 5 6 7
              9 10 11 12 1 2 3 4 5 6 7 8
              10 11 12 1 2 3 4 5 6 7 8 9
              11 12 1 2 3 4 5 6 7 8 9 10
              12 1 2 3 4 5 6 7 8 9 10 11""",
    # The 11th line prints 3 under sign 3, between 4 and 6. The 7th and 11th signs, which share its start, have 5.
    "D27": """1 4 7 10 1 4 7 10 1 4 7 10
              2 5 8 11 2 5 8 11 2 5 8 11
              3 6 9 12 3 6 9 12 3 6 9 12
              4 7 10 1 4 7 10 1 4 7 10 1
              5 8 11 2 5 8 11 2 5 8 11 2
              6 9 12 3 6 9 12 3 6 9 12 3
              7 10 1 4 7 10 1 4 7 10 1 4
              8 11 2 5 8 11 2 5 8 11 2 5
              9 12 3 6 9 12 3 6 9 12 3 6
              10 1 4 7 10 1 4 7 10 1 4 7
              11 2 5 8 11 2 5 8 11 2 5 8
              12 3 6 9 12 3 6 9 12 3 6 9""",
    "D40": """1 7 1 7 1 7 1 7 1 7 1 7
              2 8 2 8 2 8 2 8 2 8 2 8
              3 9 3 9 3 9 3 9 3 9 3 9
              4 10 4 10 4 10 4 10 4 10 4 10
              5 11 5 11 5 11 5 11 5 11 5 11
              6 12 6 12 6 12 6 12 6 12 6 12
              7 1 7 1 7 1 7 1 7 1 7 1
              8 2 8 2 8 2 8 2 8 2 8 2
              9 3 9 3 9 3 9 3 9 3 9 3
              10 4 10 4 10 4 10 4 10 4 10 4
              11 5 11 5 11 5 11 5 11 5 11 5
              12 6 12 6 12 6 12 6 12 6 12 6""",
    "D45": """1 5 9 1 5 9 1 5 9 1 5 9
              2 6 10 2 6 10 2 6 10 2 6 10
              3 7 11 3 7 11 3 7 11 3 7 11
              4 8 12 4 8 12 4 8 12 4 8 12
              5 9 1 5 9 1 5 9 1 5 9 1
              6 10 2 6 10 2 6 10 2 6 10 2
              7 11 3 7 11 3 7 11 3 7 11 3
              8 12 4 8 12 4 8 12 4 8 12 4
              9 1 5 9 1 5 9 1 5 9 1 5
              10 2 6 10 2 6 10 2 6 10 2 6
              11 3 7 11 3 7 11 3 7 11 3 7
              12 4 8 12 4 8 12 4 8 12 4 8""",
}
# These tables are printed by kind of sign instead: first, second and third columns repeat across the zodiac
_BY_KIND = {
    "D5": ("Ar Aq Sg Ge Li", "Ta Vi Pi Cp Sc"),
    "D6": ("Ar Ta Ge Cn Le Vi", "Li Sc Sg Cp Aq Pi"),
    "D8": ("Ar Ta Ge Cn Le Vi Li Sc", "Sg Cp Aq Pi Ar Ta Ge Cn", "Le Vi Li Sc Sg Cp Aq Pi"),
    "D16": ("Ar Ta Ge Cn Le Vi Li Sc Sg Cp Aq Pi", "Le Vi Li Sc Sg Cp Aq Pi Ar Ta Ge Cn", "Sg Cp Aq Pi Ar Ta Ge Cn Le Vi Li Sc"),
    "D20": ("Ar Ta Ge Cn Le Vi Li Sc Sg Cp Aq Pi", "Sg Cp Aq Pi Ar Ta Ge Cn Le Vi Li Sc", "Le Vi Li Sc Sg Cp Aq Pi Ar Ta Ge Cn"),
    "D24": ("Le Vi Li Sc Sg Cp Aq Pi Ar Ta Ge Cn", "Cn Le Vi Li Sc Sg Cp Aq Pi Ar Ta Ge"),
}
ABBR = "Ar Ta Ge Cn Le Vi Li Sc Sg Cp Aq Pi".split()
UNEVEN = {  # D30: (degrees, sign) in order, for odd and even signs
    0: ((5, "Ar"), (5, "Aq"), (8, "Sg"), (7, "Ge"), (5, "Li")),
    1: ((5, "Ta"), (7, "Vi"), (8, "Pi"), (5, "Cp"), (5, "Sc")),
}


def printed(code: str, sign: int, part: int) -> int:
    if code in _BY_KIND:
        columns = _BY_KIND[code]
        return ABBR.index(columns[sign % len(columns)].split()[part % 12])
    rows = [[int(n) for n in line.split()] for line in TABLES[code].splitlines()]
    return rows[part % 12][sign] - 1


@pytest.mark.parametrize("code", [*TABLES, *_BY_KIND])
def test_every_cell_of_the_printed_table(code):
    parts = int(code[1:])
    for sign in range(12):
        for part in range(parts):
            start, size = sign * 30 + part * 30 / parts, 30 / parts
            for lon in (start + 1e-6, start + size / 2, start + size - 1e-6):
                assert varga_sign(code, lon) == printed(code, sign, part), (sign + 1, part + 1, lon)


def test_rudramsa_counts_backwards_to_its_first_sign():
    # Count from Mesha to the sign, then the same number backwards from Mesha: Mithuna is 3rd, so its parts start in Kumbha
    starts = "Ar Pi Aq Cp Sg Sc Li Vi Le Cn Ge Ta".split()
    size = 30 / 11
    for sign, start in enumerate(starts):
        for part in range(11):
            for within in (1e-6, size / 2, size - 1e-6):
                lon = sign * 30 + part * size + within
                assert varga_sign("D11", lon) == (ABBR.index(start) + part) % 12
                assert varga_sign("D11", lon) == int(lon * 11 // 30) % 12  # the same rule, as a single multiplication


# Examples 11 to 26 of the book: chart, sign and degree in the birth chart, sign in the divisional chart. Two have slips:
# - 15 (D8) ends "Mercury is in Le", but its own working says "the 3rd from Le is Li. So the 3rd part in Ge goes into Li".
# - 23 (D27) says "the 10th from Li is Le". The 10th from Li is Cn, as the BPHS table also prints (10th line, sign 3).
@pytest.mark.parametrize("code,sign,degree,expected", [
    ("D3", "Ge", 3, "Ge"), ("D3", "Ge", 19, "Li"), ("D3", "Ge", 21, "Aq"),
    ("D4", "Ta", 3, "Ta"), ("D4", "Ta", 14, "Le"), ("D4", "Ta", 23, "Aq"),
    ("D6", "Ge", 11, "Ge"), ("D6", "Sc", 19, "Cp"), ("D7", "Ge", 10, "Le"), ("D7", "Vi", 19, "Cn"),
    ("D8", "Ge", 10, "Li"), ("D8", "Sc", 19, "Ta"), ("D9", "Ge", 11, "Cp"), ("D9", "Sc", 19, "Sg"),
    ("D10", "Ge", 10, "Vi"), ("D10", "Sc", 19, "Cp"), ("D11", "Ge", 11, "Ge"), ("D11", "Sc", 19, "Pi"),
    ("D12", "Ge", 11, "Li"), ("D12", "Sc", 19, "Ge"), ("D16", "Ge", 11, "Ta"), ("D16", "Sc", 19, "Ge"),
    ("D20", "Ge", 11, "Pi"), ("D20", "Sc", 19, "Sg"), ("D24", "Ge", 11, "Ar"), ("D24", "Sc", 19, "Li"),
    ("D27", "Ge", 11, "Cn"), ("D27", "Sc", 19, "Ge"), ("D40", "Ge", 11, "Ge"), ("D40", "Sc", 19, "Sc"),
    ("D45", "Ge", 11, "Ar"), ("D45", "Sc", 19, "Sg"), ("D60", "Sc", 12 + 58 / 60, "Sg"),
])
def test_worked_example_in_the_book(code, sign, degree, expected):
    assert ABBR[varga_sign(code, ABBR.index(sign) * 30 + degree)] == expected


def test_hora_table():
    # Page 69: the Sun's half comes first in odd signs and the Moon's half first in even signs
    for sign in range(12):
        halves = ("Le", "Cn") if sign % 2 == 0 else ("Cn", "Le")
        for half, expected in enumerate(halves):
            for degree in (0, 7, 14.999999):
                assert varga_sign("D2", sign * 30 + half * 15 + degree) == ABBR.index(expected)


def test_trimsamsa_table():
    for sign in range(12):
        start = sign * 30
        for size, expected in UNEVEN[sign % 2]:
            for lon in (start, start + size / 2, start + size - 1e-6):
                assert varga_sign("D30", lon) == ABBR.index(expected), lon
            start += size


def test_shashtiamsa_example():
    # BPHS prints no table for D60. Page 83: Venus at 13 deg 25 min of Capricorn falls in Pisces.
    assert varga_sign("D60", 270 + 13 + 25 / 60) == ABBR.index("Pi")
    # The rule counts on from the sign itself, so each sign's sixty parts go round the zodiac five times
    for sign in range(12):
        assert [varga_sign("D60", sign * 30 + n / 2 + .25) for n in range(60)] == [(sign + n) % 12 for n in range(60)]


@pytest.mark.parametrize("code", [c for c in VARGAS if c not in ("D1", "D30")])
def test_a_division_begins_exactly_on_its_boundary(code):
    # Exact fractions decide the part, so rounding in the code cannot hide. 10 deg 00 begins the 4th navamsa.
    parts = int(code[1:])
    for quarter in range(120):
        degree = Fraction(quarter, 4)
        middle = float((int(degree * parts / 30) + Fraction(1, 2)) * 30 / parts)
        for sign in range(12):
            assert varga_sign(code, sign * 30 + float(degree)) == varga_sign(code, sign * 30 + middle), (sign, degree)


def test_the_last_instant_of_a_sign_stays_in_its_last_division():
    just_under = 29.999999999999996
    for code in VARGAS:
        assert varga_sign(code, just_under) == varga_sign(code, 29.9999)


# ICAS slides 192 to 221: born 1 January 2019, 16:37, Bangalore.
# D20, D27, D40 and D60 leave out the Lagna. On the D60 slide the chart prints "Ven Sat" in Virgo although Saturn is
# already in Libra; the working beside it says "Place the Sun in Virgo", so the second name is read as the Sun.
ICAS = {
    "D2": "Cn: Rahu Venus Moon Saturn Sun Mars Ketu; Le: Lagna Jupiter Mercury",
    "D3": "Pi: Jupiter Mars; Ar: Sun Saturn; Ge: Venus Moon; Cn: Rahu; Cp: Ketu Lagna; Sg: Mercury",
    "D4": "Pi: Mars; Ta: Jupiter; Ge: Saturn Sun; Cn: Rahu Venus Moon; Aq: Lagna; Cp: Ketu; Sg: Mercury",
    "D7": "Pi: Moon Sun; Ar: Saturn Venus; Ta: Lagna; Cn: Ketu; Cp: Rahu; Sg: Mercury; Li: Mars; Vi: Jupiter",
    "D9": "Ar: Mercury; Ta: Moon; Ge: Venus; Aq: Ketu; Le: Rahu Mars Sun; Sg: Jupiter; Vi: Saturn Lagna",
    "D10": "Ar: Rahu; Ta: Sun Saturn; Ge: Moon; Cn: Venus; Cp: Mars; Sg: Mercury Jupiter; Li: Lagna Ketu",
    "D12": "Pi: Lagna; Ta: Mars; Ge: Saturn Jupiter Sun; Aq: Ketu; Cn: Moon; Le: Rahu; Sg: Mercury; Vi: Venus",
    "D16": "Pi: Mars; Ar: Moon; Ta: Rahu Ketu Jupiter; Cn: Venus; Le: Sun; Sg: Mercury; Li: Lagna; Vi: Saturn",
    "D20": "Ge: Rahu Ketu; Cn: Saturn Sun; Le: Mercury Moon; Sg: Mars; Sc: Jupiter Venus",
    "D24": "Pi: Moon; Ar: Lagna; Cn: Venus; Le: Mercury; Sc: Mars; Vi: Rahu Saturn Sun Ketu Jupiter",
    "D27": "Ar: Rahu Jupiter Mercury; Ge: Mars Sun; Cn: Saturn Moon; Sg: Venus; Li: Ketu",
    "D30": "Pi: Jupiter; Ar: Mercury; Ta: Rahu Ketu; Ge: Moon; Sg: Sun Saturn; Sc: Lagna; Li: Venus; Vi: Mars",
    "D40": "Pi: Saturn; Ar: Mercury; Ge: Mars; Aq: Rahu Ketu Sun; Cn: Venus; Sg: Moon; Vi: Jupiter",
    "D45": "Ar: Moon; Cp: Saturn Lagna; Sg: Venus Mercury Sun; Li: Jupiter; Vi: Rahu Ketu Mars",
    "D60": "Pi: Mars; Cn: Ketu; Cp: Rahu; Sg: Mercury; Li: Saturn Jupiter Moon; Vi: Venus Sun",
}


@pytest.mark.parametrize("code", ICAS)
def test_worked_chart_in_the_notes(code):
    chart = compute_chart(Birth(datetime(2019, 1, 1, 16, 37), 5.5, 12.9716, 77.5946))
    expected = {name: ABBR.index(sign) for sign, names in (cell.split(": ") for cell in ICAS[code].split("; "))
                for name in names.split()}
    assert set(expected) | {"Lagna"} == {*NINE, "Lagna"}
    points = {p.name: p for p in (chart.lagna, *chart.planets)}
    assert {name: points[name].vargas[code].sign for name in expected} == expected
    # Houses are counted from that chart's own Lagna
    lagna = points["Lagna"].vargas[code].sign
    assert all(p.vargas[code].house == (p.vargas[code].sign - lagna) % 12 + 1 for p in points.values())


def test_all_twenty_are_present_and_in_order(chart):
    # BPHS 6.2-4 names sixteen, the birth chart included
    sixteen = [1, 2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 30, 40, 45, 60]
    assert [int(c[1:]) for c in VARGAS] == sorted([*sixteen, 5, 6, 8, 11])
    assert [int(c[1:]) for c, v in VARGAS.items() if v.in_bphs] == sixteen
    for point in (chart.lagna, *chart.planets):
        assert list(point.vargas) == list(VARGAS)[1:]
        assert (point.d9, point.d10) == (point.vargas["D9"], point.vargas["D10"])
        assert varga_sign("D1", point.longitude) == point.sign


def test_dignity_in_a_divisional_chart():
    points = {p.name: p for p in compute_chart(Birth(datetime(2019, 1, 1, 16, 37), 5.5, 12.9716, 77.5946)).planets}
    assert points["Moon"].vargas["D9"].dignity == "exalted"      # Vrishabha
    assert points["Sun"].vargas["D9"].dignity == "own"           # Simha
    assert points["Mars"].vargas["D12"].dignity is None          # Vrishabha
    assert points["Venus"].vargas["D12"].dignity == "debilitated"  # Kanya
    assert points["Rahu"].vargas["D9"].dignity is None           # the nodes are not given one


def test_how_long_each_lagna_holds(report):
    birth = birth_of(report)
    holds = sensitivity(birth).lagna_holds
    assert list(holds) == list(VARGAS)

    def lagna(code: str, seconds: int) -> int:
        point = compute_chart(replace(birth, local=birth.local + timedelta(seconds=seconds))).lagna
        return point.sign if code == "D1" else point.vargas[code].sign

    for code in VARGAS:
        for direction, factor in (("earlier", -1), ("later", 1)):
            seconds = holds[code][direction]
            if seconds is None:
                assert lagna(code, factor * 600) == lagna(code, 0)
            else:
                assert lagna(code, factor * (seconds - 5)) == lagna(code, 0) != lagna(code, factor * seconds)
    # Half a degree of Lagna takes from about one to three minutes in India, so a D60 Lagna never holds for long
    assert holds["D60"]["earlier"] + holds["D60"]["later"] < 200
