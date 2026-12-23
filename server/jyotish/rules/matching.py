"""Ashtakoota (36 points) and joint timing for two charts.

The eight tests are the common traditional tables. They were not found in the BPHS scans or the class notes.
Kuja dosha follows BPHS 80.47-49.
"""
from dataclasses import dataclass
from datetime import date

from ..calc.chart import Chart
from ..calc.dignity import natural_relation
from ..calc.transits import double_transits, relationship_targets
from ..constants import NAKSHATRAS, SIGN_LORDS, SIGNS, YEARS_AHEAD, house_from
from .yogas import kuja_dosha

_YONI = ("Horse M,Elephant M,Sheep F,Serpent M,Serpent F,Dog F,Cat F,Sheep M,Cat M,Rat M,Rat F,Cow M,Buffalo F,"
         "Tiger F,Buffalo M,Tiger M,Deer F,Deer M,Dog M,Monkey M,Mongoose M,Monkey F,Lion F,Horse F,Lion M,Cow F,"
         "Elephant F").split(",")
_YONI_ENEMIES = [{"Cat", "Rat"}, {"Dog", "Deer"}, {"Serpent", "Mongoose"}, {"Cow", "Tiger"}, {"Horse", "Buffalo"},
                 {"Monkey", "Sheep"}, {"Lion", "Elephant"}]
_GANA = "DMRMDMDDRRMMDRDRDRRMMDRRMMD"  # Deva, Manushya, Rakshasa by nakshatra
_GANA_NAMES = {"D": "Deva", "M": "Manushya", "R": "Rakshasa"}
_NADI = ("Adi", "Madhya", "Antya", "Antya", "Madhya", "Adi")
_VARNA = (3, 2, 1, 4)  # Kshatriya, Vaishya, Shudra, Brahmin by sign
_VARNA_NAMES = {4: "Brahmin", 3: "Kshatriya", 2: "Vaishya", 1: "Shudra"}


@dataclass(frozen=True)
class Koota:
    name: str
    meaning: str
    score: float
    maximum: int
    note: str


@dataclass(frozen=True)
class SharedWindow:
    start: date
    end: date
    bride: list[str]
    groom: list[str]


@dataclass(frozen=True)
class Match:
    total: float
    maximum: int
    kootas: list[Koota]
    cautions: list[str]
    windows: list[SharedWindow]


def _vashya(sign: int) -> str:
    return ("Keeta" if sign == 7 else "Jala" if sign in (3, 11) else
            "Manava" if sign in (2, 5, 6, 10) else "Chatushpada")


def _maitri(a: str, b: str) -> float:
    if a == b:
        return 5
    pair = tuple(sorted((natural_relation(a, b), natural_relation(b, a)), reverse=True))
    return {(1, 1): 5, (1, 0): 4, (0, 0): 3, (1, -1): 1, (0, -1): 0.5, (-1, -1): 0}[pair]


def _gana(bride: str, groom: str) -> float:
    if bride == groom:
        return 6
    return {frozenset("DM"): 5.5, frozenset("DR"): 1}.get(frozenset(bride + groom), 0)


def _yoni(a: str, b: str) -> float:
    (kind_a, sex_a), (kind_b, sex_b) = a.split(), b.split()
    if kind_a == kind_b:
        return 4
    if {kind_a, kind_b} in _YONI_ENEMIES:
        return 0
    return 3 if sex_a != sex_b else 2


def compare(bride: Chart, groom: Chart, start: date, years: int = YEARS_AHEAD) -> Match:
    b, g = bride.planet("Moon"), groom.planet("Moon")
    bn, gn = NAKSHATRAS.index(b.nakshatra), NAKSHATRAS.index(g.nakshatra)
    vb, vg = _VARNA[b.sign % 4], _VARNA[g.sign % 4]
    cat_b, cat_g = _vashya(b.sign), _vashya(g.sign)
    vashya = 2 if cat_b == cat_g else 1 if {cat_b, cat_g} == {"Manava", "Jala"} else 0.5
    taras = [(y - x) % 27 % 9 + 1 for x, y in ((bn, gn), (gn, bn))]
    lord_b, lord_g = SIGN_LORDS[b.sign], SIGN_LORDS[g.sign]
    maitri = _maitri(lord_b, lord_g)
    distance = house_from(g.sign, b.sign)
    bhakoot = 7 if distance in (1, 3, 4, 7, 10, 11) else 0
    nadi_b, nadi_g = _NADI[bn % 6], _NADI[gn % 6]

    kootas = [
        Koota("Varna", "Outlook and duty", 1 if vg >= vb else 0, 1, f"{_VARNA_NAMES[vb]} and {_VARNA_NAMES[vg]}"),
        Koota("Vashya", "Mutual influence", vashya, 2, f"{cat_b} and {cat_g}"),
        Koota("Tara", "Well-being together", 1.5 * sum(t not in (3, 5, 7) for t in taras), 3,
              f"Counts of {taras[0]} and {taras[1]}"),
        Koota("Yoni", "Intimacy", _yoni(_YONI[bn], _YONI[gn]), 4, f"{_YONI[bn][:-2]} and {_YONI[gn][:-2]}"),
        Koota("Graha Maitri", "Friendship of minds", maitri, 5, f"Moon lords {lord_b} and {lord_g}"),
        Koota("Gana", "Temperament", _gana(_GANA[bn], _GANA[gn]), 6,
              f"{_GANA_NAMES[_GANA[bn]]} and {_GANA_NAMES[_GANA[gn]]}"),
        Koota("Bhakoot", "Family and prosperity", bhakoot, 7, f"{SIGNS[b.sign]} and {SIGNS[g.sign]}"),
        Koota("Nadi", "Health and children", 0 if nadi_b == nadi_g else 8, 8, f"{nadi_b} and {nadi_g}"),
    ]

    cautions = []
    if nadi_b == nadi_g:
        cautions.append("Both have the same Nadi. Tradition treats this as serious but lists several exceptions.")
    if not bhakoot:
        cautions.append("The Moon signs form a Bhakoot dosha." + (
            " It is usually treated as eased because the Moon lords are friendly." if maitri >= 4 else ""))
    heat = [any(f.id == "kuja" for f in kuja_dosha(c)) for c in (bride, groom)]
    if all(heat):
        cautions.append("Both have Kuja dosha, which the text says cancels it (BPHS 80.48-49).")
    elif any(heat):
        cautions.append(f"Only the {'bride' if heat[0] else 'groom'} has Kuja dosha (BPHS 80.47-49).")

    windows = []
    groom_windows = double_transits(groom, relationship_targets(groom), start, years)
    for x in double_transits(bride, relationship_targets(bride), start, years):
        for y in groom_windows:
            first, last = max(x.start, y.start), min(x.end, y.end)
            if first <= last:
                windows.append(SharedWindow(first, last, x.targets, y.targets))
    return Match(sum(k.score for k in kootas), 36, kootas, cautions, windows)
