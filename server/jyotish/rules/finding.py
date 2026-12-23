from dataclasses import dataclass, field
from typing import Literal

Tone = Literal["supportive", "mixed", "challenging", "neutral"]
Status = Literal["bphs", "icas", "textbook", "tradition"]


@dataclass(frozen=True)
class Source:
    ref: str
    status: Status  # bphs: checked in the scan; icas: in the class notes;
                    # textbook: a named modern book; tradition: common practice, not located


def bphs(ref: str) -> Source:
    return Source(f"BPHS {ref}", "bphs")


def rao(ref: str) -> Source:
    return Source(f"P.V.R. Narasimha Rao, Vedic Astrology: An Integrated Approach, {ref}", "textbook")


def icas(ref: str) -> Source:
    return Source(f"ICAS Predictive Astrology notes, {ref}", "icas")


ICAS = icas("yogas")
TRADITION = Source("Traditional practice; not located in the BPHS scans", "tradition")


@dataclass(frozen=True)
class Finding:
    id: str
    name: str
    category: str
    tone: Tone
    summary: str
    evidence: list[str]
    source: Source
    planets: list[str]
    counter: list[str] = field(default_factory=list)
