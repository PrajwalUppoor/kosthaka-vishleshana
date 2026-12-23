"""Published example horoscopes, copied from the course material in the project folder.

ICAS: "Predictive Astrology Notes_Final.pdf", slides 259-281. Each slide prints the birth data and a chart next to the
yoga it teaches. BPHS: Santhanam's notes in "BPHS-Santhanam-Vol-1.pdf". `printed` is the chart as drawn there, so it
is evidence from outside this program. Correct it only against the page, never to agree with the program.
"""
from dataclasses import dataclass
from datetime import datetime

from jyotish.calc.chart import Birth
from jyotish.constants import NINE

_SIGNS = "Ar Ta Ge Cn Le Vi Li Sc Sg Cp Aq Pi".split()
_NAMES = dict(Su="Sun", Mo="Moon", Ma="Mars", Me="Mercury", Ju="Jupiter", Ve="Venus", Sa="Saturn", Ra="Rahu",
              Ke="Ketu", As="Lagna")


@dataclass(frozen=True)
class Example:
    key: str
    page: str
    birth: Birth
    printed: dict[str, int]    # point -> sign number, 0 = Mesha
    retrograde: frozenset[str]

    @property
    def gender(self) -> str:
        return "Female" if self.key in ("Jayalalithaa", "Indira Gandhi") else "Male"


def _hours(text: str) -> float:
    h, m, s = (int(x) for x in (text + ":0:0").split(":")[:3])
    return h + m / 60 + s / 3600


def _example(key, page, when, zone, lat, lon, drawn) -> Example:
    """`drawn` reads 'Pi SaR, Ar Ra, ...': sign, then what stands in it; R marks retrograde."""
    printed, retro = {}, set()
    for cell in drawn.split(", "):
        sign, *points = cell.split()
        for point in points:
            printed[_NAMES[point[:2]]] = _SIGNS.index(sign)
            if point.endswith("R"):
                retro.add(_NAMES[point[:2]])
    assert set(printed) == {*NINE, "Lagna"}, key
    return Example(key, page, Birth(datetime.fromisoformat(when), zone, lat, lon), printed, frozenset(retro))


_LMT_1900 = _hours("5:21")  # the offset printed for older Indian births

EXAMPLES = {e.key: e for e in [
    _example("Akshay Kumar", "ICAS 259", "1967-09-09T12:05", 5.5, 31 + 37 / 60, 74 + 51 / 60,
             "Pi SaR, Ar Ra, Cn Ju, Le VeR Su, Vi Me, Li Ke Mo, Sc Ma As"),
    _example("M S Dhoni", "ICAS 260", "1981-07-07T11:15", 5.5, 23, 85,
             "Ta Ma, Ge Me Su, Cn Ra Ve, Vi Mo Ju Sa As, Cp Ke"),
    _example("Jayalalithaa", "ICAS 261", "1948-02-24T14:34", 5.5, 13 + 5 / 60, 80 + 17 / 60,
             "Pi Ve, Ar Ra, Ge As, Cn SaR, Le MaR Mo, Li Ke, Sg Ju, Aq MeR Su"),
    _example("Jawaharlal Nehru", "ICAS 262", "1889-11-14T23:00", _LMT_1900, 25 + 27 / 60, 81 + 51 / 60,
             "Ge Ra, Cn Mo As, Le Sa, Vi Ma, Li Ve Me, Sc Su, Sg Ke Ju"),
    _example("Karunanidhi", "ICAS 263", "1924-06-03T09:30", 5.5, 10 + 48 / 60, 79 + 9 / 60,
             "Ar Me, Ta Su Mo, Ge Ve, Cn As, Le Ra, Li SaR, Sc JuR, Cp Ma, Aq Ke"),
    _example("Vallabhbhai Patel", "ICAS 266", "1875-10-31T18:45", _LMT_1900, 22 + 42 / 60, 72 + 52 / 60,
             "Pi Ra, Ta As, Vi Ke, Li MeR Su Ju Ve, Sc Mo, Cp Ma Sa"),
    _example("Bansi Lal", "ICAS 266", "1927-08-26T06:00", 5.5, 28 + 47 / 60, 76 + 8 / 60,
             "Pi JuR, Ge Ra, Cn Mo, Le Me As Su Ma, Vi VeR, Sc Sa, Sg Ke"),
    _example("J T Chitnis", "ICAS 268", "1859-08-14T03:25", _LMT_1900, 18 + 58 / 60, 72 + 50 / 60,
             "Ge As Ju, Cn Ve Ma Sa Ke Su, Le Me, Cp Ra, Aq Mo"),
    _example("Ramakrishna Hegde", "ICAS 269", "1926-08-29T12:15", 5.5, 12 + 59 / 60, 77 + 35 / 60,
             "Ar Ma, Ta Mo, Ge Ra, Cn Ve Me, Le Su, Li Sa, Sc As, Sg Ke, Cp JuR"),
    # The slide misprints 1921 as 1021, and its chart was really cast for 28 June 1021 in the Julian calendar, which is
    # 4 July 1021 in the Gregorian calendar used here. It is a sound chart to test with, but it is not Rao's.
    _example("Narasimha Rao (cast for 1021)", "ICAS 271, 277", "1021-07-04T11:04:43", _hours("5:16:36"),
             18 + 26 / 60, 79 + 9 / 60, "Ta Ve, Ge Me, Cn Su, Le Ke, Vi As, Li Ju Ma, Cp Mo, Aq SaR Ra"),
    _example("Sanjay Gandhi", "ICAS 271", "1946-12-14T09:47", 5.5, 18 + 58 / 60, 72 + 50 / 60,
             "Ta Ra, Cn SaR, Le Mo, Li Ju Ve, Sc Me Ke Su, Sg Ma, Cp As"),
    _example("Bill Gates", "ICAS 272, 275", "1955-10-28T20:58", -8, _hours("47:36:23"), -_hours("122:19:51"),
             "Pi Mo, Ta Ke, Ge As, Le Ju, Vi Ma Me, Li Su Ve Sa, Sc Ra"),
    _example("A R Rahman", "ICAS 273", "1965-01-06T12:45", 5.5, 11, 78,
             "Ar As JuR, Ta Ra, Vi Ma, Sc Ve Ke Me, Sg Su, Cp Mo, Aq Sa"),
    _example("Govind Ballabh Pant", "ICAS 274", "1887-09-10T12:00", _LMT_1900, 29 + 37 / 60, 79 + 40 / 60,
             "Ta Mo, Cn Sa Ma Ra, Le Me Su, Vi VeR, Li Ju, Sc As, Cp Ke"),
    _example("Vijay Mallya", "ICAS 276", "1955-12-18T11:20", 5.5, 12 + 54 / 60, 75 + 2 / 60,
             "Ta Ke, Le JuR, Li Ma, Sc Sa Ra, Sg Su Me Ve, Cp Mo, Aq As"),
    _example("Shammi Kapoor", "ICAS 280", "1931-10-21T22:30", 5.5, 18 + 58 / 60, 72 + 50 / 60,
             "Pi Ra, Ge As, Cn Ju, Vi Ke, Li Su Me Ve, Sc Ma, Sg Sa, Aq Mo"),
    _example("Sri Aurobindo", "ICAS 280", "1872-08-15T05:00", _hours("5:52:48"), 22 + 32 / 60, 88 + 22 / 60,
             "Ta Ra, Cn Ma As Ju, Le Su Ve Me, Sc Ke, Sg Mo SaR"),
    _example("Bill Clinton", "ICAS 280", "1946-08-19T08:30", -6, 34 + 47 / 60, -_hours("86:34:51"),
             "Ar Mo, Ta Ra, Cn Sa Me, Le Su, Vi Ma As Ve, Li Ju, Sc Ke"),
    _example("Narendra Modi", "ICAS 281", "1950-09-17T11:00", 5.5, 23 + 47 / 60, 72 + 38 / 60,
             "Pi Ra, Le Ve Sa, Vi Su MeR Ke, Sc Ma As Mo, Aq JuR"),
    _example("Indira Gandhi", "BPHS vol. 1 p. 202", "1917-11-19T23:17", 5.5, 25 + 28 / 60, 81 + 54 / 60,
             "Ta JuR, Ge Ke, Cn As Sa, Le Ma, Sc Me Su, Sg Ve Ra, Cp Mo"),
    _example("Morarji Desai", "BPHS vol. 1 p. 225", "1896-02-29T12:58", (72 + 56 / 60) / 15, 20 + 36 / 60, 72 + 56 / 60,
             "Ge As, Cn Ju, Le Mo Ke, Li Sa, Cp Ma Me Ve, Aq Su Ra"),
    _example("Rabindranath Tagore", "BPHS vol. 1 p. 226", "1861-05-07T03:15", 5.5, 22 + 35 / 60, 88.5,
             "Pi Mo As, Ar Su Me Ve, Ge Ma Ke, Cn Ju, Le Sa, Sg Ra"),
    # The page gives no zone. IST began in 1906, so this is Calcutta local time; the Lagna is at the very end of Dhanu.
    _example("Bhaktivedanta Swami", "BPHS vol. 1 p. 231", "1896-09-01T15:30", _hours("5:53:28"), 22 + 34 / 60, 88 + 22 / 60,
             "Ta Mo Ma, Le Su Ju Ke, Vi Me Ve, Li Sa, Sg As, Aq Ra"),
    _example("Bal Gangadhar Tilak", "BPHS vol. 1 p. 378", "1856-07-23T06:12", (73 + 57 / 60) / 15, 18 + 32 / 60, 73 + 57 / 60,
             "Pi Ju Mo Ra, Ge Me Sa, Cn As Su Ve, Vi Ke, Li Ma"),
]}
