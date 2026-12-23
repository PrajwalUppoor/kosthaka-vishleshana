"""Transits for one day. Expectations are typed from P.V.R. Narasimha Rao's textbook, chapters 25-26."""
import re
from datetime import date, datetime, timedelta

import pytest

from celebrities import EXAMPLES
from jyotish.calc import ephemeris as eph
from jyotish.calc.chart import Birth, compute_chart
from jyotish.calc.dasha import dasha_tree
from jyotish.calc.transits import entered_sign, moves, sky
from jyotish.constants import NAKSHATRAS, NINE, SEVEN, SIGNS, house_from
from jyotish.reading.day_reading import read_day
from jyotish.rules.gochara import (FROM_MOON, UNDECIDED, VEDHA, kakshya_lord, latta, murthi, obstructors,
                                   supported_kakshya, tara)
from test_reading import BANNED

IST = 5.5


def jd(year, month, day, hour=0, minute=0, tz=IST):
    return eph.julian_day(eph.to_utc(datetime(year, month, day, hour, minute), tz))


def star(name):
    return NAKSHATRAS.index(name)


def signs_at(moment):
    return {n: int(eph.position(moment, n)[0] // 30) for n in NINE}


# --- tables ----------------------------------------------------------------------------------

SNAPSHOT = {  # tables 53-59, houses 1 to 12: G good, b bad
    "Sun": "bbGbbGbbbGGb", "Moon": "GbGbbGGbbGGb", "Mars": "bbGbbGbbbbGb", "Mercury": "bGbGbGbGbGGb",
    "Jupiter": "bGbbGbGbGbGb", "Venus": "GGGGGbbbGbGb", "Saturn": "bbGbbGbbbbGb"}


@pytest.mark.parametrize("planet", SEVEN)
def test_good_and_bad_places_match_the_printed_tables(planet):
    for house, mark in enumerate(SNAPSHOT[planet], 1):
        if (planet, house) in UNDECIDED:
            continue
        assert FROM_MOON[planet][house - 1][0] == (mark == "G"), (planet, house)
    good = {h for h, m in enumerate(SNAPSHOT[planet], 1) if m == "G"}
    assert set(VEDHA[planet]) - {h for p, h in UNDECIDED if p == planet} == good


def test_only_venus_in_the_8th_and_12th_is_left_open():
    # Table 58 calls both bad, table 63 lists both as auspicious
    assert UNDECIDED == {("Venus", 8), ("Venus", 12)}


def test_nodes_behave_like_saturn_and_mars():
    assert FROM_MOON["Rahu"] == FROM_MOON["Saturn"] and FROM_MOON["Ketu"] == FROM_MOON["Mars"]


def test_wording_stays_within_tendencies():
    for rows in FROM_MOON.values():
        assert len(rows) == 12
        for _, gist in rows:
            assert not re.search(BANNED + r"|imprison|illness|accident", gist, re.I), gist


@pytest.mark.parametrize("houses, name, good", [
    ((1, 6, 11), "gold", True), ((2, 5, 9), "silver", True), ((3, 7, 10), "copper", False), ((4, 8, 12), "iron", False)])
def test_murthi_table(houses, name, good):
    assert all(murthi(h) == (name, good) for h in houses)


def test_taras_count_from_the_birth_star_inclusively():
    assert tara(star("Magha"), star("Swati"))[:2] == (6, "Sadhana")               # section 26.4.1
    assert tara(star("Uttara Bhadrapada"), star("Krittika"))[:2] == (5, "Pratyak")
    assert tara(star("Uttara Bhadrapada"), star("Mrigashira"))[:2] == (7, "Naidhana")
    tones = "".join({True: "G", False: "b", None: "-"}[tara(0, n)[2]] for n in range(27))
    assert tones == "-GbGbGbGG" * 3


def test_latta_table_70():
    expected = {"Sun": ("Jyeshtha", "Bharani"), "Moon": ("Hasta", "Mula"), "Mars": ("Purva Phalguni", "Hasta"),
                "Mercury": ("Mula", "Hasta"), "Jupiter": ("Purva Ashadha", "Purva Bhadrapada"),
                "Venus": ("Vishakha", "Uttara Phalguni"), "Saturn": ("Uttara Bhadrapada", "Ardra"),
                "Rahu": ("Hasta", "Mrigashira")}
    for planet, (at, kicks) in expected.items():
        assert latta(planet, star(at)) == star(kicks), planet
    assert latta("Ketu", 0) is None  # the book gives none


@pytest.mark.parametrize("degree, lord", [
    (0, "Saturn"), (3.74, "Saturn"), (3.75, "Jupiter"), (7.5, "Mars"), (11.25, "Sun"), (16, "Venus"),
    (18.75, "Mercury"), (24, "Moon"), (26.25, "Lagna"), (29.999, "Lagna"), (4, "Jupiter")])
def test_kakshya_table_60(degree, lord):
    assert kakshya_lord(degree) == lord


# --- worked examples -------------------------------------------------------------------------

def test_indira_gandhi_example_110():
    chart = compute_chart(EXAMPLES["Indira Gandhi"].birth)
    moment = jd(1984, 10, 31, 12, 35)  # when the Sun is at the printed 14°24' of Tula
    assert abs(eph.position(moment, "Sun")[0] - (180 + 14.4)) < 1 / 60
    lords, helped = {}, []
    for name in SEVEN:
        lon = eph.position(moment, name)[0]
        lords[name] = kakshya_lord(lon % 30)
        if supported_kakshya(chart, name, lon):
            helped.append(name)
    assert lords == {"Sun": "Sun", "Moon": "Sun", "Mars": "Moon", "Mercury": "Lagna", "Jupiter": "Venus",
                     "Venus": "Mercury", "Saturn": "Moon"}
    assert helped == ["Moon", "Mercury"]


def test_mercury_enters_mithuna_as_printed():
    # The book prints 15:06. Its positions run up to 40" ahead of ours, so compare the position, not the clock
    printed, entry = jd(2000, 5, 26, 15, 6), entered_sign("Mercury", jd(2000, 6, 20))
    assert abs(eph.position(printed, "Mercury")[0] - 60) < 1 / 60
    assert abs(eph.position(printed, "Moon")[0] - (300 + 10 + 29 / 60)) < 1 / 60
    assert abs(eph.position(entry, "Mercury")[0] - 60) < 0.1 / 3600
    moon = eph.position(entry, "Moon")[0]
    assert SIGNS[int(moon // 30)] == "Kumbha" and 10 < moon % 30 < 11
    kumbha, meena = 10, 11
    assert murthi(house_from(int(moon // 30), kumbha))[0] == "gold"
    assert murthi(house_from(int(moon // 30), meena))[0] == "iron"


def test_the_suns_forms_in_early_2000_for_a_tula_moon():
    # Section 26.6: copper in Makara, iron in Kumbha
    for day, form in ((jd(2000, 2, 1), "copper"), (jd(2000, 3, 1), "iron")):
        moon = int(eph.position(entered_sign("Sun", day), "Moon")[0] // 30)
        assert murthi(house_from(moon, SIGNS.index("Tula")))[0] == form


def test_a_retrograde_planet_counts_its_latest_entry():
    # Saturn: into Makara 24 Jan 2020, Kumbha 29 Apr 2022, back to Makara 12 Jul 2022
    entry = entered_sign("Saturn", jd(2022, 9, 1))
    assert abs(entry - jd(2022, 7, 12, 12)) < 1.5
    before, after = (int(eph.position(entry + d, "Saturn")[0] // 30) for d in (-0.01, 0.01))
    assert (SIGNS[before], SIGNS[after]) == ("Kumbha", "Makara")


def test_bill_gates_mercury_is_obstructed():
    # Section 26.3: Moon in Meena, 8 June 2000, several planets in Vrishabha. Mars beside Mercury does not lift it.
    houses = {n: house_from(s, SIGNS.index("Meena")) for n, s in signs_at(jd(2000, 6, 8, 12)).items()}
    assert houses["Mercury"] == houses["Mars"] == 4
    assert obstructors("Mercury", houses) == ["Sun", "Jupiter", "Venus", "Saturn"]


def test_father_and_son_pairs_do_not_obstruct():
    far = {n: 99 for n in NINE}
    assert obstructors("Sun", {**far, "Sun": 3, "Saturn": 9, "Mars": 9}) == ["Mars"]
    assert obstructors("Saturn", {**far, "Saturn": 11, "Sun": 5}) == []
    assert obstructors("Moon", {**far, "Moon": 1, "Mercury": 5}) == []
    assert obstructors("Mercury", {**far, "Mercury": 2, "Moon": 5}) == []
    assert obstructors("Sun", {**far, "Sun": 1, "Mars": 9}) == []  # nothing good to obstruct


# --- the day ---------------------------------------------------------------------------------

def test_moves_during_a_day_have_clock_times():
    found = moves(date(2000, 5, 26), IST)
    entry = next(m for m in found if m.body == "Mercury" and m.kind == "sign")
    assert entry.enters == "Mithuna" and entry.at.date() == date(2000, 5, 26)
    assert abs(entered_sign("Mercury", jd(2000, 6, 20)) - jd(*entry.at.timetuple()[:5])) < 1 / 1440
    for m in found:
        moment = jd(*m.at.timetuple()[:5])
        span, names = (30, SIGNS) if m.kind == "sign" else (360 / 27, NAKSHATRAS)
        before, after = (names[int(eph.position(moment + d / 1440, m.body)[0] // span)] for d in (-1, 2))
        assert before != after == m.enters
    assert found == sorted(found, key=lambda m: m.at)


def test_the_moon_changes_star_about_once_a_day():
    days = [moves(date(2026, 1, 1) + timedelta(d), IST) for d in range(27)]
    stars = [m for found in days for m in found if m.body == "Moon" and m.kind == "nakshatra"]
    assert 26 <= len(stars) <= 28


def day_for(key, on, tz=IST):
    birth = EXAMPLES[key].birth
    chart = compute_chart(birth)
    return chart, read_day(chart, dasha_tree(chart, birth), on, tz)


def test_indira_gandhis_day_carries_the_books_findings():
    chart, day = day_for("Indira Gandhi", date(1984, 10, 31))
    by = {s.title.split(" in the ")[0]: s for s in day.chapter.statements}
    # Moon in Makara at birth; by noon the Sun is in Tula (10th), Saturn in Tula (10th), Jupiter in Dhanus (12th)
    assert [by[p] for p in ("Sun", "Saturn", "Jupiter")] and "Sun in the 10th from the birth Moon" in [s.title for s in day.chapter.statements]
    assert "Saturn in the 10th from the birth Moon" in [s.title for s in day.chapter.statements]
    assert "As lord of the running Mahadasha, it counts for more." in by["Saturn"].text  # section 25.5.2: dasa lord Saturn
    assert day.chapter.statements[0] is by["Saturn"]
    last = day.chapter.statements[-1]
    assert last.title == "Kakshya count" and last.text.startswith("2 of 7 planets") and last.tone == "neutral"


def test_the_moment_is_noon_on_the_birth_places_clock():
    chart, day = day_for("Indira Gandhi", date(1984, 10, 31))
    assert day.bodies == sky(chart, jd(1984, 10, 31, 12))
    assert day.moment == datetime(1984, 10, 31, 12)


@pytest.mark.parametrize("key", EXAMPLES)
def test_every_day_reading_is_complete_and_sourced(key):
    for on in (date(1984, 10, 31), date(2026, 12, 23), date(1800, 1, 1), date(2399, 12, 31)):
        chart, day = day_for(key, on)
        titles = [s.title for s in day.chapter.statements]
        assert len(titles) == len(set(titles)) == 10
        moon = chart.planet("Moon").sign
        for b in day.bodies:
            assert any(t.startswith(f"{b.name} in the ") for t in titles)
            assert any(t == f"{b.name} in the {n} from the birth Moon" for t in titles
                       for n in [t.split()[3]] if n.rstrip("stndrh") == str(house_from(b.sign, moon)))
        for s in day.chapter.statements:
            assert s.evidence and s.source.ref and not set(s.evidence) & set(s.counter)
            assert not re.search(BANNED, " ".join([s.text, *s.evidence, *s.counter]), re.I), s.text


def test_the_moons_own_words_use_the():
    _, day = day_for("M S Dhoni", date(2026, 12, 23))
    for s in day.chapter.statements[:-1]:
        for line in (s.text, *s.evidence, *s.counter):
            assert not re.search(r"^(Sun|Moon) (is|here)|(over|for|of) (Sun|Moon)\b", line), line


def test_vedha_shows_in_the_reading_and_is_not_counted():
    # 31 Oct 1984: the Moon is in the 1st from itself, and Rahu in the 5th obstructs it
    _, day = day_for("Indira Gandhi", date(1984, 10, 31))
    moon = next(s for s in day.chapter.statements if s.title.startswith("Moon"))
    assert "The 1st from the birth Moon is a good place, but Rahu in the 5th obstructs it (vedha)" in moon.evidence
    assert "held back" in moon.text and moon.tone == "mixed"


def test_latta_on_the_birth_star_is_reported():
    # Example 113 turned round: find a day on which the Sun stands 12 stars before the birth star
    chart = compute_chart(EXAMPLES["Indira Gandhi"].birth)
    star_now = NAKSHATRAS.index(chart.planet("Moon").nakshatra)
    on = next(d for d in (date(2026, 1, 1) + timedelta(n) for n in range(366))
              if latta("Sun", int(eph.position(jd(d.year, d.month, d.day, 12), "Sun")[0] // (360 / 27))) == star_now)
    _, day = day_for("Indira Gandhi", on)
    sun = next(s for s in day.chapter.statements if s.title.startswith("Sun"))
    assert any("latta" in line and "Moon’s star" in line for line in (*sun.evidence, *sun.counter))


def test_two_clear_points_are_needed_for_a_lean():
    for key in EXAMPLES:
        _, day = day_for(key, date(2026, 12, 23))
        for s in day.chapter.statements[:-1]:
            if s.tone != "mixed":
                assert len(s.evidence) - 1 >= 2, s


def test_the_answer_changes_with_the_day_and_not_with_the_run():
    _, a = day_for("M S Dhoni", date(2026, 12, 23))
    _, b = day_for("M S Dhoni", date(2026, 12, 23))
    _, c = day_for("M S Dhoni", date(2026, 12, 26))
    assert a == b and a.chapter != c.chapter


def test_vedha_places_match_table_63():
    printed = """Sun 3 (9), 6 (12), 10 (4), 11 (5)
Moon 1 (5), 3 (9), 6 (12), 7 (2), 10 (4), 11 (8)
Mars 3 (12), 6 (9), 11 (5)
Mercury 2 (5), 4 (3), 6 (9), 8 (1), 10 (8), 11 (12)
Jupiter 2 (12), 5 (4), 7 (3), 9 (10), 11 (8)
Venus 1 (8), 2 (7), 3 (1), 4 (10), 5 (9), 8 (5), 9 (11), 11 (6), 12 (3)
Saturn 3 (12), 6 (9), 11 (5)"""
    assert VEDHA == {line.split()[0]: {int(a): int(b) for a, b in re.findall(r"(\d+) \((\d+)\)", line)}
                     for line in printed.splitlines()}


def sides(statement):
    """What was counted for and against; notes that were not counted sit with the evidence."""
    pair = statement.evidence, statement.counter
    return pair[::-1] if statement.tone == "challenging" else pair


@pytest.mark.parametrize("key", EXAMPLES)
def test_ashtakavarga_limits_are_the_printed_ones(key):
    # Section 25.5: five or more points are good and three or fewer bad; a sign total helps above 30 and hurts below 25
    for month in range(1, 13):
        _, day = day_for(key, date(2026, month, 15))
        for s in day.chapter.statements[:-1]:
            helps, hurts = sides(s)
            for line in (*helps, *hurts):
                if own := re.match(r"(\d) of 8 ", line):
                    low, high = 3, 5
                elif own := re.match(r"(\d+) points for the sign", line):
                    low, high = 24, 31
                else:
                    continue
                points = int(own[1])
                if points >= high:
                    assert line in helps, line
                elif points <= low:
                    assert line in hurts, line
                else:
                    assert line in s.evidence, line


def test_murthi_in_the_reading_counts_from_the_birth_moon():
    # Section 26.6: for a Moon in Tula the Sun is copper in Makara and iron in Kumbha in early 2000
    key = next(k for k in EXAMPLES if (c := compute_chart(EXAMPLES[k].birth)).planet("Moon").sign == 6 != c.lagna.sign)
    for on, line in ((date(2000, 2, 1), "It entered Makara in copper form (murthi)"),
                     (date(2000, 3, 1), "It entered Kumbha in iron form (murthi)")):
        _, day = day_for(key, on)
        assert line in sides(next(s for s in day.chapter.statements if s.title.startswith("Sun")))[1]
