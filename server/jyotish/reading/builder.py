"""Turns a chart into a sourced reading. Every statement keeps its evidence and counter-evidence."""
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta

from ..calc.chart import Chart, Planet
from ..calc.dasha import DashaTree, Period, active_periods
from ..calc.transits import Window, career_targets, double_transits, relationship_targets
from ..constants import (DASHA_LEVELS, DUSTHANA, KENDRA, NODES, SAV_HIGH, SAV_LOW, SIGN_LORDS, SIGNS, SIGNS_EN, TRIKONA,
                         YEARS_AHEAD, house_from, ordinal)
from ..rules.finding import TRADITION, Finding, Source, Tone, bphs, icas
from ..rules.yogas import find_yogas, names, strains
from .lord_texts import LORD_TEXTS, sloka
from .stages import ADULT, LATER, age, aged_note, topic
from .vocabulary import FIELDS, HOUSES, LAGNA, MOON, NAKSHATRA, PLANETS, SIGN_NATURE, TOPICS

GOOD_HOUSES = KENDRA + TRIKONA
ARTICLED = ("Aspects on", "Condition of", "Conjunctions of", "Position of", "Protection of", "Upapada in", "Rising sign", "Strength of")  # titles that need "the" inside a sentence


@dataclass(frozen=True)
class Statement:
    title: str
    text: str
    tone: Tone
    evidence: list[str]
    source: Source
    counter: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class Verdict:
    tone: Tone
    text: str
    supports: int
    strains: int


@dataclass(frozen=True)
class Chapter:
    id: str
    title: str
    intro: str
    statements: list[Statement]
    verdict: Verdict | None = None


@dataclass(frozen=True)
class Reading:
    as_of: date
    headline: list[str]
    chapters: list[Chapter]


# --- shared weighing -------------------------------------------------------------------------

def _sign(i: int) -> str:
    return f"{SIGNS[i]} ({SIGNS_EN[i]})"


def _in(p: Planet) -> str:
    return f"{p.name} in the {ordinal(p.house)} house, {SIGNS[p.sign]}"


def the(planet: str) -> str:
    return f"the {planet}" if planet in ("Sun", "Moon") else planet


def _topic(house: int) -> str:
    return TOPICS[house]


def _strengths(p: Planet) -> list[str]:
    out = []
    if p.dignity in ("exalted", "moolatrikona", "own"):
        where = {"own": "in its own sign", "moolatrikona": "in its moolatrikona"}.get(p.dignity, p.dignity)
        out.append(f"{p.name} is {where}")
    elif p.dignity in ("friend", "great friend"):
        out.append(f"{p.name} is in a {p.dignity}'s sign")
    if p.vargottama:
        out.append(f"{p.name} is vargottama")
    if p.house in GOOD_HOUSES:
        out.append(f"{p.name} is in the {ordinal(p.house)}, a strong house")
    return out


def lean(up: int, down: int) -> Tone:
    return "supportive" if up >= down + 2 else "challenging" if down >= up + 2 else "mixed"


def _planet_tone(p: Planet) -> Tone:
    return lean(len(_strengths(p)), len(strains(p)))


def verdict(statements: list[Statement]) -> Verdict:
    """Any clear lean decides the tone; the text names the first factor on each side."""
    helps = [s.title for s in statements if s.tone == "supportive"]
    tests = [s.title for s in statements if s.tone == "challenging"]
    up, down = len(helps), len(tests)

    def cite(title: str) -> str:
        return f"the {title[0].lower()}{title[1:]}" if title[0].isdigit() or title.startswith(ARTICLED) else title

    if up > down:
        tone, text = "supportive", f"{'Well supported' if up > down + 1 else 'Leans supportive'}, mainly through {cite(helps[0])}."
    elif down > up:
        tone, text = "challenging", f"{'Needs patience' if down > up + 1 else 'Leans demanding'}, mainly through {cite(tests[0])}."
    elif up:
        tone, text = "mixed", f"Helped by {cite(helps[0])} and tested by {cite(tests[0])}."
    else:
        tone, text = "mixed", "No strong pull either way."
    return Verdict(tone, text, up, down)


# --- statements about houses and planets -----------------------------------------------------

def lord_statement(chart: Chart, house: int) -> Statement:
    p = chart.lord_of(house)
    tone, text = LORD_TEXTS[(house, p.house)]
    plus, minus = _strengths(p), strains(p)
    against = {"supportive": minus, "challenging": plus, "mixed": minus}[tone]
    agreeing = [s for s in (*plus, *minus) if s not in against]
    return Statement(f"{ordinal(house)} lord {p.name} in the {ordinal(p.house)}", text, "mixed" if against else tone,
                     [f"{_sign(chart.sign_of(house))} is the {ordinal(house)} house, ruled by {p.name}", _in(p), *agreeing],
                     bphs(sloka(house, p.house)), against)


def _points(chart: Chart, house: int) -> Statement:
    n = chart.sav[house - 1]
    if house in DUSTHANA:  # translator's note to 72.6: a low score is the favourable one here
        tone, text = (("supportive", "A low score is welcome in a difficult house.") if n < SAV_LOW else
                      ("mixed", "A higher score gives this difficult house more say."))
    else:
        tone, text = (("supportive", "This house is well supported.") if n > SAV_HIGH else
                      ("mixed", "This house has medium support.") if n >= SAV_LOW else
                      ("challenging", "This house has little support, so results need more effort."))
    return Statement(f"{ordinal(house)} house Ashtakavarga", text, tone, [f"{n} points; the average is 28"], bphs("72.3-6"))


def _relief(chart: Chart, house: int, harsh: list[str]) -> list[str]:
    """Why a harsh aspect may still work for the person: the planet's lordship for this Lagna."""
    out = []
    for name in harsh:
        rules = chart.planet(name).rules
        if house in rules:
            out.append(f"{name} rules this house, so it guards its own")
        elif any(h in TRIKONA for h in rules):
            out.append(f"{name} rules the {names([ordinal(h) for h in rules])}, so its pressure is constructive")
    return out


def _company(chart: Chart, house: int) -> list[Statement]:
    out = []
    for p in chart.in_house(house):
        _, gift, strain = PLANETS[p.name]
        minus, good = strains(p), p.name in chart.benefics
        tone: Tone = "supportive" if good and not minus else "challenging" if not good and minus else "mixed"
        out.append(Statement(
            f"{p.name} in the {ordinal(house)}",
            f"{p.name} brings {gift} to {_topic(house)}. Under pressure this shows as {strain}.",
            tone, [_in(p), *_strengths(p)], bphs("3.11-13 and 11.2-13; ICAS notes, significations of the planets"), minus))
    good = [p.name for p in chart.aspecting(house) if p.name in chart.benefics]
    harsh = [p.name for p in chart.aspecting(house) if p.name not in chart.benefics and p.name not in NODES]
    if good or harsh:
        text = " ".join(([f"The aspect of {names(good)} protects this area."] if good else []) +
                        ([f"The aspect of {names(harsh)} adds pressure or demands effort."] if harsh else []))
        relief = _relief(chart, house, harsh)
        out.append(Statement(f"Aspects on the {ordinal(house)}", text,
                             "supportive" if not harsh else "mixed" if good or relief else "challenging",
                             [f"{n} aspects the {ordinal(house)} house" for n in good + harsh], bphs("26.2-5"), relief))
    return out


def _house_statements(chart: Chart, house: int) -> list[Statement]:
    return [lord_statement(chart, house), *_company(chart, house), _points(chart, house)]


def _planet_line(p: Planet, title: str, text: str, source: Source) -> Statement:
    return Statement(title, text, _planet_tone(p), [_in(p), *_strengths(p)], source, strains(p))


def varga_statement(p: Planet, which: str, subject: str, source: Source, title: str = "") -> Statement:
    """A planet of the birth chart judged by where it falls in a divisional chart."""
    v = p.vargas[which]
    if v.dignity == "debilitated" or (v.house in DUSTHANA and v.dignity is None):
        tone, verb = "challenging", "tempers"
    elif v.dignity in ("own", "exalted") or v.house in GOOD_HOUSES:
        tone, verb = "supportive", "confirms"
    else:
        tone, verb = "mixed", "neither strengthens nor weakens"
    note = f", {'own sign' if v.dignity == 'own' else v.dignity}" if v.dignity else ""
    return Statement(f"{title or p.name} in the {which}", f"The {which} {verb} what {the(p.name)} promises for {subject}.", tone,
                     [f"{p.name} is in {SIGNS[v.sign]}, the {ordinal(v.house)} house of the {which}{note}"], source)


def _from_finding(f: Finding) -> Statement:
    return Statement(f.name, f.summary, f.tone, f.evidence, f.source, f.counter)


# --- chapters --------------------------------------------------------------------------------

def _self(chart: Chart) -> Chapter:
    lagna, moon, ak = chart.lagna, chart.planet("Moon"), chart.karaka("AK")
    items = [
        Statement(f"{SIGNS[lagna.sign]} rising", LAGNA[lagna.sign], "neutral",
                  [f"Lagna at {lagna.degree_text} {_sign(lagna.sign)}",
                   f"BPHS 4.6-24 describes it as {SIGN_NATURE[lagna.sign]}"], icas("characteristics of the Lagnas")),
        lord_statement(chart, 1),
        Statement(f"Moon in {SIGNS[moon.sign]}", MOON[moon.sign], "neutral", [_in(moon)], icas("Moon in the signs")),
        Statement(f"Born under {moon.nakshatra}", f"Those born under it are described as {NAKSHATRA[moon.nakshatra]}.", "neutral",
                  [f"Moon in {moon.nakshatra}, pada {moon.pada}, ruled by {moon.nakshatra_lord}"],
                  icas("characteristics of the birth stars")),
        _planet_line(moon, "Condition of the mind",
                     "The Moon is waxing, which lends resilience." if chart.waxing else
                     "The Moon is waning, which turns attention inward.", bphs("3.11-13")),
        *_company(chart, 1),
        _planet_line(ak, f"{ak.name} as Atmakaraka",
                     f"The deeper lesson concerns {PLANETS[ak.name][0]}, met mainly through {_topic(ak.house)}.",
                     bphs("32.1-12")),
    ]
    return Chapter("self", "Personality", "Temperament, mind and direction.", items,
                   verdict(items))


def _houses(chart: Chart) -> list[Chapter]:
    out = []
    for h in range(1, 13):
        items = _house_statements(chart, h)
        out.append(Chapter(f"house-{h}", f"{ordinal(h)} house: {HOUSES[h][0]}",
                           f"{_sign(chart.sign_of(h))}. Covers {HOUSES[h][1]}.", items, verdict(items)))
    return out


def _role(p: Planet) -> str:
    """Functional role for this Lagna from house ownership (BPHS 34.2-7, 34.13)."""
    if p.name in NODES:
        return f"It has no sign of its own here and acts through {SIGN_LORDS[p.sign]}, the lord of {SIGNS[p.sign]}."
    ruled = names([ordinal(h) for h in p.rules])
    if 1 in p.rules:
        others = [ordinal(h) for h in p.rules if h != 1]
        return f"It rules the Lagna{' and the ' + names(others) if others else ''}, so it speaks for the person."
    trine = any(h in (5, 9) for h in p.rules)
    if trine and any(h in (4, 7, 10) for h in p.rules):
        return f"It rules the {ruled}, an angle and a trine, which makes it a yogakaraka."
    if trine:
        return f"It rules the {ruled}. Owning a trine makes it helpful for this Lagna."
    if any(h in (3, 6, 11) for h in p.rules):
        return f"It rules the {ruled}. Owning the 3rd, 6th or 11th makes its results demanding."
    return f"It rules the {ruled}, and its results depend on its company."


def _planets(chart: Chart) -> Chapter:
    items = []
    for p in chart.planets:
        signifies, gift, strain = PLANETS[p.name]
        weight = {"supportive": f"It is well placed, so {gift} come more easily.",
                  "mixed": f"It offers {gift}, with {strain} as the shadow.",
                  "challenging": f"It is under strain, so watch for {strain}."}[_planet_tone(p)]
        text = f"{p.name} stands for {signifies}. {_role(p)} {weight}"
        if p.retrograde:
            text += " Being retrograde, it tends to work through review and second attempts."
        items.append(_planet_line(p, _in(p), text, bphs("3.11-13 and 34.2-13; ICAS notes, significations of the planets")))
    return Chapter("planets", "The nine planets",
                   "What each planet stands for, its role for this Lagna, and its condition.", items)


def _yogas(findings: list[Finding]) -> Chapter:
    order = {"supportive": 0, "mixed": 1, "challenging": 2, "neutral": 3}
    items = [_from_finding(f) for f in sorted(findings, key=lambda f: order[f.tone])]
    return Chapter("yogas", "Yogas and doshas",
                   "Named combinations. A yoga shows potential, which its planets deliver in their dashas.", items)


def _career(chart: Chart, findings: list[Finding]) -> Chapter:
    lord, amk = chart.lord_of(10), chart.karaka("AmK")
    fields = list(dict.fromkeys((FIELDS[lord.name], FIELDS[amk.name])))
    items = [
        *_house_statements(chart, 10),
        varga_statement(lord, "D10", "career", bphs("7.1-8 and notes")),
        _planet_line(amk, f"{amk.name} as Amatyakaraka",
                     f"Career develops through {_topic(amk.house)}, helped by {PLANETS[amk.name][1]}.", bphs("32.13-17")),
        *[_from_finding(f) for f in findings if f.id in ("amala", "raja-10")],
        Statement("Fields that fit", f"Natural fits include {'; also '.join(fields)}.", "neutral",
                  [f"{lord.name} rules the 10th", f"{amk.name} is the Amatyakaraka"], icas("significations of the planets")),
    ]
    return Chapter("career", "Career", "The 10th house, its lord, the D10 and the Amatyakaraka.", items,
                   verdict(items))


def _wealth(chart: Chart, findings: list[Finding]) -> Chapter:
    items = [*_house_statements(chart, 2), *_house_statements(chart, 11)]
    for h in (5, 9):
        p = chart.lord_of(h)
        items.append(_planet_line(p, f"{ordinal(h)} lord {p.name} as a source of wealth",
                                  "The text names the 5th and 9th houses as special sources of wealth.", bphs("34.2-7")))
    items.append(_planet_line(chart.planet("Jupiter"), "Jupiter, significator of wealth",
                              "Jupiter shows how easily means grow.", bphs("32.31-34")))
    items += [_from_finding(f) for f in findings if f.category == "Wealth yoga"]
    return Chapter("wealth", "Wealth", "Savings (2nd), gains (11th) and fortune (5th and 9th).", items,
                   verdict(items))


def _upapada(chart: Chart) -> list[Statement]:
    ul = chart.arudha("UL")
    touching = [p for p in chart.planets if p.sign == ul.sign or ul.falls_in in p.aspects]
    good = [p.name for p in touching if p.name in chart.benefics]
    harsh = [p.name for p in touching if p.name not in chart.benefics]
    second = (ul.sign + 1) % 12
    after = [p for p in chart.planets if p.sign == second]
    kind = [p.name for p in after if p.name in chart.benefics]
    contact = ([f"{names(good)}: benefic contact"] if good else []) + ([f"{names(harsh)}: harsh contact"] if harsh else [])
    return [
        Statement(f"Upapada in {SIGNS[ul.sign]}",
                  "Benefic contact with the Upapada supports a lasting bond." if good and not harsh else
                  "The Upapada has both kind and harsh contact, so the bond grows by working through differences." if good else
                  "The Upapada lacks benefic support, so commitment benefits from time and clear agreements.",
                  "supportive" if good and not harsh else "mixed" if good else "challenging",
                  [f"Upapada falls in the {ordinal(ul.falls_in)} house", *contact], bphs("30.1-6")),
        Statement("What sustains the bond", "The 2nd from the Upapada shows what keeps a marriage going. " + (
                      "A benefic there is encouraging." if kind else
                      "Harsher planets there call for deliberate care." if after else
                      f"It is empty, so {SIGN_LORDS[second]}, its lord, carries the result."),
                  "supportive" if kind else "challenging" if after else "neutral",
                  [f"2nd from the Upapada is {_sign(second)}" + (f" with {names(after)}" if after else "")],
                  bphs("30.7-12")),
    ]


def _relationships(chart: Chart, findings: list[Finding]) -> Chapter:
    lord, dk = chart.lord_of(7), chart.karaka("DK")
    items = [
        *_house_statements(chart, 7),
        varga_statement(lord, "D9", "partnership", bphs("7.1-8 and notes")),
        _planet_line(chart.planet("Venus"), "Venus, significator of partnership",
                     "Venus shows how affection is given and received.", bphs("32.31-34")),
        _planet_line(dk, f"{dk.name} as Darakaraka",
                     f"A partner may show {PLANETS[dk.name][1]}, with {PLANETS[dk.name][2]} as the shared lesson.",
                     bphs("32.13-17")),
        *_upapada(chart),
        *[_from_finding(f) for f in findings if f.category == "Relationship check"],
    ]
    return Chapter("relationships", "Relationships", "The 7th house, Venus, the D9, the Darakaraka and the Upapada.",
                   items, verdict(items))


def _wellbeing(chart: Chart) -> Chapter:
    helpers = [p.name for p in chart.planets if p.name in chart.benefics and p.house in GOOD_HOUSES]
    items = [
        lord_statement(chart, 1), _points(chart, 1),
        Statement("Protection of the Lagna",
                  "A benefic in an angle or trine is named as a strong protection for the body." if helpers else
                  "No benefic holds an angle or trine, so regular habits matter more.",
                  "supportive" if helpers else "challenging",
                  [f"{names(helpers)} in an angle or trine" if helpers else
                   "No natural benefic in houses 1, 4, 5, 7, 9 or 10"], bphs("12.1-2 and notes")),
        _planet_line(chart.planet("Moon"), "Emotional balance", "The Moon shows how stress is absorbed and released.",
                     bphs("3.12-13")),
        lord_statement(chart, 6), _points(chart, 6), lord_statement(chart, 8), _points(chart, 8),
    ]
    return Chapter("wellbeing", "Well-being",
                   "General tendencies in energy and stress. This is not medical advice; see a doctor about any health concern.",
                   items, verdict(items))


# --- time ------------------------------------------------------------------------------------

def period_houses(chart: Chart, lord: str) -> list[int]:
    """The houses a period lord rules and occupies, which are what its period is about."""
    p = chart.planet(lord)
    return list(dict.fromkeys([*p.rules, p.house]))


def period_statement(chart: Chart, chain: list[Period], years: int, over: bool = False) -> Statement:
    """A dasha judged by its lord's placement and dignity (BPHS 47.3-6), in words for the age, and in the past tense when it is over."""
    p, period = chart.planet(chain[-1].lord), chain[-1]
    tone, bad = _planet_tone(p), strains(p)
    topics = names([topic(h, years) for h in period_houses(chart, p.name)])
    mood = {"supportive": "It is a comparatively helpful period.", "mixed": "Expect progress and friction together.",
            "challenging": "It is a period for patience, simplification and good support."}[tone]
    if over:
        mood = {"supportive": "It was a comparatively helpful period.", "mixed": "Progress and friction came together.",
                "challenging": "It was a period that asked for patience and good support."}[tone]
    text = f"Attention {'was on' if over else 'turns to'} {topics}. {mood}"
    if len(chain) > 1:
        above = chain[-2].lord
        gap = house_from(p.sign, chart.planet(above).sign)
        if gap in DUSTHANA:
            text += f" {p.name} and {above} are awkwardly placed from each other, so their aims {'could' if over else 'can'} pull apart."
            bad = [*bad, f"{p.name} is {ordinal(gap)} from the higher period lord {above}"]
            tone = "mixed" if tone == "supportive" else tone
    label = DASHA_LEVELS[len(chain) - 1]
    return Statement(f"{' / '.join(c.lord for c in chain)} {label}", text, tone,
                     [f"{period.start:%d %b %Y} to {period.end:%d %b %Y}", _in(p), *_strengths(p), *aged_note(years)], bphs("47.3-6"), bad)


def birthday(tree: DashaTree) -> date:
    """The first period starts at birth."""
    return tree.periods[0].start.date()


def _current(chart: Chart, tree: DashaTree, on: datetime) -> Chapter:
    chain = active_periods(tree, on)
    intro = (f"Periods running on {on:%d %b %Y}." if chain else
             f"No Vimshottari period covers {on:%d %b %Y}. It falls outside the 120-year cycle from birth.")
    return Chapter("current", "Now", intro, [period_statement(chart, chain[:i + 1], age(birthday(tree), on.date())) for i in range(len(chain))])


def window_statement(tree: DashaTree, title: str, w: Window, over: bool = False) -> Statement:
    lords = [c.lord for c in active_periods(tree, datetime.combine(w.start, datetime.min.time()))][:2]
    count = len(w.targets)
    verb, tends, such = ("touched", "tended", "that time") if over else ("touch", "tends", "such times")
    return Statement(
        f"{title} window: {w.start:%b %Y} to {w.end:%b %Y}",
        f"Jupiter and Saturn both {verb} {count} {title.lower()} point{'s' if count > 1 else ''}. "
        f"The subject {tends} to come forward at {such}. It is not a {'record' if over else 'promise'} of an event.", "neutral",
        [*w.targets, *([f"During {' / '.join(lords)}"] if lords else [])], TRADITION)


def _windows(chart: Chart, tree: DashaTree, on: datetime, years: int) -> list[Statement]:
    out = []
    for title, targets in (("Relationship", relationship_targets(chart)), ("Career", career_targets(chart))):
        found = [w for w in double_transits(chart, targets, on.date(), years) if age(birthday(tree), w.start) >= ADULT]
        best = sorted(found, key=lambda w: (-len(w.targets), w.start))[:4]
        out += [window_statement(tree, title, w) for w in sorted(best, key=lambda w: w.start)]
    return out


def _ahead(chart: Chart, tree: DashaTree, on: datetime, years: int = YEARS_AHEAD) -> Chapter:
    limit = on + timedelta(days=years * 365.25)
    items = [period_statement(chart, [m, a], age(birthday(tree), a.start.date())) for m in tree.periods for a in m.sub if on < a.start < limit]
    if active_periods(tree, on):
        items += _windows(chart, tree, on, years)
    return Chapter("ahead", f"The next {years} years", "Upcoming sub-periods, then the strongest transit windows.", items)


def _headline(chart: Chart, houses: list[Chapter], now: Chapter, years: int) -> list[str]:
    def topics(chapters: list[Chapter]) -> str:
        return names([topic(int(c.id.removeprefix("house-")), years) for c in chapters])

    ranked = sorted(houses, key=lambda c: c.verdict.strains - c.verdict.supports)
    out = [f"{SIGNS[chart.lagna.sign]} rising with the Moon in {SIGNS[chart.planet('Moon').sign]}. "
           f"{LAGNA[chart.lagna.sign]}",
           f"Strongest areas: {topics(ranked[:3])}.", f"Areas needing patience: {topics(ranked[-2:])}."]
    if now.statements:
        s = now.statements[min(1, len(now.statements) - 1)]
        out.append(f"{s.title} is running. {s.text}")
    return out


GROWN = ("career", "wealth", "relationships", "house-7", "house-10")


def build_reading(chart: Chart, tree: DashaTree, as_of: date, gender: str = "") -> Reading:
    on = datetime.combine(as_of, datetime.min.time())
    findings, houses, now = find_yogas(chart, gender), _houses(chart), _current(chart, tree, on)
    years = age(birthday(tree), as_of)
    chapters = [
        _self(chart), _career(chart, findings), _wealth(chart, findings), _relationships(chart, findings),
        _wellbeing(chart), now, _ahead(chart, tree, on), _yogas(findings), _planets(chart), *houses]
    if years < ADULT:  # the birth chart describes a whole life, so chapters on adult subjects say so
        chapters = [replace(c, intro=f"{LATER} {c.intro}") if c.id in GROWN else c for c in chapters]
    return Reading(as_of, _headline(chart, houses, now, years), chapters)
