"""Vimsopaka: a planet's strength out of 20 across the divisional charts (BPHS 7.17-27)."""
from dataclasses import dataclass

from ..constants import SEVEN, SIGN_LORDS
from .chart import Chart, Planet
from .dignity import compound_relation

# The most each chart can add. The Saptavarga row follows the verse (5, 2, 3, 2½, 4½, 2, 1 in the order
# D1 D2 D3 D7 D9 D12 D30); the translator's table on p. 97 prints the same numbers against the wrong charts.
SCHEMES: dict[str, dict[str, float]] = {
    "Shadvarga": {"D1": 6, "D2": 2, "D3": 4, "D9": 5, "D12": 2, "D30": 1},
    "Saptavarga": {"D1": 5, "D2": 2, "D3": 3, "D7": 2.5, "D9": 4.5, "D12": 2, "D30": 1},
    "Dasavarga": {"D1": 3, "D60": 5,
                  **dict.fromkeys(("D2", "D3", "D7", "D9", "D10", "D12", "D16", "D30"), 1.5)},
    "Shodasavarga": {"D1": 3.5, "D2": 1, "D3": 1, "D9": 3, "D16": 2, "D30": 1, "D60": 4,
                     **dict.fromkeys(("D4", "D7", "D10", "D12", "D20", "D24", "D27", "D40", "D45"), 0.5)},
}
# 7.25: share of the full points by the planet's compound relation to the lord of the sign it is in
SHARE = {"own": 20, "great friend": 18, "friend": 15, "neutral": 10, "enemy": 7, "great enemy": 5}
# Names from the table on p. 101; effects from 7.26-27
GRADES = [(17.5, "Atipoorna", "wholly favourable effects"), (15, "Poorna", "wholly favourable effects"),
          (12.5, "Atimadhya", "medium effects"), (10, "Madhya", "medium effects"),
          (7.5, "Swalpa", "some good effects"), (5, "Atiswalpa", "some good effects"),
          (2.5, "Heena", "little power to give good results"), (0, "Atiheena", "little power to give good results")]


@dataclass(frozen=True)
class Strength:
    planet: str
    scores: dict[str, float]  # scheme -> points out of 20
    grade: str                # from the sixteen-chart score, which the translator prefers (p. 99)
    effect: str


def grade(points: float) -> tuple[str, str]:
    return next((name, effect) for low, name, effect in GRADES if points >= low)


def _sign(p: Planet, code: str) -> int:
    return p.sign if code == "D1" else p.vargas[code].sign


def vimsopaka(chart: Chart) -> list[Strength]:
    signs = {p.name: p.sign for p in chart.planets}
    out = []
    for name in SEVEN:
        p = chart.planet(name)

        def share(code: str) -> int:
            lord = SIGN_LORDS[_sign(p, code)]
            return SHARE["own" if lord == name else compound_relation(name, lord, signs)]

        exact = {scheme: sum(full * share(code) for code, full in parts.items()) / 20 for scheme, parts in SCHEMES.items()}
        out.append(Strength(name, {k: round(v, 3) for k, v in exact.items()}, *grade(exact["Shodasavarga"])))
    return out
