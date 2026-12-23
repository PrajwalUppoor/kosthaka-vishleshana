from ..constants import (COMBUSTION, ENEMIES, EXALTATION, FRIENDS, MOOLATRIKONA, NODES, OWN_SIGNS,
                         SIGN_LORDS, house_from)

STRONG = ("exalted", "moolatrikona", "own")
WEAK = ("debilitated", "enemy", "great enemy")


def natural_relation(planet: str, other: str) -> int:
    return 1 if other in FRIENDS[planet] else -1 if other in ENEMIES[planet] else 0


def compound_relation(planet: str, other: str, signs: dict[str, int]) -> str:
    """Natural plus temporary friendship (BPHS 3.55-58)."""
    near = house_from(signs[other], signs[planet]) in (2, 3, 4, 10, 11, 12)
    score = natural_relation(planet, other) + (1 if near else -1)
    return {2: "great friend", 1: "friend", 0: "neutral", -1: "enemy", -2: "great enemy"}[score]


def dignity(planet: str, lon: float, signs: dict[str, int]) -> str:
    if planet in NODES:
        return "node"
    sign, deg = int(lon // 30), lon % 30
    mt_sign, lo, hi = MOOLATRIKONA[planet]
    if sign == (EXALTATION[planet] + 6) % 12:
        return "debilitated"
    if sign == mt_sign and lo <= deg < hi:
        return "moolatrikona"
    if sign == EXALTATION[planet] and not (planet == "Mercury" and deg >= 15):
        return "exalted"
    if sign in OWN_SIGNS[planet]:
        return "own"
    return compound_relation(planet, SIGN_LORDS[sign], signs)


def sign_dignity(planet: str, sign: int) -> str | None:
    """Dignity in a divisional chart, where only the sign is meaningful."""
    if planet in NODES:
        return None
    if sign == EXALTATION[planet]:
        return "exalted"
    if sign == (EXALTATION[planet] + 6) % 12:
        return "debilitated"
    return "own" if sign in OWN_SIGNS[planet] else None


def is_combust(planet: str, separation: float, retrograde: bool) -> bool:
    return planet in COMBUSTION and separation <= COMBUSTION[planet][retrograde]
