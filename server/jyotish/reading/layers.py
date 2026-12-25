"""Three layers for each bhava, one on top of the other: the birth chart, its divisional chart, then the day's transits.

- Birth chart: position, aspect and conjunction (PAC) as the class notes teach it. A planet's position is judged by its
  relationship with the lord of the sign it is in, an aspect by whether the planet is a natural benefic, and a conjunction
  by relationship or by the yoga it makes.
- Divisional chart: the same statements as the divisional chart's own reading.
- Gochara: the same statements as the day's transits, kept to the planets that reach this bhava.
The outcome puts the three together with one fixed rule. That rule is common practice, and no text used here states it.
"""
from dataclasses import dataclass, replace
from datetime import date

from ..calc.chart import Chart, Planet
from ..calc.dasha import DashaTree, active_periods
from ..calc.dignity import compound_relation
from ..calc.transits import SkyBody, reach
from ..calc.vargas import VARGAS
from ..constants import DASHA_LEVELS, NODES, SEVEN, SIGNS, ordinal
from ..rules.finding import TRADITION, Finding, Tone, bphs, icas
from ..rules.yogas import find_yogas, names, strains
from .builder import Chapter, Statement, Verdict, _in, _strengths, birthday, lean, period_houses, the, varga_statement, verdict
from .day_reading import Day
from .stages import ADULT, REF, age
from .varga_reading import _house, _shashtiamsas, _tally, read_vargas
from .vocabulary import HOUSES

PAC = icas("position, aspect and conjunction (PAC), slide 145")
# The divisional chart that judges each bhava. D9 shows the strength of planets, so it serves the 1st. No chart is named for
# the 12th, so the D60 serves it: BPHS 7.6-8 judges any house by the sixtieth part its lord is in.
BHAVA_VARGA = {1: "D9", 2: "D2", 3: "D3", 4: "D4", 5: "D7", 6: "D6", 7: "D9", 8: "D8", 9: "D20", 10: "D10", 11: "D2", 12: "D60"}
FIRST_HOUSE_ONLY = ("D6", "D8")   # charts of difficulty, read through their own 1st house
LORD_ONLY = ("D2", "D60")         # charts read by the part the lord is in, not by houses


@dataclass(frozen=True)
class Placed:
    name: str
    sign: int
    retrograde: bool


@dataclass(frozen=True)
class Link:
    planet: str
    kind: str   # "inside", "aspect" or "conjunction"
    sign: int   # where it lands
    tone: Tone


@dataclass(frozen=True)
class Layer:
    id: str            # "birth", "varga" or "gochara"
    title: str
    intro: str
    first: int         # sign of the 1st house
    focus: int         # sign judged in this layer
    bodies: list[Placed]
    links: list[Link]
    statements: list[Statement]
    verdict: Verdict


@dataclass(frozen=True)
class Outcome:
    answer: str        # "yes", "later", "unclear" or "effort"
    title: str
    text: str
    timing: Statement  # the running periods, shown beside the answer and not counted in it


@dataclass(frozen=True)
class Bhava:
    house: int
    title: str
    covers: str
    lord: str
    layers: list[Layer]
    outcome: Outcome


@dataclass(frozen=True)
class Layers:
    as_of: date
    bhavas: list[Bhava]


def _balance(plus: list[str], minus: list[str]) -> Tone:
    if plus and minus:
        return lean(len(plus), len(minus))
    return "supportive" if plus else "challenging" if minus else "neutral"


def _state(title: str, texts: dict[Tone, str], plus: list[str], minus: list[str], notes: list[str]) -> Statement:
    tone = _balance(plus, minus)
    evidence, counter = ([*notes, *minus], plus) if tone == "challenging" else ([*notes, *plus], minus)
    return Statement(title, texts[tone], tone, evidence, PAC, counter)


# --- layer 1: position, aspect, conjunction --------------------------------------------------

def _position(chart: Chart, house: int) -> Statement:
    p = chart.lord_of(house)
    return _state(f"Position of the {ordinal(house)} lord {p.name}", {
        "supportive": "The lord is well placed, so it can deliver what this bhava promises.",
        "mixed": "The lord’s place helps in one way and strains in another.",
        "challenging": "The lord’s place holds back what it can deliver.",
        "neutral": "The lord’s place gives no clear lean."}, _strengths(p), strains(p), [_in(p)])


def _inside(chart: Chart, house: int) -> tuple[list[Statement], list[Link]]:
    """Planets in the bhava, by their relationship with its lord. The nodes have none in the notes, so they are not counted."""
    inside = chart.in_house(house)
    if not inside:
        return [], []
    plus, minus, notes, links = [], [], [], []
    for p in inside:
        kind: Tone = "neutral"
        if p.name in NODES:
            notes.append(f"{_in(p)}: the notes give the nodes no friends or enemies, so it is not counted")
        elif p.dignity in ("exalted", "moolatrikona", "own", "great friend", "friend"):
            kind = "supportive"
            plus.append(f"{_in(p)}: {_dignity(p)}")
        elif p.dignity == "neutral":
            notes.append(f"{_in(p)}: a neutral sign")
        else:
            kind = "challenging"
            minus.append(f"{_in(p)}: {_dignity(p)}")
        links.append(Link(p.name, "inside", p.sign, kind))
    counted = [x.planet for x in links if x.tone != "neutral"] or [p.name for p in inside]
    who, be = names([the(n) for n in counted]), "is" if len(counted) == 1 else "are"
    who = who[0].upper() + who[1:]
    return [_state(f"{names([p.name for p in inside])} in the {ordinal(house)}", {
        "supportive": f"{who} {be} at ease here, which helps this bhava.",
        "mixed": f"{who} {be} at ease in part, so help and strain meet here.",
        "challenging": f"{who} {be} not at ease here, which strains this bhava.",
        "neutral": f"{who} {be} here without a clear lean."}, plus, minus, notes)], links


def _dignity(p: Planet) -> str:
    return {"own": "its own sign", "moolatrikona": "its moolatrikona", "exalted": "exalted", "debilitated": "debilitated"}.get(
        p.dignity, f"{'an' if p.dignity == 'enemy' else 'a'} {p.dignity}’s sign")


def _aspects(chart: Chart, house: int) -> tuple[Statement, list[Link]]:
    """Aspects on the bhava and on its lord, by natural benefic or malefic. The notes count the nodes as malefics."""
    lord, plus, minus, links = chart.lord_of(house), [], [], []
    for target, at, sign in ((f"the {ordinal(house)} house", house, chart.sign_of(house)),
                             (f"its lord {lord.name}", lord.house, lord.sign)):
        if at == house and target.startswith("its"):
            continue  # the lord is in its own bhava, so both are reached by the same aspects
        for p in chart.aspecting(at):
            if p.name == lord.name:
                plus.append(f"{p.name} aspects {target}, which it rules, so it guards its own")
                good = True
            else:
                good = p.name in chart.benefics
                (plus if good else minus).append(f"{p.name}, a natural {'benefic' if good else 'malefic'}, aspects {target}")
            links.append(Link(p.name, "aspect", sign, "supportive" if good else "challenging"))
    return _state(f"Aspects on the {ordinal(house)} and its lord", {
        "supportive": "Helpful aspects protect this bhava.", "mixed": "Helpful and harsh aspects both reach this bhava.",
        "challenging": "Harsh aspects ask for more effort here.", "neutral": "No planet aspects this bhava or its lord."},
        plus, minus, [] if plus or minus else [f"No full aspect falls on the {ordinal(house)} house or on {lord.name}"]), links


def _conjunction(chart: Chart, house: int, findings: list[Finding]) -> tuple[Statement, list[Link]]:
    """Planets in the lord's sign, by the yoga they make with it, or else by their compound relationship."""
    lord, signs = chart.lord_of(house), {p.name: p.sign for p in chart.planets}
    plus, minus, notes, links = [], [], [], []
    for p in chart.in_house(lord.house):
        if p.name == lord.name:
            continue
        kind: Tone = "neutral"
        yogas = [f for f in findings if {lord.name, p.name} <= set(f.planets) and f.tone in ("supportive", "challenging")]
        relation = compound_relation(lord.name, p.name, signs) if p.name in SEVEN else ""
        if yogas:
            kind = yogas[0].tone
            (plus if kind == "supportive" else minus).append(f"{lord.name} is with {p.name}, which makes {yogas[0].name}")
        elif not relation:
            notes.append(f"{lord.name} is with {p.name}; the notes give the nodes no friends or enemies, so it is not counted")
        elif relation == "neutral":
            notes.append(f"{lord.name} is with {p.name}, a neutral")
        else:
            kind = "supportive" if "friend" in relation else "challenging"
            (plus if kind == "supportive" else minus).append(f"{lord.name} is with {p.name}, {'an' if relation == 'enemy' else 'a'} {relation}")
        links.append(Link(p.name, "conjunction", lord.sign, kind))
    return _state(f"Conjunctions of the {ordinal(house)} lord {lord.name}", {
        "supportive": "The lord is in good company.", "mixed": "The lord’s company both helps and strains it.",
        "challenging": "The lord’s company strains it.",
        "neutral": "The lord’s company gives no clear lean." if links else "The lord stands alone, so nothing joins its results."},
        plus, minus, notes if links else [f"No other planet is in {SIGNS[lord.sign]}"]), links


def _birth(chart: Chart, house: int, findings: list[Finding]) -> Layer:
    inside, in_links = _inside(chart, house)
    aspects, to_links = _aspects(chart, house)
    company, with_links = _conjunction(chart, house, findings)
    items = [_position(chart, house), *inside, aspects, company]
    return Layer("birth", "Birth chart", "Position, aspect and conjunction (PAC) only. The bhava’s own page also counts Ashtakavarga and the "
                 "verses on its lord, so the two can lean differently.", chart.lagna.sign,
                 chart.sign_of(house), [Placed(p.name, p.sign, p.retrograde) for p in chart.planets],
                 [*in_links, *to_links, *with_links], items, verdict(items))


# --- layer 2: the divisional chart -----------------------------------------------------------

def _varga(chart: Chart, house: int, readings: dict[str, Chapter]) -> Layer:
    code, lord = BHAVA_VARGA[house], chart.lord_of(house)
    first = chart.lagna.vargas[code].sign
    intro = readings[code].intro
    if house == 1:
        intro = "Judged for the strength of the 1st lord, through this chart’s rising sign."
        items = [_house(chart, code, 1, f"Rising sign of the {code}", "The rising sign and its lord show the vitality of this chart as a whole.",
                        readings[code].statements[0].source),
                 varga_statement(lord, code, "the self", bphs("7.1-8 and notes"), f"1st lord {lord.name}"), _tally(chart, code)]
    elif house == 12:
        intro = "Judged by the nature of the sixtieth part that the 12th lord is in."
        items = [s for s in _shashtiamsas(chart) if s.title.startswith(f"{lord.name}, ")]
    else:
        items = readings[code].statements
    focus = lord.vargas[code].sign if code in LORD_ONLY else first if code in FIRST_HOUSE_ONLY else (first + house - 1) % 12
    inside = [Link(p.name, "inside", focus, _varga_tone(p, code, chart)) for p in chart.planets
              if p.vargas[code].sign == focus and (code not in LORD_ONLY or p.name == lord.name)]
    return Layer("varga", f"{code} {VARGAS[code].name}", intro, first, focus,
                 [Placed(p.name, p.vargas[code].sign, p.retrograde) for p in chart.planets], inside, items, verdict(items))


def _varga_tone(p: Planet, code: str, chart: Chart) -> Tone:
    if code in LORD_ONLY:
        return "neutral"
    d = p.vargas[code].dignity
    return "supportive" if d in ("own", "exalted") or (not d and p.name in chart.benefics) else "challenging"


# --- layer 3: gochara ------------------------------------------------------------------------

def _touch(chart: Chart, house: int, sky: dict[str, SkyBody]) -> tuple[Statement, list[Link]]:
    """Whether transiting Jupiter and Saturn occupy or aspect the same point: the bhava or the birth place of its lord."""
    lord = chart.lord_of(house)
    points = {f"the {ordinal(house)} house": chart.sign_of(house), f"the birth place of its lord {lord.name}": lord.sign}
    reached = {n: reach(sky[n].sign, a) for n, a in (("Jupiter", (5, 7, 9)), ("Saturn", (3, 7, 10)))}
    both = any(all(sign in r for r in reached.values()) for sign in points.values())
    hits = [f"{n} touches {what} from {SIGNS[sky[n].sign]}" for n, r in reached.items() for what, sign in points.items() if sign in r]
    links = [Link(n, "inside" if sky[n].sign == sign else "aspect", sign, "supportive" if both else "neutral")
             for n, r in reached.items() for sign in dict.fromkeys(points.values()) if sign in r]
    text = ("Jupiter and Saturn meet on one point here, so the subject tends to come forward." if both else
            "Jupiter and Saturn reach this bhava at different points or one at a time, which is a weaker signal." if hits else
            "Neither Jupiter nor Saturn reaches this bhava now, so the subject tends to stay quiet.")
    return Statement(f"Jupiter and Saturn on the {ordinal(house)}", text, "supportive" if both else "neutral",
                     hits or [f"Jupiter is in {SIGNS[sky['Jupiter'].sign]} and Saturn is in {SIGNS[sky['Saturn'].sign]}"], TRADITION), links


def _gochara(chart: Chart, house: int, day: Day) -> Layer:
    sky, lord, sign = {b.name: b for b in day.bodies}, chart.lord_of(house), chart.sign_of(house)
    said = {s.title.split(" ")[0]: s for s in day.chapter.statements[:len(day.bodies)]}
    here = [b.name for b in day.bodies if b.sign == sign]
    touch, links = _touch(chart, house, sky)
    items = [touch, *[said[n] for n in dict.fromkeys([lord.name, *here])]]
    drawn = {(link.planet, link.sign) for link in links}
    links += [Link(n, "inside", sign, said[n].tone) for n in here if (n, sign) not in drawn]
    return Layer("gochara", "Gochara", f"Transits at noon on {day.as_of.day} {day.as_of:%b %Y}, for the planets in this bhava and for its lord.",
                 chart.lagna.sign, sign, [Placed(b.name, b.sign, b.retrograde) for b in day.bodies], links, items, verdict(items))


# --- the three together ----------------------------------------------------------------------

_WEIGHT = {"supportive": 1, "mixed": 0, "neutral": 0, "challenging": -1}


def decide(birth: Tone, varga: Tone, gochara: Tone) -> str:
    """The two charts say whether there is support. Gochara only says whether this is the time for it."""
    promise = _WEIGHT[birth] + _WEIGHT[varga]
    if promise > 0:
        return "later" if gochara == "challenging" else "yes"
    return "unclear" if promise == 0 else "effort"


_TITLES = {"yes": "Yes", "later": "Yes, but not now", "unclear": "Unclear", "effort": "No, it needs effort"}


def _outcome(chart: Chart, house: int, tree: DashaTree, day: Day, layers: list[Layer]) -> Outcome:
    birth, varga, gochara = (layer.verdict.tone for layer in layers)
    answer, code = decide(birth, varga, gochara), BHAVA_VARGA[house]
    charts = ({"supportive": "Both charts support this bhava.", "challenging": "Both charts strain this bhava."}.get(birth) if birth == varga else None) or (
        "Neither chart leans clearly." if birth == varga else
        f"The birth chart and the {code} disagree." if _WEIGHT[birth] + _WEIGHT[varga] == 0 else
        f"The {'birth chart' if birth != 'mixed' else code} {'supports' if answer in ('yes', 'later') else 'strains'} this bhava, "
        f"and the {code if birth != 'mixed' else 'birth chart'} does not lean.")
    now = {"supportive": "Gochara helps on this date", "mixed": "Gochara does not lean on this date",
           "challenging": "Gochara is against it on this date"}[gochara]
    end = {"yes": ".", "later": ", so a later date may serve better.", "unclear": ", which cannot settle it alone.",
           "effort": {"challenging": ", which adds to the strain.", "mixed": "."}.get(gochara, ", but it cannot give what the charts do not.")}[answer]
    return Outcome(answer, _TITLES[answer], f"{charts} {now}{end}", _timing(chart, house, tree, day))


GROWN = {7: "marriage and business", 10: "a career"}  # subjects that belong to adult life


def _for_age(outcome: Outcome, house: int, years: int) -> Outcome:
    """Kala: what a chart promises for adult life is not a yes for a child today."""
    if years >= ADULT or house not in GROWN:
        return outcome
    subject = GROWN[house]
    answer = "later" if outcome.answer == "yes" else outcome.answer
    text = (f"The charts support this bhava, but {subject} belong{'s' if house == 10 else ''} to adult life. Read it as a promise for later, not for age {max(years, 0)}."
            if answer == "later" else f"{outcome.text} {subject[0].upper()}{subject[1:]} belong{'s' if house == 10 else ''} to adult life, so this is not about age {max(years, 0)}.")
    timing = replace(outcome.timing, evidence=[*outcome.timing.evidence, f"The answer is read for the age ({REF})"])
    return Outcome(answer, _TITLES[answer], text, timing)


def _timing(chart: Chart, house: int, tree: DashaTree, day: Day) -> Statement:
    chain = active_periods(tree, day.moment)
    linked = [(p, level) for p, level in zip(chain, DASHA_LEVELS) if house in period_houses(chart, p.lord)]
    about = {p.lord: "rules" if house in chart.planet(p.lord).rules else "is in" for p, _ in linked}
    text = (f"The running periods reach this bhava through {names([the(n) for n in about])}, so its results can show now." if linked else
            "No running period lord rules or occupies this bhava, so it may stay quiet even where the layers agree." if chain else
            "No Vimshottari period covers this date, so the layers stand alone.")
    return Statement("Running periods", text, "neutral",
                     [f"{p.lord} runs the {level} and {about[p.lord]} the {ordinal(house)}" for p, level in linked] or
                     [f"Running: {' / '.join(p.lord for p in chain)}" if chain else "The 120-year cycle from birth does not reach this date"],
                     bphs("47.3-6"))


def read_layers(chart: Chart, tree: DashaTree, day: Day, gender: str = "") -> Layers:
    findings, readings = find_yogas(chart, gender), {c.id: c for c in read_vargas(chart)}
    out = []
    for house in range(1, 13):
        layers = [_birth(chart, house, findings), _varga(chart, house, readings), _gochara(chart, house, day)]
        out.append(Bhava(house, HOUSES[house][0], HOUSES[house][1], chart.lord_of(house).name, layers,
                         _for_age(_outcome(chart, house, tree, day, layers), house, age(birthday(tree), day.as_of))))
    return Layers(day.as_of, out)
