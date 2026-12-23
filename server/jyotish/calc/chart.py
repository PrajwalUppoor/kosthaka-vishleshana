"""Natal chart assembly. Pure: same birth in, same chart out."""
from dataclasses import dataclass
from datetime import datetime

from ..constants import (ASHTAKAVARGA, DASHA_ORDER, KARAKAS, NAKSHATRAS, NINE, NODES, SEVEN, SIGN_LORDS,
                         SPECIAL_ASPECTS, dms, house_from)
from . import ephemeris as eph
from .dignity import dignity, is_combust, sign_dignity
from .vargas import VARGAS, varga_sign

NAK_SPAN = 360 / 27


@dataclass(frozen=True)
class Birth:
    local: datetime
    tz_offset: float
    lat: float
    lon: float


@dataclass(frozen=True)
class Varga:
    sign: int
    house: int
    dignity: str | None


@dataclass(frozen=True)
class Point:
    name: str
    longitude: float
    sign: int
    degree: float
    degree_text: str
    nakshatra: str
    nakshatra_lord: str
    pada: int
    vargas: dict[str, Varga]  # "D2" to "D60"

    @property
    def d9(self) -> Varga:
        return self.vargas["D9"]

    @property
    def d10(self) -> Varga:
        return self.vargas["D10"]


@dataclass(frozen=True)
class Planet(Point):
    house: int
    rules: list[int]
    dignity: str
    retrograde: bool
    combust: bool
    sun_distance: float
    vargottama: bool
    speed: float
    aspects: list[int]  # houses aspected


@dataclass(frozen=True)
class Karaka:
    code: str
    name: str
    signifies: str
    planet: str


@dataclass(frozen=True)
class Arudha:
    code: str
    house: int
    lord: str
    sign: int
    falls_in: int
    shifted: bool


@dataclass(frozen=True)
class Chart:
    julian_day: float
    ayanamsha: float
    ayanamsha_text: str
    tithi: int
    waxing: bool
    day_birth: bool  # between visible sunrise and sunset
    lagna: Point
    planets: list[Planet]
    karakas: list[Karaka]
    arudhas: list[Arudha]
    bav: dict[str, list[int]]  # planet -> points per house 1..12
    sav: list[int]             # points per house 1..12

    def planet(self, name: str) -> Planet:
        return self.planets[NINE.index(name)]

    def sign_of(self, house: int) -> int:
        return (self.lagna.sign + house - 1) % 12

    def lord_of(self, house: int) -> Planet:
        return self.planet(SIGN_LORDS[self.sign_of(house)])

    def in_house(self, house: int) -> list[Planet]:
        return [p for p in self.planets if p.house == house]

    def aspecting(self, house: int) -> list[Planet]:
        return [p for p in self.planets if house in p.aspects]

    def karaka(self, code: str) -> Planet:
        return self.planet(next(k.planet for k in self.karakas if k.code == code))

    def arudha(self, code: str) -> Arudha:
        return next(a for a in self.arudhas if a.code == code)

    @property
    def benefics(self) -> list[str]:
        """Natural benefics, with the variable Moon and Mercury resolved (BPHS 3.11)."""
        out = ["Jupiter", "Venus"]
        if self.waxing:
            out.append("Moon")
        mercury = self.planet("Mercury")
        spoilers = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
        if not any(p.name in spoilers for p in self.in_house(mercury.house)):
            out.append("Mercury")
        return out


def _point(lon: float, lagna: float, name: str) -> dict:
    nak = int(lon // NAK_SPAN)

    def varga(code: str) -> Varga:
        sign = varga_sign(code, lon)
        return Varga(sign, house_from(sign, varga_sign(code, lagna)), None if name == "Lagna" else sign_dignity(name, sign))

    return dict(name=name, longitude=lon, sign=int(lon // 30), degree=lon % 30, degree_text=dms(lon % 30),
                nakshatra=NAKSHATRAS[nak], nakshatra_lord=DASHA_ORDER[nak % 9],
                pada=int(lon % NAK_SPAN // (NAK_SPAN / 4)) + 1,
                vargas={code: varga(code) for code in VARGAS if code != "D1"})


def _arudhas(lagna: int, signs: dict[str, int]) -> list[Arudha]:
    """Arudha padas with the 1st/7th exception (BPHS 29.1-5)."""
    out = []
    for house in range(1, 13):
        base = (lagna + house - 1) % 12
        lord = SIGN_LORDS[base]
        pada = (2 * signs[lord] - base) % 12
        shifted = pada in (base, (base + 6) % 12)
        if shifted:
            pada = (pada + 9) % 12
        code = {1: "AL", 12: "UL"}.get(house, f"A{house}")
        out.append(Arudha(code, house, lord, pada, house_from(pada, lagna), shifted))
    return out


def _ashtakavarga(lagna: int, signs: dict[str, int]) -> tuple[dict[str, list[int]], list[int]]:
    places = {**signs, "Lagna": lagna}
    bav = {}
    for planet, rules in ASHTAKAVARGA.items():
        points = [0] * 12
        for contributor, offsets in rules.items():
            for offset in offsets:
                points[(places[contributor] + offset - 1 - lagna) % 12] += 1
        bav[planet] = points
    return bav, [sum(bav[p][h] for p in SEVEN) for h in range(12)]


def compute_chart(birth: Birth) -> Chart:
    jd = eph.julian_day(eph.to_utc(birth.local, birth.tz_offset))
    lagna_lon = eph.ascendant(jd, birth.lat, birth.lon)
    lagna = int(lagna_lon // 30)
    raw = {name: eph.position(jd, name) for name in NINE}
    signs = {name: int(lon // 30) for name, (lon, _) in raw.items()}
    sun = raw["Sun"][0]

    planets = []
    for name in NINE:
        lon, speed = raw[name]
        house = house_from(signs[name], lagna)
        retro = speed < 0 and name not in NODES
        separation = abs((lon - sun + 180) % 360 - 180)
        base = _point(lon, lagna_lon, name)
        planets.append(Planet(
            **base, house=house,
            rules=[house_from(s, lagna) for s, lord in enumerate(SIGN_LORDS) if lord == name],
            dignity=dignity(name, lon, signs), retrograde=retro,
            combust=is_combust(name, separation, retro), sun_distance=round(separation, 2),
            vargottama=base["vargas"]["D9"].sign == signs[name], speed=round(speed, 4),
            aspects=sorted((house + a - 2) % 12 + 1 for a in (7, *SPECIAL_ASPECTS.get(name, ())))))

    ranked = sorted((p for p in planets if p.name in SEVEN), key=lambda p: -p.degree)
    angle = (raw["Moon"][0] - sun) % 360
    ayan = eph.ayanamsha(jd)
    bav, sav = _ashtakavarga(lagna, {n: signs[n] for n in SEVEN})
    return Chart(
        julian_day=round(jd, 6), ayanamsha=round(ayan, 6), ayanamsha_text=dms(ayan),
        tithi=int(angle // 12) + 1, waxing=angle < 180, day_birth=eph.sun_is_up(jd, birth.lat, birth.lon),
        lagna=Point(**_point(lagna_lon, lagna_lon, "Lagna")), planets=planets,
        karakas=[Karaka(code, name, what, p.name) for (code, name, what), p in zip(KARAKAS, ranked)],
        arudhas=_arudhas(lagna, signs), bav=bav, sav=sav)
