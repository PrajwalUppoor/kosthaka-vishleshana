from dataclasses import replace
from datetime import date, datetime

import pytest
from conftest import REPORTS, birth_of, by_year, needs_reports

from jyotish.calc.chart import Birth, compute_chart
from jyotish.calc.dasha import active_periods, dasha_tree
from jyotish.calc.dignity import compound_relation, dignity, is_combust
from jyotish.calc.sensitivity import sensitivity
from jyotish.calc.transits import double_transits, relationship_targets, sky
from jyotish.constants import NINE, dms


@needs_reports
def test_every_report_is_parsed_in_full():
    assert REPORTS
    for r in REPORTS:
        assert set(r.rows) == {"Lagna", *NINE}, r.path
        assert len(r.dasha) >= 2, r.path
        assert len(r.sav) >= 3, r.path


def test_positions_match_the_written_report(report, chart):
    for name, row in report.rows.items():
        point = chart.lagna if name == "Lagna" else chart.planet(name)
        assert point.sign == row.sign, name
        assert point.degree == pytest.approx(row.degree, abs=1 / 3600), name
        assert "D9" in row.vargas
        for code, sign in row.vargas.items():
            assert point.vargas[code].sign == sign, (name, code)
        if name != "Lagna":
            assert point.house == row.house, name


def test_ashtakavarga_matches_the_written_report(report, chart):
    assert sum(chart.sav) == 337
    for house, points in report.sav.items():
        assert chart.sav[house - 1] == points, house


def test_mahadasha_dates_match_the_written_report(report, chart):
    tree = dasha_tree(chart, birth_of(report))
    ours = {p.lord: (p.start.date().isoformat(), p.end.date().isoformat()) for p in tree.periods}
    for lord, dates in report.dasha.items():
        assert ours[lord] == dates, lord


def test_dasha_periods_are_contiguous(report, chart):
    tree = dasha_tree(chart, birth_of(report))

    def check(periods, start, end):
        assert periods[0].start == start
        assert abs((periods[-1].end - end).total_seconds()) < 1
        for a, b in zip(periods, periods[1:]):
            assert a.end == b.start
        for p in periods:
            if p.sub:
                check(p.sub, p.start, p.end)
    check(tree.periods, birth_of(report).local, tree.periods[-1].end)


def test_active_periods_outside_the_cycle_are_empty():
    birth = by_year(1998)
    tree = dasha_tree(compute_chart(birth), birth)
    assert active_periods(tree, datetime(1990, 1, 1)) == []
    assert active_periods(tree, datetime(2190, 1, 1)) == []
    assert len(active_periods(tree, datetime(2026, 12, 23))) == 3


def test_dignity_uses_degree_ranges():
    signs = {n: 0 for n in NINE}
    assert dignity("Sun", 4 * 30 + 19.9, signs) == "moolatrikona"
    assert dignity("Sun", 4 * 30 + 20.1, signs) == "own"
    assert dignity("Mercury", 5 * 30 + 10, signs) == "exalted"
    assert dignity("Mercury", 5 * 30 + 17, signs) == "moolatrikona"
    assert dignity("Mercury", 5 * 30 + 25, signs) == "own"
    assert dignity("Moon", 1 * 30 + 2, signs) == "exalted"
    assert dignity("Moon", 1 * 30 + 10, signs) == "moolatrikona"
    assert dignity("Saturn", 5, signs) == "debilitated"


def test_compound_relationship_combines_natural_and_temporary():
    signs = {"Sun": 0, "Moon": 1, "Venus": 0}
    assert compound_relation("Sun", "Moon", signs) == "great friend"
    assert compound_relation("Sun", "Venus", signs) == "great enemy"
    assert compound_relation("Sun", "Moon", {"Sun": 0, "Moon": 5}) == "neutral"


def test_combustion_limits_follow_the_translation():
    assert is_combust("Saturn", 15.9, False) and not is_combust("Saturn", 16.1, False)
    assert not is_combust("Mars", 9, True) and is_combust("Mars", 9, False)
    assert not is_combust("Rahu", 0, False) and not is_combust("Sun", 0, False)


def test_boundary_births_are_flagged_with_the_alternative():
    late = sensitivity(by_year(1998))
    assert late.level == "critical"
    change = next(c for c in late.changes if c.what == "Lagna")
    assert (change.direction, change.before, change.after) == ("later", "Karka", "Simha")
    assert change.seconds < 60 and change.effects

    early = sensitivity(by_year(1997))
    change = next(c for c in early.changes if c.what == "Lagna")
    assert (early.level, change.direction, change.after) == ("critical", "earlier", "Dhanus")


def test_mid_sign_birth_is_stable():
    assert sensitivity(by_year(2005)).level == "stable"


def test_high_latitude_birth_still_computes():
    chart = compute_chart(Birth(datetime(1990, 6, 21, 12, 0), 2, 69.65, 18.96))
    assert sum(chart.sav) == 337


def test_transit_windows_are_exact_and_not_tied_to_a_fixed_range():
    chart = compute_chart(by_year(1993))
    windows = double_transits(chart, relationship_targets(chart), date(2045, 1, 1), 6)
    assert windows and all(w.start <= w.end and w.targets for w in windows)
    assert [b.name for b in sky(chart, 2469807.5)] == NINE


def test_day_birth_changes_at_visible_sunrise_and_sunset():
    # An equinox at Greenwich on the equator: visible sunrise about 06:04 and sunset about 18:11 UT
    def day(clock):
        return compute_chart(Birth(datetime.fromisoformat(f"2000-03-20T{clock}"), 0, 0, 0)).day_birth
    assert [day(c) for c in ("05:58", "06:10", "12:00", "18:05", "18:17", "23:00")] == [False, True, True, True, False, False]


def test_degree_text_never_rounds_up_to_thirty():
    assert dms(29.99999999) == "29°59'59.9\""


def test_same_birth_gives_identical_chart():
    birth = by_year(1993)
    assert compute_chart(birth) == compute_chart(replace(birth))
