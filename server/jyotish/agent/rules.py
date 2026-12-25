"""Runs the two rule tables on ZEN, GoRules' open-source decision engine (MIT licence).

next_step.json chooses what to do next from the facts so far. answer.json chooses the answer. Both are plain decision tables, read from the
top, and the first row that fits wins. They open in the GoRules editor, so a rule can be changed without touching the code.
"""
import json
from functools import lru_cache
from pathlib import Path

import zen


@lru_cache(maxsize=None)
def _table(name: str) -> zen.ZenDecision:
    return zen.ZenEngine().create_decision((Path(__file__).with_name(f"{name}.json")).read_text(encoding="utf-8"))


def rows(name: str) -> list[dict]:
    graph = json.loads(Path(__file__).with_name(f"{name}.json").read_text(encoding="utf-8"))
    return next(n for n in graph["nodes"] if n["type"] == "decisionTableNode")["content"]["rules"]


def decide(name: str, facts: dict) -> dict:
    found = _table(name).evaluate(facts)["result"]  # the engine also reports how long it took, which is dropped here
    if not found:
        raise LookupError(f"No row of {name} fits {facts}")
    return found
