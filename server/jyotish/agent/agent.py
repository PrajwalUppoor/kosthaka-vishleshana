"""The agent: understand the question, then look, note what was found and decide again, until a rule says there is enough to answer.

Every fact comes from the calculation and reading layers. The rule tables only choose which to fetch and which answer fits, so an answer can
always be traced to its steps, its rule and its sources.
"""
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta

from ..calc.chart import Chart
from ..calc.dasha import DashaTree, active_periods
from ..calc.transits import career_targets, double_transits, relationship_targets, sade_sati
from ..constants import LAST_DAY, YEARS_AHEAD, ordinal
from ..reading.builder import Statement, build_reading, lord_statement, period_houses, period_statement, window_statement
from ..reading.day_reading import read_day
from ..reading.layers import read_layers
from ..reading.life import BRIEF, STRONG, portrait
from ..reading.stages import ADULT, LATER, age, topic
from ..rules.finding import TRADITION
from ..rules.yogas import find_yogas, names
from .rules import decide
from .understand import Asked, understand
from .words import SUBJECTS, Subject

MOST_STEPS = 6  # no question needs more; a rule table edited into a circle stops here
STARTERS = ["When might my career move forward?", "What does my chart say about marriage?", "How is this period for me?", "What am I like?"]
WINDOW = {"career": ("Career", career_targets), "relationship": ("Relationship", relationship_targets)}


@dataclass(frozen=True)
class Step:
    why: str     # why the rule chose it
    found: str   # what came back
    rule: str


@dataclass(frozen=True)
class Reply:
    question: str
    understood: str
    title: str
    text: str
    rule: str
    steps: list[Step]
    statements: list[Statement]
    next: list[str]
    about: str               # the subject, sent back with a follow-up question
    on: date


@dataclass
class Case:
    """What is known so far. Tools add to it; the rule tables read `facts`."""
    chart: Chart
    tree: DashaTree
    born: date
    tz_offset: float
    gender: str
    on: date                 # the date judged
    asked: Asked
    subject: Subject | None
    facts: dict
    words: dict
    statements: list[Statement] = field(default_factory=list)

    @property
    def moment(self) -> datetime:
        return datetime.combine(self.on, datetime.min.time())

    @property
    def years(self) -> int:
        return age(self.born, self.on)


def _first(s: Statement) -> str:
    return f"{s.text.split('. ')[0].rstrip('.')}."


def _months(start: date, end: date) -> str:
    return f"{start:%B %Y}" if f"{start:%Y%m}" == f"{end:%Y%m}" else f"{start:%B %Y} to {end:%B %Y}"


# --- tools: each fetches one thing, stores the facts, and says in a line what it found ---------------------------------------

def read_charts(c: Case) -> str:
    day = read_day(c.chart, c.tree, c.on, c.tz_offset)
    bhava = read_layers(c.chart, c.tree, day, c.gender).bhavas[c.subject.house - 1]
    birth, varga, gochara = bhava.layers
    promise = {k: v for k, v in zip(("birth", "varga"), (birth.verdict.tone, varga.verdict.tone))}
    lean = {"supportive": "supports", "challenging": "strains", "mixed": "is mixed on", "neutral": "is mixed on"}
    code, what = varga.title.split(" ")[0], c.words["subject"]
    if lean[promise["birth"]] == lean[promise["varga"]]:
        one = {"supports": "support", "strains": "strain", "is mixed on": "are mixed on"}[lean[promise["birth"]]]
        c.words["charts"] = f"The birth chart and the {code} both {one} {what}."
    else:
        c.words["charts"] = f"The birth chart {lean[promise['birth']]} {what}, and the {code} {lean[promise['varga']]} it."
    c.words["transits"] = {"supportive": "Transits help on this date.", "challenging": "Transits are against it on this date.",
                           "mixed": "Transits do not lean on this date.", "neutral": "Transits do not lean on this date."}[gochara.verdict.tone]
    running = [p.lord for p in active_periods(c.tree, c.moment) if c.subject.house in period_houses(c.chart, p.lord)]
    c.words["running"] = (f"The running periods reach this subject through {names(list(dict.fromkeys(running)))}." if running
                          else "No running period is about this subject, so it may stay quiet.")
    c.facts |= {"promise": bhava.outcome.answer, "timing": "running" if running else "quiet"}
    for layer in (birth, varga, gochara) if c.years >= ADULT else (birth,):
        c.statements.append(next((s for s in layer.statements if s.tone == layer.verdict.tone), layer.statements[0]))
    c.statements.append(replace(bhava.outcome.timing, title=f"Running periods and the {ordinal(c.subject.house)} house"))
    return f"{c.words['charts']} {c.words['transits']}"


def find_times(c: Case) -> str:
    """Sub-periods whose lord rules or occupies the house, strong Jupiter and Saturn windows, and where the two overlap."""
    year = c.asked.ask == "year"
    start = date(c.on.year, 1, 1) if year else c.on
    end = date(c.on.year, 12, 31) if year else min(c.on + timedelta(days=round(YEARS_AHEAD * 365.25)), LAST_DAY)
    start = max(start, c.born)
    periods = [(max(a.start.date(), start), min(a.end.date(), end) if year else a.end.date(), [m, a]) for m in c.tree.periods for a in m.sub
               if a.start.date() <= end and a.end.date() > start and c.subject.house in period_houses(c.chart, a.lord)]
    windows = []
    if c.subject.window:
        title, targets = WINDOW[c.subject.window]
        windows = [(max(w.start, start), w.end, w) for w in double_transits(c.chart, targets(c.chart), start, YEARS_AHEAD if not year else 1)
                   if w.start <= end and len(w.targets) >= STRONG and w.end - w.start >= BRIEF]
        windows = [(a, min(b, end) if year else b, w) for a, b, w in windows]
    meet = [(max(a, x), min(b, y), chain, w) for a, b, chain in periods for x, y, w in windows if min(b, y) - max(a, x) >= BRIEF]
    chain = w = None
    if meet:
        a, b, chain, w = min(meet, key=lambda f: f[:2])
        timing = "both"
    elif windows:
        (a, b, w), timing = windows[0], "window"
    elif periods:
        (a, b, chain), timing = periods[0], "period"
    else:
        c.facts["timing"] = "none"
        c.words["until"] = f"{end:%B %Y}"
        return f"No period or strong window on {c.words['subject']} between {_months(start, end)}."
    c.facts["timing"] = timing
    when = f"now, until {b:%B %Y}" if a <= c.on < b and not year else _months(a, b)
    c.words |= {"when": when, "When": when[0].upper() + when[1:],
                "basis": {"both": "A period and a transit window meet", "window": "Jupiter and Saturn touch this subject together",
                          "period": "A period on this subject runs"}[timing]}
    dated = []
    if chain:
        dated.append(period_statement(c.chart, chain, age(c.born, max(a, chain[-1].start.date())), chain[-1].end.date() <= c.on))
    if w:
        dated.append(window_statement(c.tree, WINDOW[c.subject.window][0], w, w.end < c.on))
    c.statements[:0] = dated
    return f"{c.words['basis']}: {when}."


def read_verses(c: Case) -> str:
    if c.years < ADULT:  # the verses describe a whole life
        c.words["found"] = "At this age, read it as a leaning and not as a result."
        return "The verses speak of adult life, so they are left out at this age."
    verse = lord_statement(c.chart, c.subject.house)
    extra = {"career": ("career", "Fields that fit"), "marriage": ("relationships", "What sustains the bond")}.get(c.asked.subject)
    found = [verse]
    if extra:
        chapters = {x.id: x for x in build_reading(c.chart, c.tree, c.on, c.gender).chapters}
        found.append(next(s for s in chapters[extra[0]].statements if s.title == extra[1]))
    c.statements[:0] = found
    c.words["found"] = " ".join(s.text for s in found)
    return f"{verse.title}."


def _chapter(c: Case, name: str) -> list[Statement]:
    return next(x for x in build_reading(c.chart, c.tree, c.on, c.gender).chapters if x.id == name).statements


def read_character(c: Case) -> str:
    who = portrait(c.chart)
    c.statements += _chapter(c, "self")[:5]
    moon = next(s for s in c.statements if s.title.startswith("Moon in") and s.tone == "neutral")
    c.words |= {"character": who.character.rstrip("."), "found": f"{who.shadow} The Moon adds this: {moon.text[0].lower()}{moon.text[1:]}"}
    return f"{c.statements[0].title}, {moon.title}."


def read_planet(c: Case) -> str:
    s = next(s for s in _chapter(c, "planets") if s.title.startswith(c.words["Subject"]))
    c.statements.append(s)
    c.words["found"] = s.text
    return f"{s.title}."


def read_yogas(c: Case) -> str:
    c.statements += _chapter(c, "yogas")
    helpful = [s.title for s in c.statements if s.tone == "supportive"]
    n = len(c.statements)
    c.words |= {"count": f"{n} yoga{'' if n == 1 else 's'} and checks" if n else "No listed yogas",
                "found": f"The helpful ones are {names(helpful)}." if helpful else "None of them is purely helpful. A chart can be strong without any."}
    return f"{n} found."


def check_kuja(c: Case) -> str:
    found = [f for f in find_yogas(c.chart, c.gender) if f.id.startswith("kuja")]
    c.statements += [Statement(f.name, f.summary, f.tone, f.evidence, f.source, f.counter) for f in found]
    c.words |= {"headline": found[0].name if found else "No Kuja dosha",
                "found": found[0].summary if found else f"Mars is in the {ordinal(c.chart.planet('Mars').house)} house, where the rule does not apply."}
    return f"{c.words['headline']}."


def check_sade_sati(c: Case) -> str:
    until = min(c.on + timedelta(days=round(31 * 365.25)), LAST_DAY)  # Saturn takes about 29.5 years to come round
    a, b = next(((a, b) for a, b in sade_sati(c.chart, c.born, until) if b >= c.on), (None, None))
    if a is None:
        c.words |= {"headline": "Not now", "found": "No Sade Sati falls inside the dates this app covers."}
        return "None ahead."
    now = a <= c.on
    c.words |= {"headline": f"Yes, until {b:%B %Y}" if now else f"No. The next one starts in {a:%B %Y}",
                "found": "Saturn passes through the signs before, with and after the birth Moon. Tradition treats this as a slower stretch that rewards patience and "
                         "routine. It comes to everyone about every 29 years."}
    c.statements.append(Statement("Sade Sati", c.words["found"], "neutral", [f"Saturn is in the 12th, 1st or 2nd from the birth Moon, {_months(a, b)}"], TRADITION))
    return f"{_months(a, b)}."


def read_today(c: Case) -> str:
    chapter = read_day(c.chart, c.tree, c.on, c.tz_offset).chapter
    leaning = [s for s in chapter.statements if s.tone == chapter.verdict.tone] or chapter.statements
    c.statements += leaning[:3]
    c.words |= {"headline": f"{c.on.day} {c.on:%B %Y}", "found": f"{chapter.verdict.text} {' '.join(s.text for s in leaning[:2])}"}
    return chapter.verdict.text


def read_period(c: Case) -> str:
    chain = active_periods(c.tree, c.moment)[:2]
    if not chain:
        c.facts["timing"] = "none"
        return "No period covers this date."
    s = period_statement(c.chart, chain, c.years)
    c.statements.append(s)
    c.facts["timing"] = "running"
    c.words |= {"headline": f"{names([topic(h, c.years) for h in period_houses(c.chart, chain[-1].lord)]).capitalize()}, until {chain[-1].end:%B %Y}",
                "found": s.text}
    return f"{s.title}."


TOOLS = {"read_charts": read_charts, "find_times": find_times, "read_verses": read_verses, "read_character": read_character, "read_planet": read_planet,
         "read_yogas": read_yogas, "check_kuja": check_kuja, "check_sade_sati": check_sade_sati, "read_day": read_today, "read_period": read_period}


# --- the loop ----------------------------------------------------------------------------------------------------------------

def _subject(key: str, years: int) -> Subject | None:
    if key.startswith("house-"):
        n = int(key.removeprefix("house-"))
        return Subject("house", topic(n, years), "", n)
    if key.startswith("planet-"):
        return Subject("planet", key.removeprefix("planet-"), "")
    return SUBJECTS.get(key)


def _open(question: str, about: str, chart: Chart, tree: DashaTree, on: date, born: date, tz_offset: float, gender: str, name: str) -> Case:
    asked, guard = understand(question, about), ""
    last = tree.periods[-1].end.date()
    year = asked.year or (born.year + asked.age if asked.age else on.year + asked.shift if asked.ask == "year" else 0)
    if asked.ask == "year" and year != on.year:
        if year < born.year:
            guard = "before_birth"
        elif year >= min(last, LAST_DAY).year:
            guard = "too_far"
        else:
            on = max(date(year, 7, 1), born)  # the middle of the year stands for it
    elif asked.tomorrow and on < LAST_DAY:
        on += timedelta(days=1)
    years = age(born, on)
    s = _subject(asked.subject, years)
    fits = "no" if years < ADULT and s and (s.grown or s.kind == "planet") else "yes"
    facts = {"guard": asked.guard or guard, "kind": s.kind if s else "none", "fits": fits, "ask": asked.ask, "promise": "", "timing": "", "done": []}
    subject = s.name if s else ""
    words = {"name": name, "age": max(years, 0), "year": on.year, "years": YEARS_AHEAD, "born": born.year, "last": last.year, "later": LATER,
             "subject": subject, "Subject": subject[:1].upper() + subject[1:]}
    return Case(chart, tree, born, tz_offset, gender, on, asked, s, facts, words)


_HEARD = {"when": "asking when", "year": "in one year", "why": "asking why", "should": "asking for a decision", "now": "asking about now", "will": "asking whether",
          "about": "an open question"}


def _next(c: Case) -> list[str]:
    """Questions the agent can answer next. Each one is itself understood by the rules."""
    if c.facts["guard"] == "harm":
        return []  # nothing here should pull someone in danger back to a chart
    if c.facts["guard"] or not c.subject:
        return STARTERS
    also = [f"What does my chart say about {_subject(c.asked.also, c.years).name}?"] if c.asked.also else []
    if c.subject.kind != "house":
        return [*also, *[q for q in STARTERS if understand(q).subject != c.asked.subject]][:3]
    what = c.subject.name if not c.asked.subject.startswith("house-") else f"the {ordinal(c.subject.house)} house"
    offers = {"when": f"When might {what} come forward?", "about": f"What does my chart say about {what}?", "why": f"Why do you say that about {what}?"}
    if c.facts["fits"] == "no":
        offers = {"studies": "How are my studies now?", "self": "What am I like?"}
    return [*also, *[q for kind, q in offers.items() if kind != c.asked.ask]][:3]


def answer(question: str, chart: Chart, tree: DashaTree, on: date, born: date, tz_offset: float, gender: str = "", name: str = "This person",
           about: str = "") -> Reply:
    c = _open(question, about, chart, tree, on, born, tz_offset, gender, name)
    steps = []
    while (step := decide("next_step", c.facts))["do"] != "answer":
        if len(steps) == MOST_STEPS:
            raise RuntimeError("The next-step rules go in a circle")
        steps.append(Step(step["why"], TOOLS[step["do"]](c), step["rule"]))
        c.facts["done"].append(step["do"])
    steps.append(Step(step["why"], "", step["rule"]))
    chosen = decide("answer", c.facts)
    heard = f"{c.words['Subject']}, {_HEARD[c.asked.ask]}" if c.subject and c.subject.kind == "house" else c.words["Subject"]
    if c.asked.read_as:
        heard += f" (read as “{c.asked.read_as}”)"
    if c.facts["guard"]:
        heard = ""
    return Reply(question, heard, chosen["title"].format(**c.words), chosen["text"].format(**c.words), chosen["rule"], steps, c.statements,
                 _next(c), "" if c.facts["guard"] else c.asked.subject, c.on)
