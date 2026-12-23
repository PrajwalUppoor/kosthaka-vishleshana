"""The only module that talks to Swiss Ephemeris."""
import threading
from datetime import datetime, timedelta

import swisseph as swe

AYANAMSHA = "Lahiri (Chitrapaksha)"
NODE_TYPE = "Mean node"
_BODIES = {"Sun": swe.SUN, "Moon": swe.MOON, "Mars": swe.MARS, "Mercury": swe.MERCURY,
           "Jupiter": swe.JUPITER, "Venus": swe.VENUS, "Saturn": swe.SATURN, "Rahu": swe.MEAN_NODE}
_thread = threading.local()


def _use_lahiri() -> None:
    """Swiss Ephemeris keeps this setting per thread. A new thread would silently use Fagan-Bradley, 0.9 degrees off."""
    if not getattr(_thread, "ready", False):
        swe.set_sid_mode(swe.SIDM_LAHIRI)
        _thread.ready = True


def julian_day(utc: datetime) -> float:
    hours = utc.hour + utc.minute / 60 + (utc.second + utc.microsecond / 1e6) / 3600
    return swe.julday(utc.year, utc.month, utc.day, hours)


def ayanamsha(jd: float) -> float:
    _use_lahiri()
    return swe.get_ayanamsa_ut(jd)


def position(jd: float, body: str) -> tuple[float, float]:
    """Sidereal longitude and daily speed."""
    if body == "Ketu":
        lon, speed = position(jd, "Rahu")
        return (lon + 180) % 360, speed
    _use_lahiri()
    values, _ = swe.calc_ut(jd, _BODIES[body], swe.FLG_SIDEREAL | swe.FLG_SPEED)
    return values[0], values[3]


def ascendant(jd: float, lat: float, lon: float) -> float:
    # Whole-sign equal cusps ("W") work at every latitude; only the ascendant is used.
    _use_lahiri()
    _, ascmc = swe.houses_ex(jd, lat, lon, b"W", swe.FLG_SIDEREAL)
    return ascmc[0]


def sun_is_up(jd: float, lat: float, lon: float) -> bool:
    """Visible sunrise to sunset: the Sun's upper edge shows while its centre is up to 0.833 degrees below the horizon."""
    (longitude, latitude, distance, *_), _ = swe.calc_ut(jd, swe.SUN)
    _, altitude, _ = swe.azalt(jd, swe.ECL2HOR, (lon, lat, 0), 0, 0, (longitude, latitude, distance))
    return altitude > -0.833


def to_utc(local: datetime, tz_offset: float) -> datetime:
    return local - timedelta(hours=tz_offset)
