from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache

from ..constants import NAKSHATRAS, NINE, NODES, SIGNS, dms, house_from
from . import ephemeris as eph
from .chart import Chart

STAR = 360 / 27


@dataclass(frozen=True)
class SkyBody:
    name: str
    longitude: float
    sign: int
    degree_text: str
    nakshatra: int
    retrograde: bool
    house: int


@dataclass(frozen=True)
class Move:
    body: str
    kind: str      # "sign" or "nakshatra"
    enters: str
    at: datetime   # on the clock the day was asked for, to the minute


@dataclass(frozen=True)
class Window:
    start: date
    end: date
    targets: list[str]
    houses: list[int]


def sky(chart: Chart, jd: float) -> list[SkyBody]:
    """Transit positions at one moment, with houses counted from the birth Lagna."""
    out = []
    for name in NINE:
        lon, speed = eph.position(jd, name)
        sign = int(lon // 30)
        out.append(SkyBody(name, lon, sign, dms(lon % 30), int(lon // STAR), speed < 0 and name not in NODES,
                           house_from(sign, chart.lagna.sign)))
    return out


def _part(jd: float, body: str, span: float) -> int:
    return int(eph.position(jd, body)[0] // span)


def _crossing(body: str, before: float, after: float, span: float) -> float:
    """The moment between two times when a body enters the part it is in at the second."""
    target = _part(after, body, span)
    while after - before > 1e-6:  # a tenth of a second
        middle = (before + after) / 2
        if _part(middle, body, span) == target:
            after = middle
        else:
            before = middle
    return after


def entered_sign(body: str, jd: float) -> float:
    """When a body last entered the sign it is in. Checked day by day, so a dip across the edge under a day is missed."""
    sign = _part(jd, body, 30)
    after, day = jd, int(jd - 1721424.5)  # the proleptic day number of the last midnight UT
    while _sign_on(body, day) == sign:
        after, day = day + 1721424.5, day - 1
    return _crossing(body, day + 1721424.5, after, 30)


def moves(on: date, tz_offset: float) -> list[Move]:
    """Every change of sign or nakshatra between midnight and midnight on a clock with this offset."""
    midnight = datetime.combine(on, datetime.min.time())
    start, out = eph.julian_day(eph.to_utc(midnight, tz_offset)), []
    for body in NINE:
        for kind, span, titles in (("sign", 30, SIGNS), ("nakshatra", STAR, NAKSHATRAS)):
            for quarter in range(4):  # the Moon needs 21 hours or more for a nakshatra, so six hours hold one change
                a, b = start + quarter / 4, start + (quarter + 1) / 4
                if _part(a, body, span) != _part(b, body, span):
                    at = _crossing(body, a, b, span)
                    minute = min(int((at - start) * 1440), 1439)
                    out.append(Move(body, kind, titles[_part(b, body, span)], midnight + timedelta(minutes=minute)))
    return sorted(out, key=lambda m: m.at)


BLOCK = 4  # days; slow planets are sampled at block edges and checked daily only when the sign differs


@lru_cache(maxsize=50_000)
def _sign_on(body: str, day: int) -> int:
    moment = datetime.combine(date.fromordinal(day), datetime.min.time())
    return int(eph.position(eph.julian_day(moment), body)[0] // 30)


def _slow_sign(body: str, day: int) -> int:
    first = day - day % BLOCK
    start = _sign_on(body, first)
    return start if start == _sign_on(body, first + BLOCK) else _sign_on(body, day)


def _reach(sign: int, aspects: tuple[int, ...]) -> set[int]:
    return {(sign + a - 1) % 12 for a in (1, *aspects)}


def relationship_targets(chart: Chart) -> list[tuple[str, int]]:
    lord, dk = chart.lord_of(7), chart.karaka("DK")
    return [("7th house", chart.sign_of(7)), (f"7th lord {lord.name}", lord.sign),
            ("Upapada", chart.arudha("UL").sign), (f"Darakaraka {dk.name}", dk.sign),
            ("7th house of D9", (chart.lagna.d9.sign + 6) % 12)]


def career_targets(chart: Chart) -> list[tuple[str, int]]:
    lord, amk = chart.lord_of(10), chart.karaka("AmK")
    return [("10th house", chart.sign_of(10)), (f"10th lord {lord.name}", lord.sign),
            (f"Amatyakaraka {amk.name}", amk.sign)]


def double_transits(chart: Chart, targets: list[tuple[str, int]], start: date, years: int) -> list[Window]:
    """Spans in which transiting Jupiter and Saturn both occupy or aspect a target sign."""
    windows, open_key, opened = [], None, start
    day, end = start, start + timedelta(days=round(years * 365.25))
    while day <= end:
        both = (_reach(_slow_sign("Jupiter", day.toordinal()), (5, 7, 9))
                & _reach(_slow_sign("Saturn", day.toordinal()), (3, 7, 10)))
        key = tuple((label, sign) for label, sign in targets if sign in both)
        if key != open_key:
            if open_key:
                windows.append(_window(chart, opened, day - timedelta(days=1), open_key))
            open_key, opened = key, day
        day += timedelta(days=1)
    if open_key:
        windows.append(_window(chart, opened, end, open_key))
    return windows


def _window(chart: Chart, start: date, end: date, key: tuple) -> Window:
    houses = sorted({house_from(sign, chart.lagna.sign) for _, sign in key})
    return Window(start, end, [label for label, _ in key], houses)

