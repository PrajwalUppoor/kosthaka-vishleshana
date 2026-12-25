"""The transits of one day, planet by planet, judged only by the printed rules in rules/gochara.py."""
from dataclasses import dataclass
from datetime import date, datetime

from ..calc import ephemeris as eph
from ..calc.chart import Chart
from ..calc.dasha import DashaTree, active_periods
from ..calc.transits import Move, SkyBody, entered_sign, moves, sky
from ..constants import DASHA_LEVELS, NAKSHATRAS, NINE, SAV_HIGH, SAV_LOW, SEVEN, SIGNS, house_from, ordinal
from ..rules.finding import rao
from ..rules.gochara import (FROM_MOON, UNDECIDED, VEDHA, kakshya_lord, latta, murthi, obstructors,
                             supported_kakshya, tara)
from ..rules.yogas import names
from .builder import Chapter, Statement, birthday, lean, the, verdict
from .stages import age, aged_note, gist_for, topic

NOON = 12
INTRO = ("Each planet is judged by its place from the birth Moon, its Ashtakavarga points, and the stars it touches. "
         "It leans one way only when at least two more points agree than disagree. "
         "A day’s transits colour what the running dasha allows. They do not decide events.")


@dataclass(frozen=True)
class Day:
    as_of: date
    moment: datetime  # on the birth place's clock
    bodies: list[SkyBody]
    moves: list[Move]
    chapter: Chapter


class _Tally:
    def __init__(self) -> None:
        self.plus: list[str] = []
        self.minus: list[str] = []
        self.notes: list[str] = []

    def add(self, good: bool | None, text: str) -> None:
        (self.notes if good is None else self.plus if good else self.minus).append(text)


def _planet(chart: Chart, bodies: dict[str, SkyBody], houses: dict[str, int], jd: float, name: str,
            periods: list[str], years: int) -> Statement:
    body, moon, tally = bodies[name], chart.planet("Moon"), _Tally()
    birth_star, house = NAKSHATRAS.index(moon.nakshatra), houses[name]
    subject = the(name)[0].upper() + the(name)[1:]
    good, gist = FROM_MOON[name][house - 1]
    tally.add(None, f"{subject} is at {body.degree_text[:6]} in {SIGNS[body.sign]}, the {ordinal(body.house)} house of the birth chart")
    natal = [p.name for p in chart.planets if p.sign == body.sign]
    if natal:
        tally.add(None, f"It passes over the birth position of {names([the(n) for n in natal])}")

    place = f"The {ordinal(house)} from the birth Moon"
    blocked = obstructors(name, houses)
    if (name, house) in UNDECIDED:
        good = None
        tally.add(None, f"{place} is a bad place in the book’s table 58 and a good one in its table 63, so it is not counted")
    elif not blocked:
        tally.add(good, f"{place} is a {'good' if good else 'difficult'} place for {the(name)}")
    if blocked:
        at = ordinal(VEDHA[name][house])
        tally.add(None, f"{place} is a good place, but {names([the(n) for n in blocked])} in the {at} {'obstructs' if len(blocked) == 1 else 'obstruct'} it (vedha)")
        if any(h == house and other != name for other, h in houses.items()):
            tally.add(None, "The notes to BPHS 31 lift an obstruction when the planet has company, as it does here; the textbook’s own example does not")

    if name in SEVEN:
        points = chart.bav[name][body.house - 1]
        tally.add(True if points >= 5 else False if points <= 3 else None,
                  f"{points} of 8 Ashtakavarga points for {the(name)} in this sign")
        lord = kakshya_lord(body.longitude % 30)
        helped = supported_kakshya(chart, name, body.longitude)
        tally.add(helped, f"In the kakshya of {'the Lagna' if lord == 'Lagna' else the(lord)}, {'with' if helped else 'without'} a point")
    total = chart.sav[body.house - 1]
    tally.add(True if total > SAV_HIGH else False if total < SAV_LOW else None, f"{total} points for the sign in the combined Ashtakavarga")

    count, star, kind = tara(birth_star, body.nakshatra)
    tally.add(kind, f"In {NAKSHATRAS[body.nakshatra]}, the {ordinal(count)} star from the birth star: {star} tara")
    if name != "Moon":  # the Moon's own entry says nothing that its place does not
        form, fine = murthi(house_from(int(eph.position(entered_sign(name, jd), "Moon")[0] // 30), moon.sign))
        tally.add(fine, f"It entered {SIGNS[body.sign]} in {form} form (murthi)")
    kicked = latta(name, body.nakshatra)
    for what, point in (("Moon’s", moon), ("Lagna’s", chart.lagna)):
        if kicked == NAKSHATRAS.index(point.nakshatra):
            tally.add(False, f"Its kick (latta) falls on {point.nakshatra}, the birth {what} star")
    if name == "Saturn" and house in (12, 1, 2):
        tally.add(None, "Saturn in the 12th, 1st or 2nd from the Moon is commonly called Sade Sati")

    tally.notes += aged_note(years)
    tone = lean(len(tally.plus), len(tally.minus))
    evidence, counter = (([*tally.notes, *tally.minus], tally.plus) if tone == "challenging" else
                         ([*tally.notes, *tally.plus], tally.minus))
    held = " Its help is held back today." if blocked else ""
    ruled = chart.planet(name).rules if name in SEVEN else []
    topics = list(dict.fromkeys(topic(h, years) for h in (body.house, *ruled, chart.planet(name).house)))
    weight = f" As lord of the running {DASHA_LEVELS[periods.index(name)]}, it counts for more." if name in periods else ""
    return Statement(f"{name} in the {ordinal(house)} from the birth Moon",
                     f"{subject} here is linked with {gist_for(gist, years)}.{held} In this chart it touches {names(topics)}.{weight}",
                     tone, evidence, rao("sections 25.2-25.5 and 26.2-26.7; vedha also in the BPHS 31 notes, "
                               "Ashtakavarga in transit also in the BPHS 66.17-19 notes"), counter)


def _kakshyas(chart: Chart, bodies: dict[str, SkyBody]) -> Statement:
    helped = [n for n in SEVEN if supported_kakshya(chart, n, bodies[n].longitude)]
    rest = [n for n in SEVEN if n not in helped]
    return Statement(
        "Kakshya count", f"{len(helped)} of 7 planets are in a part of their sign where the birth chart gives them a point. "
        "Very many point to an easier day and very few to a harder one.", "neutral",
        [f"With a point: {names(helped) if helped else 'none'}", f"Without: {names(rest) if rest else 'none'}"],
        rao("section 25.5.2"))


def read_day(chart: Chart, tree: DashaTree, on: date, tz_offset: float) -> Day:
    """Noon on the birth place's clock stands for the day; `moves` lists what changes before and after it."""
    moment = datetime(on.year, on.month, on.day, NOON)
    jd = eph.julian_day(eph.to_utc(moment, tz_offset))
    bodies = sky(chart, jd)
    by_name = {b.name: b for b in bodies}
    houses = {b.name: house_from(b.sign, chart.planet("Moon").sign) for b in bodies}
    periods = [p.lord for p in active_periods(tree, moment)]
    order = list(dict.fromkeys((*periods, "Moon", *NINE)))  # section 25.2: the dasha lord's transit matters most
    planets = [_planet(chart, by_name, houses, jd, name, periods, age(birthday(tree), on)) for name in order]
    return Day(on, moment, bodies, moves(on, tz_offset),
               Chapter("day", "Transits of the day", INTRO, [*planets, _kakshyas(chart, by_name)], verdict(planets)))
