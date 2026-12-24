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


_FASTEST = {"Jupiter": 0.25, "Saturn": 0.14}  # degrees a day, just above the most either planet ever moves
_CHUNK = 3650  # days worked out and remembered together


@lru_cache(maxsize=50_000)
def _longitude_on(body: str, day: int) -> float:
    return eph.position(eph.julian_day(datetime.combine(date.fromordinal(day), datetime.min.time())), body)[0]


def _sign_on(body: str, day: int) -> int:
    return int(_longitude_on(body, day) // 30)


@lru_cache(maxsize=2_000)
def _chunk_changes(body: str, chunk: int) -> tuple[tuple[int, int], ...]:
    """(day, sign) at the first day of a chunk and at each change. Days on which no change is possible are skipped."""
    day, last, out = max(chunk * _CHUNK, 1), (chunk + 1) * _CHUNK, []
    while day < last:
        lon = _longitude_on(body, day)
        if not out or out[-1][1] != int(lon // 30):
            out.append((day, int(lon // 30)))
        day += max(1, int(min(lon % 30, 30 - lon % 30) / _FASTEST[body]))
    return tuple(out)


def sign_runs(body: str, first: int, last: int) -> list[tuple[int, int]]:
    """(day, sign) for the first day and for every later day, up to the last, on which Jupiter or Saturn is in a new sign."""
    out: list[tuple[int, int]] = []
    for chunk in range(first // _CHUNK, last // _CHUNK + 1):
        for day, sign in _chunk_changes(body, chunk):
            if day <= first:
                out = [(first, sign)]
            elif day <= last and out[-1][1] != sign:
                out.append((day, sign))
    return out


def reach(sign: int, aspects: tuple[int, ...]) -> set[int]:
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
    first, last = start.toordinal(), start.toordinal() + round(years * 365.25)
    runs = {body: dict(sign_runs(body, first, last)) for body in ("Jupiter", "Saturn")}
    windows, open_key, opened, at = [], None, first, {}
    for day in sorted({d for run in runs.values() for d in run}):
        at |= {body: run[day] for body, run in runs.items() if day in run}
        both = reach(at["Jupiter"], (5, 7, 9)) & reach(at["Saturn"], (3, 7, 10))
        key = tuple((label, sign) for label, sign in targets if sign in both)
        if key != open_key:
            if open_key:
                windows.append(_window(chart, opened, day - 1, open_key))
            open_key, opened = key, day
    if open_key:
        windows.append(_window(chart, opened, last, open_key))
    return windows


def sade_sati(chart: Chart, start: date, end: date) -> list[tuple[date, date]]:
    """Spans with Saturn in the 12th, 1st or 2nd sign from the birth Moon. A break of under a year is Saturn moving back."""
    moon, last, spans = chart.planet("Moon").sign, end.toordinal(), []
    runs = sign_runs("Saturn", start.toordinal(), last)
    for (day, sign), after in zip(runs, [*[d for d, _ in runs[1:]], last + 1]):
        if house_from(sign, moon) in (12, 1, 2):
            if spans and day - spans[-1][1] < 366:
                spans[-1] = (spans[-1][0], after - 1)
            else:
                spans.append((day, after - 1))
    return [(date.fromordinal(a), date.fromordinal(b)) for a, b in spans]


def _window(chart: Chart, start: int, end: int, key: tuple) -> Window:
    houses = sorted({house_from(sign, chart.lagna.sign) for _, sign in key})
    return Window(date.fromordinal(start), date.fromordinal(end), [label for label, _ in key], houses)

