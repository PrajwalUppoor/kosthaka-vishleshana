"""Offline town search. The list comes from GeoNames (CC BY 4.0) and is built by tools/build_places.py."""
import gzip
import unicodedata
from functools import cache
from pathlib import Path

LIST = Path(__file__).with_name("places.tsv.gz")


def _plain(text: str) -> str:
    """Lower case without accents, so 'Zurich' finds 'Zürich'."""
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold()) if not unicodedata.combining(c)).strip()


@cache
def _places() -> list[tuple]:
    """Largest first: (place, name, area, other names), the last three ready for comparison."""
    out = []
    for line in gzip.decompress(LIST.read_bytes()).decode().split("\n"):
        name, area, lat, lon, zone, others = line.split("\t")
        place = {"name": f"{name}, {area}" if area else name, "town": name, "area": area,
                 "lat": float(lat), "lon": float(lon), "timezone": zone}
        out.append((place, _plain(name), _plain(area), [(n, _plain(n)) for n in others.split(",") if n]))
    return out


def search(text: str, limit: int = 8) -> list[dict]:
    """Towns matching 'name' or 'name, state': exact names first, then beginnings, then later words.

    Half-typed older names (Bangal...) are matched for India only; abroad they bring up too many obscure ones.
    """
    town, *areas = [_plain(part) for part in text.split(",")]
    if len(town) < 2:
        return []
    tiers: tuple[list, list, list] = ([], [], [])
    for place, name, area, others in _places():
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
    return [p for tier in tiers for p in tier][:limit]
