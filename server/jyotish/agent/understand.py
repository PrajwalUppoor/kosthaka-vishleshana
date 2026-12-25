"""Reads a typed question with fixed word lists. The same words always give the same reading, and an unknown question stays unknown."""
import re
from dataclasses import dataclass
from difflib import get_close_matches
from functools import lru_cache

from .words import ASKS, FILLER, GUARDS, PLANETS, RELATIVES, SUBJECTS

NEAR = .86  # how alike a misspelt word must be


@dataclass(frozen=True)
class Asked:
    guard: str = ""
    subject: str = ""         # a key of SUBJECTS, "house-7" or "planet-Mars"
    ask: str = "about"
    year: int = 0             # a year in the question, or 0
    shift: int = 0            # "next year" is 1, "in 5 years" is 5
    age: int = 0              # "at age 40" is 40
    tomorrow: bool = False
    also: str = ""            # a second subject, offered as the next question
    read_as: str = ""         # the listed word a misspelt one was taken for


def _phrases(text: str) -> list[str]:
    words, *phrases = text.split("|")
    return [*words.split(), *phrases]


@lru_cache(maxsize=None)
def _pattern(text: str) -> re.Pattern:
    phrases = sorted(set(_phrases(text)), key=lambda p: (-len(p), p))
    return re.compile(r"\b(?:" + "|".join(re.escape(p[:-1]) + r"\w*" if p.endswith("*") else re.escape(p) + r"\b" for p in phrases) + ")")


def plain(question: str) -> str:
    return " ".join(re.sub(r"[^\w\s]|_", " ", re.sub(r"['’`]", "", question.lower())).split())


def _corrected(text: str) -> tuple[str, str]:
    """Replaces the first long word that is one slip away from a listed word."""
    known = sorted({p for s in (*GUARDS.values(), *(x.words for x in SUBJECTS.values())) for p in _phrases(s) if " " not in p and "*" not in p
                    if len(p) >= 6})
    for word in text.split():
        if len(word) >= 6 and (near := get_close_matches(word, known, 1, NEAR)):
            return text.replace(word, near[0], 1), near[0]
    return text, ""


def _subjects(text: str) -> list[str]:
    """Subjects in the order they are named. Where two overlap, the longer phrase wins."""
    found = [(m.start(), m.end(), key) for key, s in SUBJECTS.items() for m in _pattern(s.words).finditer(text)]
    found += [(m.start(), m.end(), f"planet-{name}") for name, words in PLANETS.items() for m in _pattern(words).finditer(text)]
    found += [(m.start(), m.end(), f"house-{m[1]}" if 1 <= int(m[1]) <= 12 else "")  # a "13th house" is no subject, and not a home either
              for m in re.finditer(r"\b(\d{1,3})(?:st|nd|rd|th) (?:house|bhava|lord)\b", text)]
    kept: list[tuple[int, int, str]] = []
    for start, end, key in sorted(found, key=lambda f: (f[0] - f[1], f[0])):
        if all(end <= a or start >= b for a, b, _ in kept):
            kept.append((start, end, key))
    keys = list(dict.fromkeys(key for *_, key in sorted(kept) if key))
    # "is this a good time for marriage" is about marriage: a time or a day is the subject only when nothing else is
    return [k for k in keys if k not in ("period", "today")] + [k for k in keys if k in ("period", "today")]


def _about_someone_else(text: str) -> bool:
    """ "Will my son get a job" needs the son's chart. "Will I get on with my father" and "my wife" alone do not."""
    m = re.search(r"\bmy (?:" + "|".join(RELATIVES.split()) + r")s?\b(.*)", text)
    if not m or re.search(r"\b(?:i|me|myself|with my|between)\b", text[:m.start() + 3]) or re.search(r"\b(?:i|me|my|myself)\b", m[1]):
        return False
    return bool(_subjects(m[1]))


def _guard(text: str) -> str:
    return next((name for name, words in GUARDS.items() if _pattern(words).search(text)), "")


def understand(question: str, about: str = "") -> Asked:
    """`about` is the subject of the question before, used when this one names none ("and when?")."""
    text, read_as = plain(question), ""
    if not _guard(text):
        text = " ".join(_pattern(FILLER).sub(" ", text).split())
    if not _guard(text) and not _subjects(text):
        text, read_as = _corrected(text)
    year = re.search(r"\b([12]\d\d\d)\b", text)
    later, old = re.search(r"\b(?:in|after) (\d{1,2}) years?\b", text), re.search(r"\b(?:at|at age|age|aged|turn) (\d{1,2})\b", text)
    shift = 1 if "next year" in text else -1 if "last year" in text else int(later[1]) if later else 0
    timed = bool(year or shift or old or "this year" in text)
    ask = next((name for name, words in ASKS.items() if _pattern(words).search(text)), "about")
    ask = "year" if timed and ask != "why" else ask
    subjects = _subjects(text)
    if not subjects and about and (timed or ask != "about" or len(text.split()) <= 3 and re.search(r"\b(?:and|more|then|ok)\b", text)):
        subjects = [about]
    if not subjects and timed:
        subjects = ["period"]
    guard = _guard(text) or ("other" if _about_someone_else(text) else "")
    return Asked(guard, *(subjects[:1] or [""]), ask, int(year[1]) if year else 0, shift, int(old[1]) if old else 0, "tomorrow" in text,
                 subjects[1] if len(subjects) > 1 and subjects[1] not in ("period", "today") else "", read_as)
