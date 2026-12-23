"""BPHS 7.17-27. Expectations come from the printed worked example (vol. 1 pp. 98-99) and hand working from it."""
from datetime import datetime

import pytest

from celebrities import EXAMPLES
from jyotish.calc.chart import Birth, compute_chart
from jyotish.calc.vimsopaka import GRADES, SCHEMES, grade, vimsopaka
from jyotish.constants import SEVEN, SIGN_LORDS

PRINTED = Birth(datetime(1984, 2, 17, 22, 35), 5.5, 28 + 38 / 60, 77 + 13 / 60)


def test_every_scheme_adds_up_to_twenty():
    assert {name: len(parts) for name, parts in SCHEMES.items()} == {
        "Shadvarga": 6, "Saptavarga": 7, "Dasavarga": 10, "Shodasavarga": 16}
    assert all(sum(parts.values()) == 20 for parts in SCHEMES.values())


def test_the_printed_example_gives_venus_sixteen_point_eight():
    chart = compute_chart(PRINTED)
    venus = next(s for s in vimsopaka(chart) if s.planet == "Venus")
    assert abs(chart.planet("Venus").longitude - (274 + 32.5 / 60)) < 0.05
    assert venus.scores["Shadvarga"] == 16.8


def test_the_other_schemes_for_the_same_venus_worked_by_hand():
    # Lords by hand: D7 Sun (equal), D10 D24 D45 D60 own Tula, D16 Mercury (equal), D20 Moon (sworn enemy),
    # D27 D40 Mars (friend), D4 Saturn (extreme friend).
    venus = next(s for s in vimsopaka(compute_chart(PRINTED)) if s.planet == "Venus")
    assert venus.scores == {"Shadvarga": 16.8, "Saptavarga": 15.8, "Dasavarga": 16.625, "Shodasavarga": 16.525}
    assert (venus.grade, venus.effect) == ("Poorna", "wholly favourable effects")


@pytest.mark.parametrize("points, name, effect", [
    (0, "Atiheena", "little power to give good results"), (2.5, "Heena", "little power to give good results"),
    (4.99, "Heena", "little power to give good results"), (5, "Atiswalpa", "some good effects"),
    (7.5, "Swalpa", "some good effects"), (9.99, "Swalpa", "some good effects"),
    (10, "Madhya", "medium effects"), (12.5, "Atimadhya", "medium effects"),
    (15, "Poorna", "wholly favourable effects"), (17.5, "Atipoorna", "wholly favourable effects"),
    (20, "Atipoorna", "wholly favourable effects")])
def test_grades_follow_the_printed_table(points, name, effect):
    assert grade(points) == (name, effect)


def test_grades_run_downwards():
    assert [low for low, _, _ in GRADES] == [17.5, 15, 12.5, 10, 7.5, 5, 2.5, 0]


@pytest.mark.parametrize("key", EXAMPLES)
def test_scores_stay_between_a_sworn_enemys_and_full_strength(key):
    strengths = vimsopaka(compute_chart(EXAMPLES[key].birth))
    assert [s.planet for s in strengths] == SEVEN  # BPHS gives the nodes no friendships
    for s in strengths:
        assert all(5 <= score <= 20 for score in s.scores.values())


def test_full_marks_need_an_own_sign_in_every_chart(monkeypatch):
    from jyotish.calc import vimsopaka as module
    chart = compute_chart(PRINTED)
    monkeypatch.setattr(module, "_sign", lambda p, code: SIGN_LORDS.index(p.name))
    assert all(set(s.scores.values()) == {20} for s in vimsopaka(chart))


def test_the_grade_comes_from_all_sixteen_charts():
    # Akshay Kumar's Jupiter: Atipoorna by six charts but Poorna by sixteen
    jupiter = next(s for s in vimsopaka(compute_chart(EXAMPLES["Akshay Kumar"].birth)) if s.planet == "Jupiter")
    assert jupiter.scores["Shadvarga"] > 17.5 > jupiter.scores["Shodasavarga"] > 15 and jupiter.grade == "Poorna"
