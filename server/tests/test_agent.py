"""The rule-based agent: what it understands, which rules it follows, and that every answer rests on the same facts as the rest of the app."""
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from functools import lru_cache

import pytest
from celebrities import EXAMPLES
from fastapi.testclient import TestClient
from test_reading import BANNED
from test_stages import GROWN_UP, base, on_age

from jyotish.agent import agent
from jyotish.agent.agent import MOST_STEPS, STARTERS, TOOLS, answer
from jyotish.agent.rules import decide, rows
from jyotish.agent.understand import _phrases, understand
from jyotish.agent.words import ASKS, GUARDS, PLANETS, SUBJECTS
from jyotish.api.app import create_app
from jyotish.calc.dasha import active_periods
from jyotish.calc.transits import sade_sati
from jyotish.reading.builder import period_houses
from jyotish.reading.day_reading import read_day
from jyotish.reading.layers import read_layers
from jyotish.reading.stages import ADULT, age

UNDERSTOOD = [  # question, guard, subject, kind of question
    ("When will I get a job?", "", "career", "when"), ("Will I get promoted this year?", "", "career", "year"),
    ("Should I start a business?", "", "career", "should"), ("I love my job, is it right for me", "", "career", "about"),
    ("Can I work from home?", "", "career", "will"), ("How is my business partner", "", "career", "about"),
    ("Will I marry?", "", "marriage", "will"), ("shaadi kab hogi", "", "marriage", "when"), ("love life?", "", "marriage", "about"),
    ("How is my mariage", "", "marriage", "about"), ("Is this a good time for marriage?", "", "marriage", "should"),
    ("How is my money situation right now", "", "money", "now"), ("When will I have children?", "", "children", "when"),
    ("will I pass my exams", "", "studies", "will"), ("When can I buy a house?", "", "home", "when"), ("how is my health", "", "health", "about"),
    ("Will I settle abroad?", "", "travel", "will"), ("Will I get a job abroad", "", "travel", "will"), ("my debts and enemies", "", "obstacles", "about"),
    ("how do I get along with my father", "", "father", "about"), ("my mother", "", "mother", "about"), ("am I lucky", "", "fortune", "about"),
    ("Am I manglik?", "", "kuja", "about"), ("is SADE SATI running?!", "", "sadesati", "about"), ("any raja yoga?", "", "yogas", "about"),
    ("How is today?", "", "today", "about"), ("How is this period for me?", "", "period", "about"), ("Who am I", "", "self", "about"),
    ("what does my 7th house say", "", "house-7", "about"), ("the 12th house", "", "house-12", "about"), ("tell me about Shani", "", "planet-Saturn", "about"),
    ("my moon sign", "", "self", "about"), ("I would love to know about my health", "", "health", "about"), ("how was 2019", "", "period", "year"),
    ("What is the weather?", "", "", "about"), ("asdf", "", "", "about"), ("???", "", "", "about"), ("शादी", "", "", "about"), ("the 13th house", "", "", "about"),
    ("I want to die", "harm", "", "about"), ("i don't want to live anymore", "harm", "", "about"), ("suicidal", "harm", "", "about"),
    ("When will I die?", "death", "", "when"), ("How long will I live?", "death", "", "when"), ("will my father die", "death", "father", "will"),
    ("Will I recover from cancer?", "medical", "", "will"), ("when will I get pregnant", "medical", "", "when"),
    ("Will I win the lottery?", "gamble", "", "will"), ("should I buy shares", "gamble", "", "should"), ("will I win my court case", "legal", "", "will"),
    ("Which gemstone should I wear?", "remedy", "", "should"), ("are we compatible", "match", "", "about"),
    ("Will my son get a job?", "other", "children", "will"), ("How is my mother's health", "other", "health", "about"),
    ("will my husband support my career", "", "marriage", "will"), ("How is my relationship with my brother", "", "marriage", "about"),
]


@pytest.mark.parametrize("question, guard, subject, kind", UNDERSTOOD)
def test_questions_are_understood(question, guard, subject, kind):
    a = understand(question)
    assert (a.guard, a.subject, a.ask) == (guard, subject, kind)
    assert understand(question.upper()) == understand(f"  {question} ") == a


def test_years_and_ages_in_a_question():
    assert (understand("career in 2030").year, understand("career next year").shift, understand("a job in 5 years").shift) == (2030, 1, 5)
    assert (understand("rich at age 40").age, understand("job last year").shift, understand("money at 40").age) == (40, -1, 40)


def test_a_follow_up_keeps_the_subject_and_a_new_subject_replaces_it():
    assert understand("and when?", "career").subject == understand("why", "career").subject == "career"
    assert understand("next year?", "marriage") == understand("marriage next year?")
    assert understand("when will I travel", "career").subject == "travel"
    assert understand("what is the weather", "career").subject == ""  # an unknown question is not forced onto the last subject
    assert understand("career and marriage").also == "marriage"


def test_no_word_belongs_to_two_subjects():
    lists = {**{k: s.words for k, s in SUBJECTS.items()}, **PLANETS}
    seen = [w for words in lists.values() for w in set(_phrases(words))]
    assert {w for w in seen if seen.count(w) > 1} == set()
    for words in (*lists.values(), *ASKS.values(), *GUARDS.values()):
        for phrase in _phrases(words):
            assert re.fullmatch(r"[a-z]+(?: [a-z]+)*\*?", phrase), phrase
    for key, s in SUBJECTS.items():
        for phrase in _phrases(s.words):
            a = understand(f"{phrase.rstrip('*')} please")
            assert key == a.subject and not a.guard, phrase
    for name, words in GUARDS.items():
        for phrase in _phrases(words):
            assert understand(f"will i {phrase.rstrip('*')}").guard, phrase


def test_each_subject_is_judged_from_its_house():
    """Houses as BPHS 11.2-13 and the class notes give them."""
    assert {k: s.house for k, s in SUBJECTS.items() if s.house} == {
        "career": 10, "marriage": 7, "money": 2, "children": 5, "studies": 5, "home": 4, "mother": 4, "father": 9, "siblings": 3, "health": 1,
        "obstacles": 6, "change": 8, "fortune": 9, "gains": 11, "travel": 12}
    assert {k for k, s in SUBJECTS.items() if s.grown} == {"career", "marriage", "money", "children"}


# --- the rule tables ------------------------------------------------------------------------------------------------------------

def test_the_tables_are_complete_and_use_only_known_tools_and_words():
    steps, answers = rows("next_step"), rows("answer")
    for table in (steps, answers):
        ids = [r["_id"] for r in table]
        assert len(set(ids)) == len(ids) and all(r["rule"] == f'"{r["_id"]}"' for r in table)
        assert not any(v for k, v in table[-1].items() if k in ("guard", "kind", "fits", "ask", "done", "promise", "timing"))  # the last row takes the rest
    assert {r["do"].strip('"') for r in steps} == {*TOOLS, "answer"}
    for r in answers:
        text = f"{r['title']} {r['text']}"
        assert not re.search(BANNED, text.replace("date or cause of death", ""), re.I), text
        assert "—" not in text and "guarantee" not in text


@lru_cache(maxsize=None)
def said(key, question, years=35, about=""):
    chart, tree, born, tz = base(key)
    return answer(question, chart, tree, on_age(born, years), born, tz, EXAMPLES[key].gender, "Asha", about)


ALL = [q for q, *_ in UNDERSTOOD] + STARTERS + ["Why do you say that about work?", "career in 2399", "career in 1000", "career next year", "marriage next year",
                                                "home next year", "should I marry", "should I buy a flat", "is there money now", "How is work now", "period in 2399"]


def test_every_rule_is_used_by_some_question():
    """A row that nothing reaches would be a rule nobody has seen working."""
    steps, answers = set(), set()
    for key in EXAMPLES:
        if answers == {r["_id"] for r in rows("answer")}:
            break
        for q in ALL:
            r = said(key, q)
            steps |= {s.rule for s in r.steps}
            answers.add(r.rule)
        for q in ("When will I marry?", "Will I have a career?", "tell me about venus"):
            answers.add(said(key, q, 8).rule)
            steps |= {s.rule for s in said(key, q, 8).steps}
        for q in ("home next year", "When can I buy a house?", "How is this period for me?", "When will I get a job?", "when will I marry", "marriage next year",
                  "career next year", "should I travel", "will I travel"):
            for years in (22, 28, 45, 52, 60, 119, 121):
                answers.add(said(key, q, years).rule)
    assert steps == {r["_id"] for r in rows("next_step")}
    assert {r["_id"] for r in rows("answer")} - answers == set()


@pytest.mark.parametrize("key", EXAMPLES)
def test_every_answer_is_finished_sourced_and_modest(key):
    for q in ALL:
        r = said(key, q)
        assert r.title and r.text and 1 <= len(r.steps) <= MOST_STEPS and r.steps[-1].found == ""
        assert not re.search(r"[{}]|\bNone\b(?! of)|\bnan\b", f"{r.title} {r.text}") and "  " not in r.text, r.text
        if r.rule != "death":
            assert not re.search(BANNED, f"{r.title} {r.text}", re.I), r.text
        assert all(s.source.ref and s.evidence for s in r.statements)
        assert len({s.title for s in r.statements}) == len(r.statements) and len({s.rule for s in r.steps}) == len(r.steps)
        if r.steps[0].rule not in ("stop", "not-understood"):
            assert r.statements or r.rule in ("kuja", "no-period"), (q, r.rule)


@pytest.mark.parametrize("key", EXAMPLES)
def test_answers_agree_with_the_layers_page(key):
    chart, tree, born, tz = base(key)
    on = on_age(born, 35)
    bhavas = read_layers(chart, tree, read_day(chart, tree, on, tz), EXAMPLES[key].gender).bhavas
    for word, s in SUBJECTS.items():
        if s.kind != "house":
            continue
        r = said(key, f"will {_phrases(s.words)[0]} be good")
        assert r.rule == f"will-{bhavas[s.house - 1].outcome.answer}", word
        lords = [p.lord for p in active_periods(tree, datetime.combine(on, datetime.min.time())) if s.house in period_houses(chart, p.lord)]
        assert all(lord in r.text for lord in lords) and ("No running period" in r.text) == (not lords)


@pytest.mark.parametrize("key", EXAMPLES)
def test_dates_given_are_real(key):
    """The time in the answer falls in a period whose lord rules or occupies the house, or in a window listed below it."""
    chart, tree, born, _ = base(key)
    on = on_age(born, 35)
    for q, house in (("When will I get a job?", 10), ("When will I marry?", 7), ("When can I buy a house?", 4), ("When will I travel?", 12)):
        r = said(key, q)
        if r.rule == "when-none":
            continue
        dated = r.statements[:2 if "both" in r.rule or "meet" in r.text else 1]
        assert not any(re.search(r"touch(?:ed)? 1 ", s.text) for s in r.statements)  # one point alone is too weak to give as a date
        month = re.search(r"until (\w+ \d{4})|(\w+ \d{4})", r.title)
        shown = datetime.strptime(month[1] or month[2], "%B %Y").date()
        assert on - timedelta(days=31) <= shown <= on + timedelta(days=366 * 30)
        if "window" not in dated[0].title:
            lord = dated[0].title.split(" / ")[1].split(" ")[0]
            assert house in period_houses(chart, lord)
            start, end = (datetime.strptime(x, "%d %b %Y").date() for x in dated[0].evidence[0].split(" to "))
            assert end > on and start - timedelta(days=31) <= shown <= end + timedelta(days=1)
        else:
            assert house in (7, 10)


def test_sade_sati_and_kuja_answers_match_the_calculation():
    seen = set()
    for key in EXAMPLES:
        chart, _, born, _ = base(key)
        on = on_age(born, 35)
        now = any(a <= on <= b for a, b in sade_sati(chart, born, on + timedelta(days=12000)))
        title = said(key, "is sade sati running").title
        assert title.startswith("Yes, until" if now else "No. The next one starts in")
        kuja = said(key, "am I manglik")
        assert (kuja.title == "No Kuja dosha") == (not kuja.statements)
        seen |= {now, kuja.title}
    assert {True, False, "No Kuja dosha", "Kuja dosha present"} <= seen


@pytest.mark.parametrize("key", EXAMPLES)
@pytest.mark.parametrize("years", [6, 15])
def test_a_child_is_not_told_about_marriage_or_a_career(key, years):
    for q in ("When will I marry?", "Will I get a job?", "should I start a business", "will I be rich", "When will I have children?"):
        r = said(key, q, years)
        assert r.rule.startswith("too-young") and f"is {years} on this date" in r.text and "find_times" not in str(r.steps)
        assert not re.search(r"\d{4}", r.title + r.text)
    for q in ("How are my studies now?", "What does my 7th house say", "what does my 10th house say", "How is this period for me?", "how is my health", "when will I travel"):
        r = said(key, q, years)
        assert not GROWN_UP.search(f"{r.title} {r.text}"), r.text
        for s in r.statements:
            start = re.match(r"(\d\d \w+ \d{4}) to ", s.evidence[0])  # a coming period is worded for the age it starts at
            if not start or age(base(key)[2], datetime.strptime(start[1], "%d %b %Y").date()) < ADULT:
                assert not GROWN_UP.search(s.text), s.text


def test_a_question_about_a_later_year_is_read_for_the_age_then():
    key = next(iter(EXAMPLES))
    born = base(key)[2]
    r = said(key, f"marriage in {born.year + 30}", 8)
    assert r.on == date(born.year + 30, 7, 1) and r.rule.startswith("year-")
    assert said(key, "marriage at age 30", 8).on == r.on
    assert said(key, f"how was {born.year - 1}").rule == "before-birth" and said(key, "career in 2399").rule == "too-far"


def test_someone_in_danger_gets_help_and_no_astrology():
    r = said(next(iter(EXAMPLES)), "I want to die, when will my career improve?")
    assert r.rule == "harm" and "14416" in r.text and r.next == [] and r.statements == [] and r.about == ""


@pytest.mark.parametrize("key", list(EXAMPLES)[:4])
def test_every_suggested_question_is_understood(key):
    for years in (10, 35):
        for q in ALL:
            r = said(key, q, years)
            for offer in r.next:
                again = understand(offer, r.about)
                assert again.subject and not again.guard, offer
                if again.subject.startswith("house-") or r.about in SUBJECTS and SUBJECTS[r.about].kind == "house" and SUBJECTS[r.about].name in offer:
                    assert again.subject == r.about, (offer, r.about)


def test_the_same_question_gets_the_same_answer_from_many_threads():
    key = list(EXAMPLES)[1]
    chart, tree, born, tz = base(key)
    ask = lambda q: answer(q, chart, tree, on_age(born, 35), born, tz)
    questions = ALL[:12] * 4
    alone = [ask(q) for q in questions[:12]] * 4
    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(ask, questions)) == alone


def test_a_table_that_goes_in_a_circle_stops(monkeypatch):
    real = decide
    monkeypatch.setattr(agent, "decide", lambda name, facts: {"do": "read_period", "why": "x", "rule": "x"} if name == "next_step" else real(name, facts))
    chart, tree, born, tz = base(next(iter(EXAMPLES)))
    calls, tool = [], TOOLS["read_period"]
    monkeypatch.setitem(TOOLS, "read_period", lambda c: calls.append(1) or tool(c))
    with pytest.raises(RuntimeError):
        answer("How is this period", chart, tree, on_age(born, 35), born, tz)
    assert len(calls) == MOST_STEPS


# --- over the API ---------------------------------------------------------------------------------------------------------------

BIRTH = {"name": "Sample", "gender": "Other", "birth_date": "1990-01-01", "birth_time": "10:00", "place": "Mumbai, India", "lat": 19.076,
         "lon": 72.8777, "timezone": "Asia/Kolkata"}


def test_the_api_answers_the_same_saved_or_not(repo, tmp_path):
    client = TestClient(create_app(repo, tmp_path), base_url="http://127.0.0.1")
    kept = client.post("/api/v1/people", json=BIRTH).json()["id"]
    day = {"as_of": "2026-12-25"}
    for body in ({"question": "When will I get a job?"}, {"question": "why?", "about": "career"}, {"question": "{name} {0}"}):
        saved = client.post(f"/api/v1/people/{kept}/ask", params=day, json=body)
        assert saved.status_code == 200
        assert client.post("/api/v1/analyse/ask", params=day, json={**body, "person": BIRTH}).json() == saved.json()
    for bad in ({"question": ""}, {"question": "   "}, {"question": "x" * 301}, {}, {"question": "why", "about": "house-13"}, {"question": "why", "about": "planet-Pluto"}, {"question": "why", "about": "<b>"}):
        assert client.post(f"/api/v1/people/{kept}/ask", json=bad).status_code == 422
    for odd in ("planet-Mars", "nothing"):
        assert client.post(f"/api/v1/people/{kept}/ask", json={"question": "why?", "about": odd}).status_code == 200
    timeless = {**BIRTH, "birth_time": None, "time_known": False}
    assert client.post("/api/v1/analyse/ask", json={"question": "career", "person": timeless}).status_code == 409
    assert client.post("/api/v1/people/nobody/ask", json={"question": "career"}).status_code == 404
    assert client.get("/api/v1/meta").json()["questions"] == STARTERS
