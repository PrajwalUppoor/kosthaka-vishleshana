"""Copies people from the written BPHS_*.md reports into the private library. Safe to run again.

Usage: python -m jyotish.importer <folder> [username]
The username says whose account to fill in the online database. At home there are no accounts, so leave it out.
"""
import os
import sys
from pathlib import Path

from .report_parser import find_reports, parse_report
from .storage.accounts import Accounts
from .storage.library import open_library
from .storage.people import LOCAL_OWNER, PeopleRepository, Person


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


def owner_for(repo: PeopleRepository, username: str | None, online: bool) -> str:
    if bool(username) != online:
        sys.exit("Give the username whose account should hold these people" if online
                 else "There are no accounts at home: leave out the username")
    if not online:
        return LOCAL_OWNER
    account = Accounts(repo).find(username)
    return account.id if account else sys.exit(f"There is no account called {username}")


if __name__ == "__main__":
    library = open_library()
    owner = owner_for(library, sys.argv[2] if len(sys.argv) > 2 else None, bool(os.environ.get("JYOTISH_DATABASE_URL")))
    print(f"Imported {len(import_reports(Path(sys.argv[1]), library, owner))} people")
