"""Rebuilds storage/places.tsv.gz from GeoNames files (CC BY 4.0). The app itself never downloads anything.

Put cities500.zip, admin1CodesASCII.txt, admin2Codes.txt and countryInfo.txt from
https://download.geonames.org/export/dump/ in one folder, then run:  python -I tools/build_places.py <folder>
"""
import gzip
import io
import re
import sys
import zipfile
from collections import Counter
from pathlib import Path

OUT = Path(__file__).parents[1] / "jyotish" / "storage" / "places.tsv.gz"
SMALLEST_ABROAD = 5000  # India keeps every town in the source, elsewhere only places above this population
GONE = {"PPLH", "PPLQ", "PPLW", "PPLCH"}  # historical, abandoned, destroyed
SHORT = {"United States": "USA", "United Kingdom": "UK", "United Arab Emirates": "UAE"}
OTHER_NAME = re.compile(r"[A-Z][a-z]+(?:[ '-][A-Za-z]+)*")  # plain Latin spellings, not airport codes


def table(path: Path, key: int, value: int) -> dict[str, str]:
    rows = (line.split("\t") for line in path.read_text(encoding="utf-8").splitlines() if line and line[0] != "#")
    return {r[key]: r[value] for r in rows}


def main(folder: Path) -> None:
    countries = table(folder / "countryInfo.txt", 0, 4)
    regions = table(folder / "admin1CodesASCII.txt", 0, 1)
    districts = table(folder / "admin2Codes.txt", 0, 1)
    found = []
    with zipfile.ZipFile(folder / "cities500.zip") as archive, archive.open("cities500.txt") as raw:
        for line in io.TextIOWrapper(raw, encoding="utf-8"):
            f = line.rstrip("\n").split("\t")
            country, population = f[8], int(f[14] or 0)
            if f[7] in GONE or not f[17] or (country != "IN" and population < SMALLEST_ABROAD):
                continue
            land = SHORT.get(countries[country], countries[country])
            region = regions.get(f"{country}.{f[10]}", "")
            district = districts.get(f"{country}.{f[10]}.{f[11]}", "")
            # GeoNames writes many Indian towns with accents (Rāmpur) that nobody types
            name = f[2] if country == "IN" and f[2] else f[1]
            district = district.removeprefix("District ")
            others = sorted({n for n in f[3].split(",") if len(n) > 2 and OTHER_NAME.fullmatch(n)} - {name, f[2]})
            found.append((population, name, region, district, land, f[4], f[5], f[17], ",".join(others)))
    found.sort(key=lambda p: (-p[0], p[1:]))
    same = Counter((p[1], p[2], p[4]) for p in found)
    rows, seen = [], set()
    for _, name, region, district, land, lat, lon, zone, others in found:
        # Towns that share a name and state are told apart by district
        area = [district] if same[name, region, land] > 1 else []
        parts = [part for part in dict.fromkeys([*area, region, land]) if part and part != name]
        label = ", ".join([name, *parts])
        if label in seen or len(label) > 120:
            continue
        seen.add(label)
        rows.append("\t".join([name, ", ".join(parts), f"{float(lat):.4f}", f"{float(lon):.4f}", zone, others]))
    OUT.write_bytes(gzip.compress("\n".join(rows).encode(), mtime=0))
    print(f"{len(rows)} places, {OUT.stat().st_size / 1e6:.1f} MB")


main(Path(sys.argv[1]))
