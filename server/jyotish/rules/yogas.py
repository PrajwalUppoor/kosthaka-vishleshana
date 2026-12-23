"""Yoga rules. Each rule is a pure function Chart -> list[Finding]; register it in RULES.

Order comes from RULES and from the fixed planet order, never from set iteration.
"""
from itertools import combinations

from ..calc.chart import Chart, Planet
from ..constants import (DUSTHANA, EXALTATION, KENDRA, SEVEN, SIGN_LORDS, SIGNS, TRIKONA, UPACHAYA,
                         house_from, ordinal)
from .finding import ICAS, TRADITION, Finding, bphs, icas

# The two texts name these yogas differently, so the source line says so
VIPAREETA = icas("Vipreet Raja Yoga, which names them by the house. The BPHS 48.5-8 notes name them by the lord instead")
SAKATA = icas("yogas. BPHS 35 uses the name Sakata for a different pattern")
STARRY = ["Mars", "Mercury", "Jupiter", "Venus", "Saturn"]


def names(planets) -> str:
    items = [p if isinstance(p, str) else p.name for p in planets]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def seat(p: Planet) -> str:
    return f"{p.name} is in the {ordinal(p.house)} house in {SIGNS[p.sign]}"


def strains(p: Planet) -> list[str]:
    """Conditions that reduce what a planet can deliver (BPHS 47.5-6; vol. 1 p. 100)."""
    out = []
    if p.dignity in ("debilitated", "enemy", "great enemy"):
        out.append(f"{p.name} is debilitated" if p.dignity == "debilitated"
                   else f"{p.name} is in {'a great enemy' if p.dignity == 'great enemy' else 'an enemy'}'s sign")
    if p.combust:
        out.append(f"{p.name} is combust, {p.sun_distance:.1f}° from the Sun")
    if p.house in DUSTHANA:
        out.append(f"{p.name} is in the {ordinal(p.house)}, a difficult house")
    return out


def _weigh(planets: list[Planet]) -> tuple[str, list[str]]:
    counter = [s for p in planets for s in strains(p)]
    return ("mixed" if counter else "supportive"), counter


def linked(chart: Chart, a: Planet, b: Planet) -> str | None:
    """Exchange, conjunction or mutual full aspect."""
    if SIGN_LORDS[a.sign] == b.name and SIGN_LORDS[b.sign] == a.name:
        return f"{a.name} and {b.name} exchange signs"
    if a.sign == b.sign:
        return f"{a.name} and {b.name} are together in the {ordinal(a.house)} house"
    if b.house in a.aspects and a.house in b.aspects:
        return f"{a.name} and {b.name} aspect each other"
    return None


def yogakaraka(chart: Chart) -> list[Finding]:
    out = []
    for name in SEVEN:
        p = chart.planet(name)
        angles, trines = [h for h in p.rules if h in (4, 7, 10)], [h for h in p.rules if h in (5, 9)]
        if angles and trines:
            tone, counter = _weigh([p])
            out.append(Finding(
                f"yogakaraka-{name.lower()}", f"{name} as yogakaraka", "Raja yoga", tone,
                f"{name} alone rules both an angle and a trine, so its periods can join effort with good fortune.",
                [f"{name} rules the {ordinal(angles[0])} and the {ordinal(trines[0])}", seat(p)],
                bphs("34.13-14"), [name], counter))
    return out


def kendra_trikona(chart: Chart) -> list[Finding]:
    angle = {chart.lord_of(h).name: h for h in reversed(KENDRA)}
    trine = {chart.lord_of(h).name: h for h in reversed(TRIKONA)}
    out = []
    for x, y in combinations(SEVEN, 2):
        k, t = (x, y) if x in angle and y in trine else (y, x)
        if k not in angle or t not in trine:
            continue
        a, b = chart.planet(k), chart.planet(t)
        how = linked(chart, a, b)
        if how is None or (a.sign == b.sign and a.house not in KENDRA + TRIKONA):
            continue
        tone, counter = _weigh([a, b])
        out.append(Finding(
            f"raja-{x.lower()}-{y.lower()}", f"Raja yoga of {k} and {t}", "Raja yoga", tone,
            f"The {ordinal(angle[k])} lord and the {ordinal(trine[t])} lord work together, "
            "a classical sign of rising position through one's own work.",
            [f"{k} rules the {ordinal(angle[k])}, an angle", f"{t} rules the {ordinal(trine[t])}, a trine", how],
            bphs("34.11-12"), [k, t], counter))
    return out


def fifth_ninth(chart: Chart) -> list[Finding]:
    a, b = chart.lord_of(5), chart.lord_of(9)
    if a.name == b.name or not (a.house == b.house or (a.house - b.house) % 12 == 6):
        return []
    tone, counter = _weigh([a, b])
    return [Finding("raja-5-9", "Raja yoga of the 5th and 9th lords", "Raja yoga", tone,
                    "The lords of merit and fortune support each other, which favours recognition and good counsel.",
                    [seat(a), seat(b), f"{a.name} rules the 5th and {b.name} rules the 9th"],
                    bphs("39.33-34"), [a.name, b.name], counter)]


def maha_raja(chart: Chart) -> list[Finding]:
    """Either form in the verse: the 1st and 5th lords exchange, or the soul and children karakas are both strong."""
    a, b = chart.lord_of(1), chart.lord_of(5)
    if a.name != b.name and b.house == 1 and a.house == 5:
        tone, counter = _weigh([a, b])
        return [Finding("maha-raja", "Maha Raja yoga", "Raja yoga", tone,
                        "The Lagna lord and 5th lord exchange signs, which the text links with fame and happiness.",
                        [seat(a), seat(b)], bphs("39.6-7"), [a.name, b.name], counter)]
    evidence, pair = [], [("Atmakaraka", chart.karaka("AK")), ("Putrakaraka", chart.karaka("PK"))]
    for role, p in pair:
        helpers = [n for n in chart.benefics if n != p.name
                   and (chart.planet(n).sign == p.sign or p.house in chart.planet(n).aspects)]
        strong = (p.house in (1, 5) or p.dignity in ("own", "moolatrikona", "exalted")
                  or SIGN_LORDS[p.d9.sign] == p.name)
        if not strong or not helpers:
            return []
        own_d9 = ", and is in its own D9 sign" if SIGN_LORDS[p.d9.sign] == p.name else ""
        evidence.append(f"{seat(p)} as {role}{own_d9}")
        evidence.append(f"{names(helpers)} joins or aspects {p.name}")
    planets = [p for _, p in pair]
    tone, counter = _weigh(planets)
    return [Finding("maha-raja", "Maha Raja yoga", "Raja yoga", tone,
                    "The Atmakaraka and Putrakaraka are both well placed and touched by a benefic, "
                    "which the text links with fame and happiness.",
                    evidence, bphs("39.6-7"), [p.name for p in planets], counter)]


def tenth_lord_rises(chart: Chart) -> list[Finding]:
    p = chart.lord_of(10)
    if p.dignity not in ("own", "moolatrikona", "exalted") or 1 not in p.aspects:
        return []
    tone, counter = _weigh([p])
    return [Finding("raja-10", "Raja yoga of a strong 10th lord", "Raja yoga", tone,
                    "A strong 10th lord aspects the Lagna, tying public work closely to the person.",
                    [seat(p), f"It is {p.dignity} and aspects the Lagna"], bphs("39.21"), [p.name], counter)]


def fallen_dusthana_lord(chart: Chart) -> list[Finding]:
    out = []
    for house in DUSTHANA:
        p = chart.lord_of(house)
        if p.dignity == "debilitated" and 1 in p.aspects:
            out.append(Finding(f"raja-fallen-{house}", f"Raja yoga from the fallen {ordinal(house)} lord", "Raja yoga",
                               "mixed", "A weakened lord of difficulty aspects the Lagna. The text counts this as a "
                               "rise that comes by way of obstacles.",
                               [f"{p.name} rules the {ordinal(house)} and is debilitated", "It aspects the Lagna"],
                               bphs("39.28"), [p.name]))
    return out


def mahapurusha(chart: Chart) -> list[Finding]:
    table = {"Mars": ("Ruchaka", "courage, drive and command"), "Mercury": ("Bhadra", "intellect, speech and skill"),
             "Jupiter": ("Hamsa", "wisdom, ethics and grace"), "Venus": ("Malavya", "refinement, comfort and charm"),
             "Saturn": ("Sasa", "discipline, endurance and authority")}
    out = []
    for name, (title, gift) in table.items():
        p = chart.planet(name)
        if p.house in KENDRA and p.dignity in ("own", "moolatrikona", "exalted"):
            tone, counter = _weigh([p])
            out.append(Finding(f"mahapurusha-{title.lower()}", f"{title} yoga", "Mahapurusha yoga", tone,
                               f"{name} is strong in an angle, which gives {gift}.",
                               [seat(p), f"{name} is {p.dignity}"], bphs("75.1-2"), [name], counter))
    return out


def gajakesari(chart: Chart) -> list[Finding]:
    jup, moon = chart.planet("Jupiter"), chart.planet("Moon")
    from_moon = house_from(jup.sign, moon.sign)
    if jup.house not in KENDRA and from_moon not in KENDRA:
        return []
    helpers = [chart.planet(n) for n in chart.benefics if n != "Jupiter"]
    helped = [h.name for h in helpers if h.sign == jup.sign or jup.house in h.aspects]
    missing = [] if helped else ["No other benefic joins or aspects Jupiter, which the BPHS rule requires"]
    if jup.dignity in ("debilitated", "enemy", "great enemy"):
        missing.append(f"Jupiter is {'debilitated' if jup.dignity == 'debilitated' else 'in an inimical sign'}")
    if jup.combust:
        missing.append("Jupiter is combust")
    evidence = [seat(jup), f"It is {ordinal(from_moon)} from the Moon"]
    if not missing:
        return [Finding("gajakesari", "Gajakesari yoga", "Lunar yoga", "supportive",
                        "Jupiter is well placed and supported, which favours good judgement, reputation and prosperity.",
                        evidence + [f"{names(helped)} joins or aspects Jupiter"], bphs("36.3-4"),
                        ["Jupiter", "Moon"])]
    if from_moon in KENDRA:
        return [Finding("gajakesari-partial", "Gajakesari yoga (partial)", "Lunar yoga", "mixed",
                        "Jupiter is in an angle from the Moon, the popular form of this yoga, but the stricter BPHS "
                        "conditions are not all met. Expect a milder effect.",
                        evidence, bphs("36.3-4 and notes"), ["Jupiter", "Moon"], missing)]
    return []


def moon_flanks(chart: Chart) -> list[Finding]:
    moon = chart.planet("Moon")
    second = [n for n in STARRY if house_from(chart.planet(n).sign, moon.sign) == 2]
    twelfth = [n for n in STARRY if house_from(chart.planet(n).sign, moon.sign) == 12]
    if second and twelfth:
        return [Finding("duradhara", "Duradhara yoga", "Lunar yoga", "supportive",
                        "Planets on both sides of the Moon give steady support, comfort and generosity.",
                        [f"{names(second)} in the 2nd from the Moon", f"{names(twelfth)} in the 12th from the Moon"],
                        bphs("37.7-10"), ["Moon", *second, *twelfth])]
    if second:
        return [Finding("sunapha", "Sunapha yoga", "Lunar yoga", "supportive",
                        "A planet follows the Moon, which favours self-earned means and a good name.",
                        [f"{names(second)} in the 2nd from the Moon"], bphs("37.7-10"), ["Moon", *second])]
    if twelfth:
        return [Finding("anapha", "Anapha yoga", "Lunar yoga", "supportive",
                        "A planet precedes the Moon, which favours poise, health and personal charm.",
                        [f"{names(twelfth)} in the 12th from the Moon"], bphs("37.7-10"), ["Moon", *twelfth])]
    with_moon = [n for n in STARRY if chart.planet(n).sign == moon.sign]
    in_angles = [n for n in STARRY if chart.planet(n).house in KENDRA]
    flank = ["No planet other than the Sun or nodes is in the 2nd or 12th from the Moon"]
    if with_moon or in_angles:
        why = ([f"{names(with_moon)} is with the Moon"] if with_moon else []) + (
            [f"{names(in_angles)} in an angle from the Lagna"] if in_angles else [])
        return [Finding("kemadruma-cancelled", "Kemadruma does not form", "Lunar yoga", "neutral",
                        "The Moon has no neighbours, but the BPHS definition is not met because other support is present.",
                        flank, bphs("37.11-13"), ["Moon"], why)]
    return [Finding("kemadruma", "Kemadruma yoga", "Lunar yoga", "challenging",
                    "The Moon stands without support. This can show as spells of isolation or unsteady means, "
                    "so building dependable company and savings matters more than usual.",
                    flank + ["None is with the Moon or in an angle from the Lagna"], bphs("37.11-13"), ["Moon"])]


def moon_benefics(chart: Chart) -> list[Finding]:
    moon = chart.planet("Moon")
    three = [n for n in ("Mercury", "Jupiter", "Venus") if n in chart.benefics or n != "Mercury"]
    places = {n: house_from(chart.planet(n).sign, moon.sign) for n in three}
    out = []
    adhi = [n for n in three if places[n] in (6, 7, 8)]
    if len(adhi) >= 2:
        out.append(Finding("adhi", "Adhi yoga", "Lunar yoga", "supportive",
                           "Benefics opposite the Moon favour leadership and trusted positions.",
                           [f"{n} is {ordinal(places[n])} from the Moon" for n in adhi], bphs("37.5"), ["Moon", *adhi]))
    elif adhi:
        out.append(Finding("adhi-mild", "Adhi yoga (mild form)", "Lunar yoga", "neutral",
                           "One benefic stands opposite the Moon or beside that place. The class notes count this as Adhi "
                           "yoga with an ordinary result; two or three benefics are needed for a marked one.",
                           [f"{adhi[0]} is {ordinal(places[adhi[0]])} from the Moon"], ICAS, ["Moon", *adhi]))
    rising = [n for n in three if places[n] in UPACHAYA]
    if len(rising) >= 2:
        out.append(Finding("dhana-moon", "Dhana yoga from the Moon", "Wealth yoga", "supportive",
                           ("Three benefics" if len(rising) == 3 else "Two benefics") +
                           " in houses of growth from the Moon favour building wealth over time.",
                           [f"{n} is {ordinal(places[n])} from the Moon" for n in rising], bphs("37.6"),
                           ["Moon", *rising]))
    return out


def amala(chart: Chart) -> list[Finding]:
    moon = chart.planet("Moon")
    for label, base in (("Lagna", chart.lagna.sign), ("Moon", moon.sign)):
        tenants = [p for p in chart.planets if house_from(p.sign, base) == 10]
        if tenants and all(p.name in chart.benefics for p in tenants):
            tone, counter = _weigh(tenants)
            return [Finding("amala", "Amala yoga", "Reputation yoga", tone,
                            "Only benefics occupy the 10th, which favours a clean and lasting reputation.",
                            [f"{names(tenants)} in the 10th from the {label}"], bphs("36.5-6"),
                            [p.name for p in tenants], counter)]
    return []


def subha(chart: Chart) -> list[Finding]:
    first = chart.in_house(1)
    flank = (chart.in_house(2), chart.in_house(12))
    good = chart.benefics
    if first and all(p.name in good for p in first):
        return [Finding("subha", "Subha yoga", "Lagna yoga", "supportive",
                        "A benefic in the Lagna favours an agreeable manner and good conduct.",
                        [f"{names(first)} in the Lagna"], bphs("36.1-2"), [p.name for p in first])]
    if all(side and all(p.name in good for p in side) for side in flank):
        both = [p.name for side in flank for p in side]
        return [Finding("subha", "Subha yoga", "Lagna yoga", "supportive",
                        "Benefics on both sides protect the Lagna.",
                        [f"{names(flank[0])} in the 2nd", f"{names(flank[1])} in the 12th"], bphs("36.1-2"), both)]
    return []


def solar(chart: Chart) -> list[Finding]:
    sun = chart.planet("Sun")
    second = [n for n in STARRY if house_from(chart.planet(n).sign, sun.sign) == 2]
    twelfth = [n for n in STARRY if house_from(chart.planet(n).sign, sun.sign) == 12]
    if not second and not twelfth:
        return []
    key, title, text = (
        ("ubhayachari", "Ubhayachari yoga", "Planets on both sides of the Sun favour standing and contentment.")
        if second and twelfth else
        ("vesi", "Vesi yoga", "A planet follows the Sun, which favours truthfulness and an even view.") if second else
        ("vosi", "Vosi yoga", "A planet precedes the Sun, which favours skill, learning and generosity."))
    involved = second + twelfth
    harsh = [n for n in involved if n not in chart.benefics]
    tone = "supportive" if not harsh else "challenging" if len(harsh) == len(involved) else "mixed"
    return [Finding(key, title, "Solar yoga", tone, text,
                    ([f"{names(second)} in the 2nd from the Sun"] if second else []) +
                    ([f"{names(twelfth)} in the 12th from the Sun"] if twelfth else []),
                    bphs("38.1-4"), ["Sun", *involved],
                    [f"{names(harsh)} counted as malefic here, which reverses the good effect"] if harsh else [])]


def class_note_yogas(chart: Chart) -> list[Finding]:
    sun, moon, mars = chart.planet("Sun"), chart.planet("Moon"), chart.planet("Mars")
    mercury, jup = chart.planet("Mercury"), chart.planet("Jupiter")
    out = []
    if sun.sign == mercury.sign:
        counter = strains(mercury)
        out.append(Finding("budhaditya", "Budhaditya yoga", "Solar yoga", "mixed" if counter else "supportive",
                           "The Sun and Mercury together favour a sharp mind and recognition for it.",
                           [f"Both are in {SIGNS[sun.sign]}, {mercury.sun_distance:.1f}° apart"], ICAS,
                           ["Sun", "Mercury"], counter))
    if moon.sign == mars.sign or house_from(mars.sign, moon.sign) == 7:
        out.append(Finding("chandra-mangala", "Chandra-Mangala yoga", "Wealth yoga", "mixed",
                           "The Moon and Mars combine feeling with drive. This favours earning by initiative, "
                           "with a quick temper to watch.",
                           [seat(moon), seat(mars)], ICAS, ["Moon", "Mars"]))
    gap = house_from(moon.sign, jup.sign)
    if gap in (6, 8, 12):
        eased = [f"The Moon is in the {ordinal(moon.house)}, an angle"] if moon.house in KENDRA else []
        out.append(Finding("sakata", "Sakata yoga", "Lunar yoga", "mixed" if eased else "challenging",
                           "The Moon and Jupiter are out of step, which can bring ups and downs in confidence or means.",
                           [f"The Moon is {ordinal(gap)} from Jupiter"], SAKATA, ["Moon", "Jupiter"], eased))
    return out


def vipareeta(chart: Chart) -> list[Finding]:
    """A lord of a difficult house in a difficult house, its own included."""
    lords = {h: chart.lord_of(h) for h in DUSTHANA}
    out = []
    for house, title, gift in ((6, "Harsha", "gains that follow a setback or a contest"),
                               (8, "Sarala", "a steady, fearless way through upheaval"),
                               (12, "Vimala", "contentment, careful spending and independence")):
        there = [(h, p) for h, p in lords.items() if p.house == house]
        if there:
            out.append(Finding(
                f"vipareeta-{title.lower()}", f"{title} yoga (Vipareeta Raja)", "Vipareeta Raja yoga", "mixed",
                f"Difficulty is turned against itself. This favours {gift}, usually after some trouble first.",
                [f"{p.name} rules the {ordinal(h)} and is in the {ordinal(house)}" for h, p in there],
                VIPAREETA, [p.name for _, p in there]))
    return out


def _lord_links(chart: Chart, one: set[int], other: set[int]) -> tuple[list[Planet], list[str], list[str]]:
    """Lords of one group of houses tied to lords of another: planets involved, links, and planets ruling both kinds."""
    def ruled(p: Planet) -> str:
        return names([ordinal(h) for h in sorted(p.rules) if h in one | other])

    lords = [p for p in map(chart.planet, SEVEN) if (one | other) & set(p.rules)]
    involved, links = [], []
    for a, b in combinations(lords, 2):
        crossed = (one & set(a.rules) and other & set(b.rules)) or (other & set(a.rules) and one & set(b.rules))
        how = linked(chart, a, b) if crossed else None
        if how:
            links.append(f"{how}: {a.name} rules the {ruled(a)}, {b.name} rules the {ruled(b)}")
            involved += [p for p in (a, b) if p not in involved]
    both = [f"{p.name} alone rules the {ruled(p)}" for p in lords if one & set(p.rules) and other & set(p.rules)]
    return involved, links, both


def dhana(chart: Chart) -> list[Finding]:
    involved, links, both = _lord_links(chart, {2, 11}, {5, 9})
    if links:
        tone, counter = _weigh(involved)
        return [Finding("dhana-lords", "Dhana yoga of the house lords", "Wealth yoga", tone,
                        "The lords of savings and gains work with the lords of merit and fortune, which favours building "
                        "wealth.", links + both, ICAS, [p.name for p in involved], counter)]
    if both:
        return [Finding("dhana-lagna", "Dhana lord of this Lagna", "Wealth yoga", "neutral",
                        "One planet rules both a house of wealth and a house of fortune. Everyone with this Lagna has it, "
                        "so its condition matters more than its presence.", both, ICAS, [e.split()[0] for e in both])]
    return []


def arishta(chart: Chart) -> list[Finding]:
    """Very common, so it is one entry however many links there are, weighed by the strength of the linked planets."""
    involved, links, both = _lord_links(chart, set(DUSTHANA), {1, 4, 5, 7, 9, 10})
    if links:
        firm = [f"{p.name} is {p.dignity}" if p.dignity == "exalted" else f"{p.name} is in its own sign"
                for p in involved if p.dignity in ("own", "moolatrikona", "exalted")]
        return [Finding("arishta", "Arishta yoga", "Obstacle yoga", "mixed" if firm else "challenging",
                        "Lords of difficult houses are tied to lords of helpful ones, so those areas ask for extra effort "
                        "and care. Most charts have some such link; the strength of the planets decides how much it matters.",
                        links + both, ICAS, [p.name for p in involved], firm)]
    if both:
        return [Finding("arishta-lagna", "Arishta lord of this Lagna", "Obstacle yoga", "neutral",
                        "The only tie between difficult and helpful houses is one that everyone with this Lagna has.",
                        both, ICAS, [e.split()[0] for e in both])]
    return []


def jaya(chart: Chart) -> list[Finding]:
    sixth, tenth = chart.lord_of(6), chart.lord_of(10)
    if sixth.dignity != "debilitated" or tenth.dignity != "exalted":
        return []
    return [Finding("jaya", "Jaya yoga", "Raja yoga", "supportive",
                    "Opposition is weak while the drive to act is strong, which favours succeeding at what is undertaken.",
                    [f"{sixth.name} rules the 6th and is debilitated", f"{tenth.name} rules the 10th and is exalted"],
                    ICAS, [sixth.name, tenth.name])]


def kartari(chart: Chart) -> list[Finding]:
    """Houses hemmed in by one kind of planet. The notes fix the two lists for this yoga, whatever the Moon's phase.

    A side holding both kinds is not counted, since it neither protects nor presses clearly.
    """
    kinds = (("shubha", "Shubha Kartari yoga", {"Moon", "Mercury", "Jupiter", "Venus"}, "supportive",
              "Benefics on both sides protect a house and help its affairs."),
             ("papa", "Papa Kartari yoga", {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}, "challenging",
              "Malefics on both sides press on a house, so its affairs need more patience. Only that house and its "
              "planets are affected, not the whole chart."))
    out = []
    for key, title, kind, tone, text in kinds:
        evidence, involved = [], []
        for house in range(1, 13):
            behind, ahead = chart.in_house((house - 2) % 12 + 1), chart.in_house(house % 12 + 1)
            if behind and ahead and all(p.name in kind for p in behind + ahead):
                inside = chart.in_house(house)
                holding = f", holding {names(inside)}," if inside else ""
                evidence.append(f"The {ordinal(house)} house{holding} has {names(behind)} behind it and {names(ahead)} ahead")
                involved += [p.name for p in behind + ahead]
        if evidence:
            out.append(Finding(f"{key}-kartari", title, "Kartari yoga", tone, text, evidence, ICAS,
                               list(dict.fromkeys(involved))))
    return out


def mahabhagya(chart: Chart, gender: str) -> list[Finding]:
    """Defined only for men born by day in odd signs and women born by night in even signs."""
    if gender not in ("Male", "Female"):
        return []
    odd = gender == "Male"
    signs = [chart.lagna.sign, chart.planet("Sun").sign, chart.planet("Moon").sign]
    if chart.day_birth != odd or any((s % 2 == 0) != odd for s in signs):  # sign 0 is Mesha, the first odd sign
        return []
    return [Finding("mahabhagya", "Mahabhagya yoga", "Raja yoga", "supportive",
                    "Body, mind and purpose point the same way, which favours a generous character and good standing.",
                    [f"Birth by {'day' if odd else 'night'}",
                     f"Lagna, Sun and Moon are in {'odd' if odd else 'even'} signs: {names([SIGNS[s] for s in signs])}"],
                    ICAS, ["Sun", "Moon"])]


def debility(chart: Chart) -> list[Finding]:
    moon, out = chart.planet("Moon"), []
    for name in SEVEN:
        p = chart.planet(name)
        if p.dignity != "debilitated":
            continue
        checks = [(SIGN_LORDS[p.sign], "lord of its sign"), (SIGN_LORDS[EXALTATION[name]], "lord of its exaltation sign")]
        checks += [(n, "planet exalted in this sign") for n in SEVEN if EXALTATION[n] == p.sign]
        relief = []
        for other, role in checks:
            q = chart.planet(other)
            where = [label for label, base in (("the Lagna", chart.lagna.sign), ("the Moon", moon.sign))
                     if other != "Moon" or label != "the Moon"
                     if house_from(q.sign, base) in KENDRA]
            if where:
                relief.append(f"{other}, {role}, is in an angle from {' and '.join(where)}")
        relief = list(dict.fromkeys(relief))
        if p.d9.dignity in ("own", "exalted"):
            relief.append(f"{name} is {p.d9.dignity} in the D9")
        out.append(Finding(
            f"debility-{name.lower()}", f"Neecha Bhanga for {name}" if relief else f"{name} debilitated",
            "Dignity", "mixed" if relief else "challenging",
            f"{name} starts from a weak position but has help. Its themes tend to improve with effort and age."
            if relief else f"{name} is weak and has no standard relief, so its themes need patience and deliberate care.",
            [seat(p), "This is its sign of debilitation"], TRADITION, [name], relief))
    return out


def kuja_dosha(chart: Chart) -> list[Finding]:
    mars = chart.planet("Mars")
    if mars.house not in (1, 2, 4, 7, 8, 12):
        return []
    helpers = [n for n in chart.benefics if chart.planet(n).sign == mars.sign or mars.house in chart.planet(n).aspects]
    base = [f"Mars is in the {ordinal(mars.house)} from the Lagna"]
    if mars.house == 2:
        return [Finding("kuja-2", "Kuja dosha (2nd house, wider rule)", "Relationship check", "mixed",
                        "The 2nd house counts only in the wider traditional list, not in the BPHS verse. "
                        "Read it as directness in family speech.",
                        base, TRADITION, ["Mars"], [f"{names(helpers)} joins or aspects Mars"] if helpers else [])]
    if helpers:
        return [Finding("kuja-relieved", "Kuja dosha relieved", "Relationship check", "neutral",
                        "Mars is in a listed house, but the BPHS condition fails because a benefic touches it.",
                        base, bphs("80.47-49"), ["Mars"], [f"{names(helpers)} joins or aspects Mars"])]
    softer = [f"Mars is {mars.dignity}, which many traditions treat as relief"] if mars.dignity in (
        "own", "moolatrikona", "exalted") else []
    return [Finding("kuja", "Kuja dosha present", "Relationship check", "mixed" if softer else "challenging",
                    "Mars can bring heat and impatience into partnership. The text says the effect ends when both "
                    "partners have it, so compare charts and give disagreements room to cool.",
                    base + ["No benefic joins or aspects Mars"], bphs("80.47-49"), ["Mars"], softer)]


RULES = [yogakaraka, kendra_trikona, fifth_ninth, maha_raja, tenth_lord_rises, fallen_dusthana_lord,
         dhana, arishta, vipareeta, jaya, mahapurusha, gajakesari, moon_flanks, moon_benefics, amala, subha, kartari,
         solar, class_note_yogas, debility, kuja_dosha]


def find_yogas(chart: Chart, gender: str = "") -> list[Finding]:
    """Mahabhagya is the one rule that depends on the person as well as the chart."""
    return [*mahabhagya(chart, gender), *(finding for rule in RULES for finding in rule(chart))]
