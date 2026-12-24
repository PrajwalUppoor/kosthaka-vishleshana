"""People library. The API depends on PeopleRepository, so SQLite and PostgreSQL are interchangeable."""
import os
import sqlite3
import uuid
from contextlib import closing
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Protocol

from ..calc.chart import Birth

LOCAL_OWNER = "local"  # the only owner on a home computer; online each account owns its people


@dataclass(frozen=True)
class Person:
    name: str
    gender: str
    birth_local: str      # ISO local time, no offset; only the date when the time is not known
    place: str
    lat: float
    lon: float
    timezone: str         # IANA name, or "fixed"
    tz_offset: float      # hours east of UTC on the birth date
    notes: str = ""
    id: str = ""
    created_at: str = ""
    updated_at: str = ""

    @property
    def time_known(self) -> bool:
        return "T" in self.birth_local

    @property
    def birth(self) -> Birth:
        """Noon stands in for an unknown time. Check time_known before reading anything that depends on the hour."""
        return Birth(datetime.fromisoformat(self.birth_local if self.time_known else f"{self.birth_local}T12:00:00"), self.tz_offset, self.lat, self.lon)


class LibraryUnavailable(Exception):
    """The people library cannot be reached just now."""


class LibraryNotSetUp(Exception):
    """The database answers but has no people table yet."""


class PeopleRepository(Protocol):
    def list(self, owner: str) -> list[Person]: ...
    def get(self, owner: str, person_id: str) -> Person | None: ...
    def add(self, owner: str, person: Person) -> Person: ...
    def update(self, owner: str, person_id: str, person: Person) -> Person | None: ...
    def delete(self, owner: str, person_id: str) -> bool: ...
    def execute(self, sql: str, args: tuple = ()) -> list[tuple]: ...


FIELDS = ["id", "name", "gender", "birth_local", "place", "lat", "lon", "timezone", "tz_offset", "notes",
           "created_at", "updated_at"]
_MIGRATIONS = [
    """CREATE TABLE people (
         id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL, gender TEXT NOT NULL,
         birth_local TEXT NOT NULL, place TEXT NOT NULL, lat REAL NOT NULL, lon REAL NOT NULL,
         timezone TEXT NOT NULL, tz_offset REAL NOT NULL, notes TEXT NOT NULL,
         created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
       CREATE INDEX people_owner ON people (owner, name);""",
    # Unused on a home computer. Kept in step with supabase/migrations so both databases behave alike.
    """CREATE TABLE accounts (id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL,
         recovery_hash TEXT NOT NULL, created_at TEXT NOT NULL);
       CREATE TABLE sessions (token_hash TEXT PRIMARY KEY, account_id TEXT NOT NULL, expires_at TEXT NOT NULL);
       CREATE INDEX sessions_account ON sessions (account_id);""",
]


def default_path() -> Path:
    override = os.environ.get("JYOTISH_DATA_DIR")
    base = Path(override) if override else Path(os.environ.get("LOCALAPPDATA", Path.home())) / "Jyotish"
    return base / "library.db"


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class SqlitePeople:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as db, db:
            version = db.execute("PRAGMA user_version").fetchone()[0]
            for number, script in enumerate(_MIGRATIONS[version:], version + 1):
                db.executescript(f"BEGIN; {script} PRAGMA user_version = {number}; COMMIT;")

    def _connect(self) -> sqlite3.Connection:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        return db

    def execute(self, sql: str, args: tuple = ()) -> list[tuple]:
        """Runs a statement written for PostgreSQL."""
        with closing(self._connect()) as db, db:
            return [tuple(row) for row in db.execute(sql.replace("jyotish.", "").replace("%s", "?"), args).fetchall()]

    def _query(self, sql: str, args: tuple) -> list[Person]:
        with closing(self._connect()) as db:
            return [Person(**{f: row[f] for f in FIELDS}) for row in db.execute(sql, args)]

    def _write(self, sql: str, args) -> int:
        with closing(self._connect()) as db, db:
            return db.execute(sql, args).rowcount

    def list(self, owner: str) -> list[Person]:
        return self._query("SELECT * FROM people WHERE owner = ? ORDER BY name COLLATE NOCASE, id", (owner,))

    def get(self, owner: str, person_id: str) -> Person | None:
        return next(iter(self._query("SELECT * FROM people WHERE owner = ? AND id = ?", (owner, person_id))), None)

    def add(self, owner: str, person: Person) -> Person:
        at = now()
        person = replace(person, id=uuid.uuid4().hex, created_at=at, updated_at=at)
        columns = ["owner", *FIELDS]
        self._write(f"INSERT INTO people ({', '.join(columns)}) VALUES ({', '.join(':' + c for c in columns)})",
                    {"owner": owner, **asdict(person)})
        return person

    def update(self, owner: str, person_id: str, person: Person) -> Person | None:
        fields = [f for f in FIELDS if f not in ("id", "created_at")]
        values = {**asdict(replace(person, updated_at=now())), "id": person_id, "owner": owner}
        self._write(f"UPDATE people SET {', '.join(f'{f} = :{f}' for f in fields)} WHERE owner = :owner AND id = :id", values)
        return self.get(owner, person_id)

    def delete(self, owner: str, person_id: str) -> bool:
        return self._write("DELETE FROM people WHERE owner = ? AND id = ?", (owner, person_id)) > 0
