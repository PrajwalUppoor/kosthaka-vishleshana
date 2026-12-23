"""Divisional charts: the sixteen of BPHS ch. 6, plus D5, D6, D8 and D11.

The purposes of the sixteen are those taught in the ICAS mathematical notes. BPHS does not have the other four. Their
rules and purposes follow P.V.R. Narasimha Rao, "Vedic Astrology: An Integrated Approach", sections 6.2 and 6.3.
Other authors divide D8 and D11 differently.
"""
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Division:
    name: str
    parts: int
    purpose: str
    first: Callable[[int], int] | None  # birth sign -> sign of its first part; None where varga_sign has its own rule
    step: int = 1                # signs from one part to the next
    in_bphs: bool = True


def _same(sign: int) -> int:
    return sign


def _by_parity(odd: int, even: int) -> Callable[[int], int]:
    """Fixed starting signs. Index 0 is Mesha, the first odd sign."""
    return lambda sign: (odd, even)[sign % 2]


def _by_mode(movable: int, fixed: int, dual: int) -> Callable[[int], int]:
    return lambda sign: (movable, fixed, dual)[sign % 3]


VARGAS = {
    "D1": Division("Rasi", 1, "All areas of life", _same),
    "D2": Division("Hora", 2, "Wealth and prosperity", None),
    "D3": Division("Drekkana", 3, "Siblings and health", _same, 4),
    "D4": Division("Chaturthamsa", 4, "Finance and property", _same, 3),
    "D5": Division("Panchamsa", 5, "Fame, authority and power", None, in_bphs=False),
    "D6": Division("Shashthamsa", 6, "Health", _by_parity(0, 6), in_bphs=False),
    "D7": Division("Saptamsa", 7, "Children", lambda s: s + 6 * (s % 2)),
    "D8": Division("Ashtamsa", 8, "Sudden troubles and disputes", _by_mode(0, 8, 4), in_bphs=False),
    "D9": Division("Navamsa", 9, "Marriage and the strength of planets", lambda s: s + (0, 8, 4)[s % 3]),
    "D10": Division("Dasamsa", 10, "Profession and honour", lambda s: s + 8 * (s % 2)),
    "D11": Division("Rudramsa", 11, "Upheaval and loss", lambda s: -s, in_bphs=False),
    "D12": Division("Dwadasamsa", 12, "Parents", _same),
    "D16": Division("Shodasamsa", 16, "Vehicles and general happiness", _by_mode(0, 4, 8)),
    "D20": Division("Vimsamsa", 20, "Spiritual and religious life", _by_mode(0, 8, 4)),
    "D24": Division("Chaturvimsamsa", 24, "Education", _by_parity(4, 3)),
    "D27": Division("Saptavimsamsa", 27, "Strengths and weaknesses", lambda s: s % 4 * 3),
    "D30": Division("Trimsamsa", 30, "Difficulties", None),
    "D40": Division("Khavedamsa", 40, "Auspicious indications", _by_parity(0, 6)),
    "D45": Division("Akshavedamsa", 45, "Character and conduct", _by_mode(0, 4, 8)),
    "D60": Division("Shashtiamsa", 60, "All areas of life", _same),
}

# (end degree, sign) for odd and even signs. The Sun and Moon rule no trimsamsa, so Karka and Simha never appear.
_TRIMSAMSA = (((5, 0), (10, 10), (18, 8), (25, 2), (30, 6)),
              ((5, 1), (12, 5), (20, 11), (25, 9), (30, 7)))

_PANCHAMSA = ((0, 10, 8, 2, 6), (1, 5, 11, 9, 7))  # signs of the five parts, for odd and even signs


def varga_sign(code: str, longitude: float) -> int:
    sign, degree = int(longitude // 30), longitude % 30
    if code == "D30":
        return next(s for end, s in _TRIMSAMSA[sign % 2] if degree < end)
    division = VARGAS[code]
    # Multiply before dividing: 10 // (30 / 9) gives 2 in floating point, but 10 degrees begins part 3 (from 0)
    part = min(int(degree * division.parts / 30), division.parts - 1)
    if code == "D5":
        return _PANCHAMSA[sign % 2][part]
    if code == "D2":
        return 4 if (sign + part) % 2 == 0 else 3  # the Sun's half is Simha, the Moon's Karka
    return (division.first(sign) + part * division.step) % 12


# Names of the sixty parts in an odd sign (BPHS 6.33-41); a minus marks those the book calls malefic. The translator adds
# that some count Kalinasa as malefic too.
SHASHTIAMSAS = [(name.rstrip("-"), not name.endswith("-")) for name in """
    Ghora- Rakshasa- Deva Kubera Yaksha Kinnara Bhrashta- Kulaghna- Garala- Vahni- Maya- Purishaka- Apampathi Marut
    Kaala- Sarpa- Amrita Indu Mridu Komala Heramba Brahma Vishnu Maheswara Deva Ardra Kalinasa Kshiteesa Kamalakara
    Gulika- Mrithyu- Kaala- Davagni- Ghora- Yama- Kantaka- Sudha Amrita Poornachandra Vishadagdha- Kulanasa-
    Vamsakshaya- Utpata- Kaala- Saumya Komala Seetala Karaladamshtra- Chandramukhi Praveena Kalapavaka- Dandayudha-
    Nirmala Saumya Kroora- Atiseetala Amrita Payodhi Bhramana- Chandrarekha""".split()]


def shashtiamsa(longitude: float) -> tuple[str, bool]:
    """Name of the half-degree part and whether it is benefic. Even signs run through the list backwards."""
    part = min(int(longitude % 30 * 2), 59)
    return SHASHTIAMSAS[part if int(longitude // 30) % 2 == 0 else 59 - part]
