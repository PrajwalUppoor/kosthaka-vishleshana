"""Copies people from the written BPHS_*.md reports into the private library. Safe to run again.

Usage: python -m jyotish.importer <folder>
"""
import sys
from pathlib import Path

from .report_parser import find_reports, parse_report
from .storage.people import LOCAL_OWNER, PeopleRepository, Person, SqlitePeople, default_path


def import_reports(folder: Path, repo: PeopleRepository, owner: str = LOCAL_OWNER) -> list[Person]:
    known = {(p.birth_local, round(p.lat, 3), round(p.lon, 3)) for p in repo.list(owner)}
    added = []
    for path in find_reports(folder):
        r = parse_report(path)
        key = (r.local.isoformat(), round(r.lat, 3), round(r.lon, 3))
        if key in known:
            continue
        known.add(key)
        added.append(repo.add(owner, Person(
            name=f"{r.gender} native, {r.local:%d %b %Y}", gender=r.gender, birth_local=r.local.isoformat(),
            place=r.place, lat=r.lat, lon=r.lon, timezone="Asia/Kolkata", tz_offset=r.tz_offset,
            notes=f"{r.place_note}Imported from {path.name}")))
    return added


if __name__ == "__main__":
    people = import_reports(Path(sys.argv[1]), SqlitePeople(default_path()))
    print(f"Imported {len(people)} people into {default_path()}")
