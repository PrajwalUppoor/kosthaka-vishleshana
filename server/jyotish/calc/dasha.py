"""Vimshottari dasha to three levels (BPHS ch. 46, 51)."""
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from ..constants import DASHA_ORDER, DASHA_YEARS, DAYS_PER_YEAR
from .chart import NAK_SPAN, Birth, Chart


@dataclass(frozen=True)
class Period:
    lord: str
    start: datetime
    end: datetime
    sub: list["Period"] = field(default_factory=list)


@dataclass(frozen=True)
class DashaTree:
    lord_at_birth: str
    balance_fraction: float
    balance_years: float
    periods: list[Period]


def _split(lord: str, start: datetime, years: float, birth: datetime, depth: int) -> list[Period]:
    out, first = [], DASHA_ORDER.index(lord)
    for i in range(9):
        sub_lord = DASHA_ORDER[(first + i) % 9]
        sub_years = years * DASHA_YEARS[sub_lord] / 120
        end = start + timedelta(days=sub_years * DAYS_PER_YEAR)
        if end > birth:
            sub = _split(sub_lord, start, sub_years, birth, depth - 1) if depth > 1 else []
            out.append(Period(sub_lord, max(start, birth), end, sub))
        start = end
    return out


def dasha_tree(chart: Chart, birth: Birth) -> DashaTree:
    moon = chart.planet("Moon")
    remaining = 1 - moon.longitude % NAK_SPAN / NAK_SPAN
    lord = moon.nakshatra_lord
    full = DASHA_YEARS[lord]
    start = birth.local - timedelta(days=(1 - remaining) * full * DAYS_PER_YEAR)
    periods, first = [], DASHA_ORDER.index(lord)
    for i in range(9):
        maha = DASHA_ORDER[(first + i) % 9]
        years = DASHA_YEARS[maha]
        end = start + timedelta(days=years * DAYS_PER_YEAR)
        periods.append(Period(maha, max(start, birth.local), end, _split(maha, start, years, birth.local, 2)))
        start = end
    return DashaTree(lord, round(remaining, 6), round(remaining * full, 4), periods)


def active_periods(tree: DashaTree, on: datetime) -> list[Period]:
    """[maha, antar, pratyantar] on a date, or [] outside the 120-year cycle."""
    out, level = [], tree.periods
    while level:
        hit = next((p for p in level if p.start <= on < p.end), None)
        if hit is None:
            break
        out.append(hit)
        level = hit.sub
    return out
