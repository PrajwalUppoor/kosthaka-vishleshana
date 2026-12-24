"""What can be said without a birth time: only what holds from the first to the last minute of the birth day."""
from dataclasses import dataclass, replace
from datetime import datetime, time

from ..calc.chart import Birth, compute_chart
from ..calc.dignity import sign_dignity
from ..constants import NINE, NODES, SIGNS, SIGNS_EN
from ..rules.finding import icas
from ..rules.yogas import names
from .builder import Chapter, Statement
from .vocabulary import MOON, NAKSHATRA

HIDDEN = ["Rising sign and houses", "Career, money and relationship chapters", "Life periods and dates", "Divisional charts",
          "Transits and matching"]


@dataclass(frozen=True)
class Place:
    planet: str
    signs: list[str]        # one, or two when the planet changes sign that day
    dignity: str | None     # only when the sign is certain


@dataclass(frozen=True)
class Untimed:
    character: str
    chapter: Chapter
    places: list[Place]
    hidden: list[str]


def read_untimed(birth: Birth) -> Untimed:
    day = birth.local.date()
    charts = [compute_chart(replace(birth, local=datetime.combine(day, t))) for t in (time(0), time(12), time(23, 59, 59))]
    moons = [c.planet("Moon") for c in charts]
    signs = list(dict.fromkeys(m.sign for m in moons))
    stars = list(dict.fromkeys(m.nakshatra for m in moons))
    items = [Statement(f"Moon in {SIGNS[s]}", MOON[s], "neutral",
                       ["The Moon stays in this sign all day" if len(signs) == 1 else "The Moon changes sign on this day, so both are shown"],
                       icas("Moon in the signs")) for s in signs]
    items += [Statement(f"Born under {n}", f"Those born under it are described as {NAKSHATRA[n]}.", "neutral",
                        ["The Moon stays in this nakshatra all day" if len(stars) == 1 else
                         f"The Moon passes through {names(stars)} on this day, so each is shown"],
                        icas("characteristics of the birth stars")) for n in stars]
    places = []
    for name in NINE:
        held = list(dict.fromkeys(c.planet(name).sign for c in charts))
        sure = len(held) == 1 and name not in NODES
        places.append(Place(name, [f"{SIGNS[s]} ({SIGNS_EN[s]})" for s in held], sign_dignity(name, held[0]) if sure else None))
    return Untimed(MOON[signs[0]] if len(signs) == 1 else "", Chapter(
        "untimed", "What is certain without a birth time", "Read from the Moon, which moves slowly enough to be known for most days.",
        items), places, HIDDEN)
