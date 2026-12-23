"""A sourced reading of each divisional chart.

The method, and where it comes from:
- what each chart is for, and judging the birth chart's lords of that subject by where they fall in it: BPHS 7.1-8 and
  notes, whose example is the 2nd and 4th lords in the D24 for education;
- the chart's own rising sign as its general vitality: Rao 34.4; and the subject's own house within it: Rao 7.3;
- special rules for the hora (BPHS 7.13-16), the kalamsa and the shashtiamsa (BPHS 7.6-8).
Charts of difficulty (D6, D8, D11, D30) and of general matters (D27, D40, D45) are read through the 1st house only, which
stands for the person. No source found here says how a strong 6th or 8th lord should count in them.
"""
from dataclasses import dataclass, field

from ..calc.chart import Chart, Planet
from ..calc.vargas import VARGAS, shashtiamsa
from ..constants import DUSTHANA, SEVEN, SIGN_LORDS, SIGNS, ordinal
from ..rules.finding import Source, Tone, bphs, rao
from ..rules.yogas import names
from .builder import GOOD_HOUSES, Chapter, Statement, the, varga_statement, verdict
from .vocabulary import TOPICS


@dataclass(frozen=True)
class Plan:
    subject: str                                             # completes "what Venus promises for ..."
    lords: tuple[int, ...] = (1,)                            # houses of the birth chart whose lords are followed
    houses: dict[int, str] = field(default_factory=dict)     # houses of the divisional chart and what they show in it
    significators: dict[str, tuple[str, str]] = field(default_factory=dict)  # planet -> (what it signifies, BPHS verse)


PLANS = {
    "D2": Plan("wealth", (2, 11), significators={"Jupiter": ("wealth", "32.31-34")}),
    "D3": Plan("siblings", (3,), {3: "younger siblings", 11: "elder siblings"}, {"Mars": ("siblings", "32.22-24")}),
    "D4": Plan("property and fortune", (4,), {4: "home and property", 9: "fortune"}),
    "D5": Plan("authority and fame", (5, 10), {5: "authority and fame", 10: "honours and growth"}),
    "D6": Plan("health"),
    "D7": Plan("children", (5,), {5: "children"}, {"Jupiter": ("children", "32.22-24")}),
    "D8": Plan("steadiness through sudden change"),
    "D9": Plan("marriage", (7,), {7: "marriage"}, {"Venus": ("marriage", "32.22-24")}),
    "D10": Plan("career", (10,), {10: "profession and standing"}, {"Sun": ("standing", "7.39-43")}),
    "D11": Plan("recovery from loss"),
    "D12": Plan("parents", (4, 9), {4: "the mother", 9: "the father"},
                {"Moon": ("the mother", "32.22-24"), "Sun": ("the father", "32.22-24")}),
    "D16": Plan("vehicles and comfort", (4,), {4: "vehicles and comfort"}),
    "D20": Plan("spiritual life", (9,), {9: "faith and religious life", 5: "devotion"}),
    "D24": Plan("education", (2, 4), {4: "education"}, {"Jupiter": ("learning", "3.27")}),
    "D27": Plan("overall strength"),
    "D30": Plan("meeting difficulties"),
    "D40": Plan("good fortune in general"),
    "D45": Plan("character and conduct"),
    "D60": Plan("every area of life"),
}
INTROS = {
    "D2": "This chart uses only two signs, so planets are read by whose half they are in, not by houses.",
    "D6": "General tendencies only. This is not medical advice; see a doctor about any health concern.",
    "D60": "Judged for every area of life by the nature of the sixtieth part each planet is in, not by houses, because "
           "this chart’s Lagna moves so fast.",
}


def _lord_titles(chart: Chart, houses: tuple[int, ...]) -> dict[str, str]:
    """Planet -> "4th and 9th lord Venus", each planet once."""
    ruled: dict[str, list[int]] = {}
    for h in houses:
        ruled.setdefault(chart.lord_of(h).name, []).append(h)
    return {name: f"{names([ordinal(h) for h in hs])} lord {name}" for name, hs in ruled.items()}


def _state(p: Planet, code: str) -> tuple[bool | None, str]:
    """Strong, weak or neither in this chart, and why. Dignity is weighed before house, as in the rest of the reading."""
    v = p.vargas[code]
    place = f"{p.name} is in {SIGNS[v.sign]}, the {ordinal(v.house)} house"
    if v.dignity:
        return v.dignity != "debilitated", f"{place}, {'its own sign' if v.dignity == 'own' else v.dignity}"
    return (False if v.house in DUSTHANA else True if v.house in GOOD_HOUSES else None), place


def _house(chart: Chart, code: str, house: int, title: str, text: str, source: Source) -> Statement:
    """A house inside the divisional chart: who is in it, and the state of its lord."""
    sign = (chart.lagna.vargas[code].sign + house - 1) % 12
    lord = chart.planet(SIGN_LORDS[sign])
    helps, strains, plain = [], [], [f"{SIGNS[sign]} is the {ordinal(house)} house of the {code}, ruled by {lord.name}"]
    for p in chart.planets:
        v = p.vargas[code]
        if v.sign != sign:
            continue
        if v.dignity == "debilitated" or (not v.dignity and p.name not in chart.benefics):
            strains.append(f"{p.name} is inside" + (", debilitated" if v.dignity else ""))
        else:
            helps.append(f"{p.name} is inside" + (f", {'in its own sign' if v.dignity == 'own' else v.dignity}" if v.dignity else ""))
    strong, why = _state(lord, code)
    if lord.vargas[code].sign != sign:  # a lord in its own house is already counted above
        (plain if strong is None else helps if strong else strains).append(f"Its lord: {why}")
    if helps and not strains:
        tone: Tone = "supportive"
        outcome = "It is well supported here."
    elif strains and not helps:
        tone, outcome = "challenging", "It is under strain here and asks for more effort."
    elif helps:
        tone, outcome = "mixed", "Help and strain meet here, so results may be uneven."
    else:
        tone, outcome = "mixed", "Nothing here pulls strongly either way."
    evidence, counter = ([*plain, *strains], helps) if tone == "challenging" else ([*plain, *helps], strains)
    return Statement(title, f"{text} {outcome}", tone, evidence, source, counter)


def _tally(chart: Chart, code: str) -> Statement:
    strong, weak = [], []
    for p in chart.planets:
        v = p.vargas[code]
        if v.dignity:
            line = f"{p.name} is {'in its own sign' if v.dignity == 'own' else v.dignity}, {SIGNS[v.sign]}"
            (weak if v.dignity == "debilitated" else strong).append(line)
    title = f"Strength of the planets in the {code}"
    source = bphs("6.42-53") if VARGAS[code].in_bphs else rao("section 6.6")
    if not strong and not weak:
        return Statement(title, "No planet stands out as strong or weak by sign in this chart.", "neutral",
                         ["None is exalted, in its own sign or debilitated"], source)
    if len(strong) > len(weak):
        return Statement(title, "More planets are strong by sign than weak, which steadies this chart.", "supportive",
                         strong, source, weak)
    if len(weak) > len(strong):
        return Statement(title, "More planets are weak by sign than strong, so this chart gives less support.",
                         "challenging", weak, source, strong)
    return Statement(title, "Strong and weak planets balance each other in this chart.", "mixed", strong, source, weak)


def _hora(chart: Chart, plan: Plan) -> list[Statement]:
    """Jupiter, the Sun and Mars work in the Sun's hora; the Moon, Venus and Saturn in the Moon's; Mercury in both."""
    titles = _lord_titles(chart, plan.lords)
    for name, (what, _) in plan.significators.items():
        titles.setdefault(name, f"{name}, significator of {what},")
    out = []
    for name, title in titles.items():
        half = "Sun" if chart.planet(name).vargas["D2"].sign == 4 else "Moon"
        suits = name == "Mercury" or name in (("Jupiter", "Sun", "Mars") if half == "Sun" else ("Moon", "Venus", "Saturn"))
        opening = the(name)[0].upper() + the(name)[1:]
        out.append(Statement(
            f"{title} in the {half}’s hora",
            f"{opening} works well in this half, which favours {plan.subject}."
            if suits else
            f"{opening} gives its results more readily in the other half, so its help with {plan.subject} is quieter.",
            "supportive" if suits else "mixed", [f"{name} is in the {half}’s half of {SIGNS[chart.planet(name).sign]}"],
            bphs("7.13-16")))
    return out


def _kalamsa(chart: Chart) -> list[Statement]:
    """The house whose lord is in a benefic's kalamsa flourishes. The verse says nothing of the others."""
    def host(name: str) -> str:
        return SIGN_LORDS[chart.planet(name).vargas["D16"].sign]

    lord = chart.lord_of(4).name
    good = host(lord) in chart.benefics
    out = [Statement(f"4th lord {lord} in the D16",
                     "The text says a house flourishes when its lord is in a benefic’s part. " +
                     ("That holds here for vehicles and comfort." if good else "That help is absent here, which is not a strain in itself."),
                     "supportive" if good else "mixed",
                     [f"{lord} is in {SIGNS[chart.planet(lord).vargas['D16'].sign]}, ruled by {host(lord)}"], bphs("7.6-8"))]
    helped = [n for n in SEVEN if n != lord and host(n) in chart.benefics]
    if helped:
        topics = names([TOPICS[h] for h in sorted(h for n in helped for h in chart.planet(n).rules)])
        out.append(Statement("Houses helped through the D16", f"The same rule also favours {topics}.", "neutral",
                             [f"{n}, lord of the {names([ordinal(h) for h in sorted(chart.planet(n).rules)])}, is in a sign of {host(n)}"
                              for n in helped], bphs("7.6-8")))
    return out


def _shashtiamsas(chart: Chart) -> list[Statement]:
    """A house gains when its lord is in a benefic shashtiamsa and loses when it is in a malefic one."""
    out = []
    for name in SEVEN:
        p = chart.planet(name)
        part, good = shashtiamsa(p.longitude)
        houses = sorted(p.rules)
        out.append(Statement(
            f"{name}, lord of the {names([ordinal(h) for h in houses])}, in {part}",
            f"This is a {'helpful' if good else 'difficult'} part, which {'supports' if good else 'asks for more care with'} "
            f"{names([TOPICS[h] for h in houses])}.",
            "supportive" if good else "challenging",
            [f"{name} at {p.degree_text} of {SIGNS[p.sign]} is in the part called {part}"], bphs("6.33-41 and 7.6-8")))
    return out


def _placements(chart: Chart, code: str, plan: Plan, source: Source) -> list[Statement]:
    """The birth chart's lords of the subject, then its significators, each planet once."""
    titles = _lord_titles(chart, plan.lords)
    out = [varga_statement(chart.planet(n), code, plan.subject, source, title) for n, title in titles.items()]
    return out + [varga_statement(chart.planet(n), code, what, bphs(ref), f"{n}, significator of {what},")
                  for n, (what, ref) in plan.significators.items() if n not in titles]


def _chapter(chart: Chart, code: str) -> Chapter:
    plan, division = PLANS[code], VARGAS[code]
    if code == "D2":
        items = _hora(chart, plan)
    elif code == "D60":
        items = [*_shashtiamsas(chart), _tally(chart, code)]
    else:
        source = bphs("7.1-8 and notes") if division.in_bphs else rao("section 6.5")
        items = [
            _house(chart, code, 1, f"Rising sign of the {code}", "The rising sign and its lord show the vitality of this chart as a whole.",
                   rao("sections 7.3 and 34.4")),
            *(_kalamsa(chart) if code == "D16" else _placements(chart, code, plan, source)),
            *[_house(chart, code, h, f"{ordinal(h)} house of the {code}", f"This house shows {what}.",
                     rao("sections 6.5 and 7.3")) for h, what in plan.houses.items()],
            _tally(chart, code),
        ]
    ruled = f"the {names([ordinal(h) for h in plan.lords])} lord{'s' if len(plan.lords) > 1 else ''} of the birth chart"
    houses = "" if code == "D2" else " and this chart’s own houses"
    intro = INTROS[code] if code == "D60" else " ".join(
        [f"Judged for {plan.subject}, through {ruled}{houses}.", *([INTROS[code]] if code in INTROS else [])])
    return Chapter(code, f"{code} {division.name}: {division.purpose.lower()}", intro, items, verdict(items))


def read_vargas(chart: Chart) -> list[Chapter]:
    """D2 to D60. The birth chart itself is the subject of the full reading."""
    return [_chapter(chart, code) for code in VARGAS if code != "D1"]
