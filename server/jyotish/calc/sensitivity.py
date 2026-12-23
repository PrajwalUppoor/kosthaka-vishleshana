"""How far the recorded birth time can move before the Lagna changes, in the birth chart and each divisional chart."""
from dataclasses import dataclass, replace
from datetime import timedelta

from ..constants import SIGNS
from . import ephemeris as eph
from .chart import Birth, compute_chart
from .vargas import VARGAS, varga_sign


@dataclass(frozen=True)
class Change:
    direction: str       # "earlier" or "later"
    seconds: int
    what: str            # "Lagna" or "D9 Lagna"
    before: str
    after: str
    effects: list[str]


@dataclass(frozen=True)
class Sensitivity:
    level: str           # "critical" (Lagna within 2 min), "caution" (Lagna within limit), "stable"
    window_minutes: int
    changes: list[Change]
    lagna_holds: dict[str, dict[str, int | None]]  # "D1" to "D60" -> direction -> seconds, None beyond the window


def _signs(birth: Birth, seconds: int) -> dict[str, int]:
    moment = eph.to_utc(birth.local + timedelta(seconds=seconds), birth.tz_offset)
    lon = eph.ascendant(eph.julian_day(moment), birth.lat, birth.lon)
    return {code: varga_sign(code, lon) for code in VARGAS}


def _effects(birth: Birth, seconds: int) -> list[str]:
    a = compute_chart(birth)
    b = compute_chart(replace(birth, local=birth.local + timedelta(seconds=seconds)))
    out = []
    if a.lagna.sign != b.lagna.sign:
        out.append("Every planet moves one house")
    for label, house in (("1st lord", 1), ("7th lord", 7), ("10th lord", 10)):
        before, after = a.lord_of(house).name, b.lord_of(house).name
        if before != after:
            out.append(f"{label}: {before} becomes {after}")
    ul_a, ul_b = a.arudha("UL").sign, b.arudha("UL").sign
    if ul_a != ul_b:
        out.append(f"Upapada: {SIGNS[ul_a]} becomes {SIGNS[ul_b]}")
    return out


def sensitivity(birth: Birth, minutes: int = 10, step: int = 5) -> Sensitivity:
    base = _signs(birth, 0)
    changes, holds = [], {code: {"earlier": None, "later": None} for code in VARGAS}
    for direction, factor in (("earlier", -1), ("later", 1)):
        for seconds in range(step, minutes * 60 + 1, step):
            moved = _signs(birth, factor * seconds)
            for code in VARGAS:
                if holds[code][direction] is None and moved[code] != base[code]:
                    holds[code][direction] = seconds
                    if code in ("D1", "D9"):
                        changes.append(Change(direction, seconds, "Lagna" if code == "D1" else "D9 Lagna",
                                              SIGNS[base[code]], SIGNS[moved[code]], _effects(birth, factor * seconds)))
    nearest = min((c.seconds for c in changes if c.what == "Lagna"), default=None)
    level = "stable" if nearest is None else "critical" if nearest <= 120 else "caution"
    return Sensitivity(level, minutes, sorted(changes, key=lambda c: c.seconds), holds)
