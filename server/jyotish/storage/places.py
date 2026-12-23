"""Offline town search. The list comes from GeoNames (CC BY 4.0) and is built by tools/build_places.py."""
import gzip
import re
import unicodedata
from difflib import SequenceMatcher
from functools import cache
from pathlib import Path
from threading import Lock

LIST = Path(__file__).with_name("places.tsv.gz")
_loading = Lock()


def _plain(text: str) -> str:
    """Lower case without accents, so 'Zurich' finds 'Zürich'."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c)).strip()


def places() -> list[tuple]:
    """The list, read once. It takes about 100 MB, so searches that arrive together must wait and share one copy."""
    with _loading:
        return _read()


@cache
def _read() -> list[tuple]:
    """Largest first: (place, name, area, other names), the last three ready for comparison."""
    out = []
    for line in gzip.decompress(LIST.read_bytes()).decode().split("\n"):
        name, area, lat, lon, zone, others = line.split("\t")
        place = {"name": f"{name}, {area}" if area else name, "town": name, "area": area,
                 "lat": float(lat), "lon": float(lon), "timezone": zone}
        out.append((place, _plain(name), _plain(area), [(n, _plain(n)) for n in others.split(",") if n]))
    return out


def _sound(plain: str) -> str:
    """The consonants, once each in a row: 'banglore' and 'bangalore' both give 'bnglr'."""
    return re.sub(r"(.)\1+", r"\1", plain[:1] + re.sub(r"[aeiouhy\W]", "", plain[1:]).replace("w", "v"))


def _misspelt(town: str, areas: list[str]) -> list[dict]:
    """Towns whose name differs from the typed one mainly in its vowels or doubled letters."""
    sound, found = _sound(town), []
    if len(sound) < 2 or len(town) < 5:  # too little to compare
        return []
    for place, name, area, others in places():
        if any(a not in area for a in areas):
            continue
        for shown, plain in [("", name), *others]:
            if plain[:1] == town[0] and _sound(plain) == sound and SequenceMatcher(None, town, plain).ratio() >= 0.8:
                found.append({**place, "also": shown})
                break
    return found


def search(text: str, limit: int = 8) -> list[dict]:
    """Towns matching 'name' or 'name, state': exact names first, then beginnings, then later words.

    Half-typed older names (Bangal...) are matched for India only; abroad they bring up too many obscure ones.
    """
    town, *areas = [_plain(part) for part in text.split(",")]
    if len(town) < 2:
        return []
    tiers: tuple[list, list, list] = ([], [], [])
    for place, name, area, others in places():
        if any(a not in area for a in areas):
            continue
        if name.startswith(town):
            tiers[0 if name == town else 1].append({**place, "also": ""})
        elif also := next((n for n, plain in others if plain == town), None):
            tiers[0].append({**place, "also": also})
        elif place["timezone"] == "Asia/Kolkata" and (began := [n for n, plain in others if plain.startswith(town)]):
            # Show the fullest one-word spelling: Bangalore rather than Bangalor
            tiers[1].append({**place, "also": max(began, key=lambda n: (" " not in n, len(n)))})
        elif f" {town}" in name:
            tiers[2].append({**place, "also": ""})
    return [p for tier in tiers for p in tier][:limit] or _misspelt(town, areas)[:limit]
