"""The reading arranged around a life: a short summary, periods so far, dates ahead, one picture and common questions.

Nothing new is claimed here. Periods, windows and verdicts come from builder.py; this module orders them by age and date.
"""
from dataclasses import dataclass, field, replace
from datetime import date, datetime, timedelta

from ..calc.chart import Chart
from ..calc.dasha import DashaTree, Period, active_periods
from ..calc.sensitivity import Sensitivity
from ..calc.transits import Window, career_targets, double_transits, relationship_targets, sade_sati
from ..constants import SIGNS, SIGNS_EN, YEARS_AHEAD
from ..rules.finding import TRADITION, Tone
from ..rules.yogas import names
from .builder import Reading, Statement, lord_statement, period_houses, period_statement, window_statement
from .stages import ADULT, LATER, TEEN, age, house_words, topic
from .vocabulary import LAGNA

STRONG = 2  # points that Jupiter and Saturn must touch together
BRIEF = timedelta(days=30)  # shorter windows are listed, but not picked out in the summary or the questions
AREAS = {"self": (1,), "career": (6, 10), "money": (2, 11), "relationships": (7,), "home": (4,), "far": (9, 12)}
_STAGES = ((5, "Earliest years"), (TEEN, "Childhood"), (ADULT, "Teens"), (25, "Early adulthood"), (30, "Late twenties"))
_TENS = {3: "Thirties", 4: "Forties", 5: "Fifties", 6: "Sixties", 7: "Seventies", 8: "Eighties", 9: "Nineties"}


@dataclass(frozen=True)
class Entry:
    start: date
    end: date
    age_from: int
    age_to: int
    stage: str
    kind: str              # "period", "window" or "saturn"
    title: str             # in plain words; the statement keeps the technical title
    areas: list[str]
    statement: Statement
    running: bool = False
    moments: list["Entry"] = field(default_factory=list)


@dataclass(frozen=True)
class Line:
    label: str
    text: str
    tone: Tone
    to: str                # page and chapter that say more


@dataclass(frozen=True)
class Span:
    start: date
    end: date
    label: str


@dataclass(frozen=True)
class Row:
    id: str
    label: str
    spans: list[Span]


@dataclass(frozen=True)
class Rising:
    when: str              # "given", "earlier" or "later"
    seconds: int
    sign: str
    english: str
    text: str


@dataclass(frozen=True)
class Portrait:
    character: str
    shadow: str            # its weak side


@dataclass(frozen=True)
class Life:
    as_of: date
    born: date
    summary: list[Line]
    past: list[Entry]
    ahead: list[Entry]
    picture: list[Row]
    questions: list[Statement]


def stage(years: int) -> str:
    return next((name for limit, name in _STAGES if years < limit), _TENS.get(years // 10, "Later years"))


def _sentences(s: Statement) -> list[str]:
    return [f"{part.rstrip('.')}." for part in s.text.split(". ")]


def _title(houses: list[int], years: int) -> str:
    text = names([topic(h, years) for h in houses]) if len(houses) > 1 else house_words(houses[0], years)[0]
    return text[0].upper() + text[1:]


def _areas(houses: list[int], years: int) -> list[str]:
    grown = () if years >= ADULT else ("career", "money", "relationships")
    return [area for area, own in AREAS.items() if set(own) & set(houses) and area not in grown]


def _entry(born: date, start: date, end: date, kind: str, title: str, areas: list[str], statement: Statement, **more) -> Entry:
    years = age(born, start)
    return Entry(start, end, years, age(born, end), stage(years), kind, title, areas, statement, **more)


def _period(chart: Chart, born: date, chain: list[Period], on: date) -> Entry:
    start, end = chain[-1].start.date(), chain[-1].end.date()
    over, houses = end <= on, period_houses(chart, chain[-1].lord)
    running = start <= on < end
    years = age(born, on if running else start)  # Kala: the words fit the age then, or the age now while it runs
    s = period_statement(chart, chain, years, over)
    title, covers, _ = house_words(chart.planet(chain[-1].lord).house, years)
    s = replace(s, text=f"{s.text} The strongest theme {'was' if over else 'is'} {title.lower()}: {covers}.")
    return _entry(born, start, end, "period", _title(houses, years), _areas(houses, years), s, running=running)


def _window(tree: DashaTree, born: date, title: str, w: Window, on: date) -> Entry:
    over, subject = w.end < on, {"Career": "Career", "Relationship": "Relationships"}[title]
    s = window_statement(tree, title, w, over)
    s = replace(s, text=_sentences(s)[0])  # the page says once that windows are tendencies
    return _entry(born, w.start, w.end, "window", f"{subject} {'came' if over else 'may come'} forward",
                  ["career" if title == "Career" else "relationships"], s, running=w.start <= on <= w.end)


def _saturn(chart: Chart, born: date, start: date, end: date, on: date) -> Entry:
    moon = chart.planet("Moon")
    return _entry(born, start, end, "saturn", "A slower stretch of about seven years", ["self"], Statement(
        "Sade Sati", "Saturn passes through the signs before, with and after the birth Moon. Tradition treats this as a slower, "
        "weightier stretch that rewards patience and routine. It comes to everyone about every 29 years.", "neutral",
        [f"Birth Moon in {SIGNS[moon.sign]}", f"Saturn is in the 12th, 1st or 2nd from it, {start:%b %Y} to {end:%b %Y}, "
         "with short breaks when it moves backwards"], TRADITION), running=start <= on <= end)


def portrait(chart: Chart) -> Portrait:
    character, shadow = LAGNA[chart.lagna.sign].split(". ", 1)
    return Portrait(f"{character}.", shadow)


def rising_choices(chart: Chart, found: Sensitivity) -> list[Rising]:
    """The rising signs a slightly wrong birth time could give, so the reader can compare the descriptions."""
    nearby = [c for c in found.changes if c.what == "Lagna"]
    if not nearby:
        return []

    def choice(when: str, seconds: int, sign: int) -> Rising:
        return Rising(when, seconds, SIGNS[sign], SIGNS_EN[sign], LAGNA[sign])
    return [choice("given", 0, chart.lagna.sign), *[choice(c.direction, c.seconds, SIGNS.index(c.after)) for c in nearby]]


def _summary(chart: Chart, reading: Reading, periods: list[Entry], windows: list[Entry], years: int) -> list[Line]:
    out = []
    now = next((i for i, e in enumerate(periods) if e.running), None)
    if now is not None:
        for step, label, to in ((-1, "Lately", "past"), (0, "Right now", "ahead"), (1, "Coming up", "ahead")):
            if 0 <= now + step < len(periods):
                e = periods[now + step]
                when = {-1: f"Until {e.end:%B %Y}", 0: f"Now, until {e.end:%B %Y}", 1: f"From {e.start:%B %Y}"}[step]
                out.append(Line(label, f"{when}: {e.title[0].lower()}{e.title[1:]}. {_sentences(e.statement)[1]}",
                                e.statement.tone, to))
    chapters = {c.id: c for c in reading.chapters}
    partner = next(s for s in chapters["relationships"].statements if s.title.endswith("as Darakaraka"))
    for label, s, chapter in (("Work", lord_statement(chart, 10), "career"), ("Money", lord_statement(chart, 2), "wealth"),
                              ("Relationships", partner, "relationships")):
        out.append(Line(label, s.text if years >= ADULT else f"{LATER} {s.text}", chapters[chapter].verdict.tone, f"reading#{chapter}"))
    w = next((w for w in windows if w.end - w.start >= BRIEF), None)
    if w:
        out.append(Line("Next window", f"{w.start:%B %Y} to {w.end:%B %Y}: {w.title[0].lower()}{w.title[1:]}. "
                        "It is a tendency, not a promise.", "neutral", "ahead"))
    return out


def _questions(chart: Chart, reading: Reading, periods: list[Entry], windows: list[Entry], saturn: list[Entry],
               years: int) -> list[Statement]:
    chapters = {c.id: {s.title: s for s in c.statements} for c in reading.chapters}

    def find(chapter: str, part: str) -> Statement:
        return next(s for title, s in chapters[chapter].items() if part in title)

    def ask(question: str, s: Statement, text: str) -> Statement:
        return Statement(question, text, s.tone, s.evidence, s.source, s.counter)

    def as_it_is(question: str, chapter: str, part: str) -> Statement:
        s = find(chapter, part)
        return ask(question, s, s.text)

    houses = [c for c in reading.chapters if c.id.startswith("house-")]
    ranked = sorted(houses, key=lambda c: c.verdict.strains - c.verdict.supports)
    out = [ask("What should I watch in myself?", find("self", " rising"), portrait(chart).shadow),
           as_it_is("How do I handle stress?", "self", "Condition of the mind")]
    for question, chapter, tone in (("What comes most easily to me?", ranked[0], "supportive"),
                                    ("Where do I need more patience?", ranked[-1], "challenging")):
        about = topic(int(chapter.id.removeprefix("house-")), years)
        reason = next((s for s in chapter.statements if s.tone == tone), chapter.statements[0])
        out.append(ask(question, reason, f"{about[0].upper()}{about[1:]}, by the balance of points in this chart. {reason.text}"))
    grown = [as_it_is("What kind of work suits me?", "career", "Fields that fit"),
             as_it_is("What keeps a relationship going?", "relationships", "What sustains the bond")]
    out += grown if years >= ADULT else [replace(q, text=f"{LATER} {q.text}") for q in grown]
    for question, area in (("When might work move forward?", "career"), ("When might relationships come forward?", "relationships")):
        found = next((w for w in windows if w.areas == [area] and w.end - w.start >= BRIEF), None)
        if found:
            out.append(ask(question, found.statement, f"{found.start:%B %Y} to {found.end:%B %Y} is the next strong window. "
                                                      f"{found.statement.text} It is a tendency, not a promise."))
    now = next((e for e in periods if e.running), None)
    if now:
        slow = next((s for s in saturn if s.running), None)
        extra = f" Sade Sati is also running, until {slow.end:%B %Y}." if slow else ""
        out.append(ask("Am I in a hard phase?", now.statement, {
            "supportive": "Not by this chart. The running period is a comparatively helpful one.",
            "mixed": "Partly. The running period brings progress and friction together.",
            "challenging": "It is a demanding one, which asks for patience and good support."}[now.statement.tone]
            + f" It lasts until {now.end:%B %Y}.{extra}"))
    return out


def build_life(chart: Chart, tree: DashaTree, reading: Reading, born: date) -> Life:
    on = reading.as_of
    years = age(born, on)
    last = min(on + timedelta(days=round(YEARS_AHEAD * 365.25)), tree.periods[-1].end.date())
    chains = [[m, a] for m in tree.periods for a in m.sub]
    periods = [_period(chart, born, c, on) for c in chains if c[1].start.date() <= last]
    inside = bool(active_periods(tree, datetime.combine(on, datetime.min.time())))

    windows, slow = [], []
    if last > born:
        span = (last - born).days / 365.25
        for title, targets in (("Relationship", relationship_targets(chart)), ("Career", career_targets(chart))):
            windows += [(title, w) for w in double_transits(chart, targets, born, span)
                        if len(w.targets) >= STRONG and age(born, w.start) >= ADULT]
        slow = [_saturn(chart, born, a, b, on) for a, b in sade_sati(chart, born, last)]
    windows.sort(key=lambda pair: (pair[1].start, pair[0]))
    entries = [_window(tree, born, t, w, on) for t, w in windows]
    done = [e for e in entries if e.end < on]
    coming = [e for e in entries if e.end >= on] if inside else []

    past = [replace(e, moments=[m for m in done if e.start <= m.start < e.end])
            for e in periods if e.start <= on]
    ahead = sorted([*[e for e in periods if e.start > on or e.running], *coming, *[s for s in slow if s.end >= on]]
                   if inside else [], key=lambda e: (e.start, e.kind))

    def spans(title: str) -> list[Span]:
        return [Span(w.start, w.end, f"{len(w.targets)} points touched") for t, w in windows if t == title]
    picture = [
        Row("major", "Major periods", [Span(m.start.date(), min(m.end.date(), last), m.lord)
                                       for m in tree.periods if m.start.date() < last]),
        Row("saturn", "Sade Sati", [Span(s.start, min(s.end, last), "Sade Sati") for s in slow]),
        Row("career", "Career windows", spans("Career")),
        Row("relationships", "Relationship windows", spans("Relationship"))] if last > born else []
    return Life(on, born, _summary(chart, reading, periods, coming, years), past, ahead, picture,
                _questions(chart, reading, periods, coming, slow, years))
