"""People library in PostgreSQL, such as a Supabase project. Used only when JYOTISH_DATABASE_URL is set."""
import uuid
from dataclasses import asdict, replace
from threading import Lock

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.rows import class_row
from psycopg_pool import ConnectionPool

from .people import FIELDS, LibraryUnavailable, Person, now

# A schema of its own: Supabase can publish tables in "public" through its web API, and these are birth details.
# Row security with no policies also shuts out every role except the owner, which is the one this app signs in as.
_MIGRATIONS = [
    """CREATE TABLE jyotish.people (
         id TEXT PRIMARY KEY, owner TEXT NOT NULL, name TEXT NOT NULL, gender TEXT NOT NULL,
         birth_local TEXT NOT NULL, place TEXT NOT NULL,
         lat DOUBLE PRECISION NOT NULL, lon DOUBLE PRECISION NOT NULL,
         timezone TEXT NOT NULL, tz_offset DOUBLE PRECISION NOT NULL, notes TEXT NOT NULL,
         created_at TEXT NOT NULL, updated_at TEXT NOT NULL);
       CREATE INDEX people_owner ON jyotish.people (owner, name);
       ALTER TABLE jyotish.people ENABLE ROW LEVEL SECURITY""",
]
_COLUMNS = ", ".join(FIELDS)
_LOCAL = ("localhost", "127.0.0.1", "::1")


def connection_text(url: str) -> str:
    """The address with encryption required, unless it is this computer or the address already asks for more."""
    given = conninfo_to_dict(url)
    if not given.get("host"):
        raise ValueError("no host name")
    if given["host"] not in _LOCAL and given.get("sslmode") not in ("verify-ca", "verify-full"):
        given["sslmode"] = "require"
    return make_conninfo(**{"connect_timeout": 8, "application_name": "jyotish", **given})


class PostgresPeople:
    def __init__(self, url: str, wait: float = 10):
        # prepare_threshold: Supabase's transaction pooler cannot keep prepared statements
        self._pool = ConnectionPool(connection_text(url), min_size=0, max_size=4, timeout=wait, reconnect_timeout=wait,
                                    max_idle=240, check=ConnectionPool.check_connection, open=False,
                                    kwargs={"prepare_threshold": None})
        self._ready, self._lock = False, Lock()

    def close(self) -> None:
        self._pool.close()

    def _run(self, work):
        """Connects on first use, so the app still starts and can explain itself while the database is paused."""
        try:
            with self._lock:
                if not self._ready:
                    self._pool.open()
                    with self._pool.connection() as db:
                        self._migrate(db)
                    self._ready = True
            with self._pool.connection() as db:
                return work(db)
        except psycopg.OperationalError as error:
            raise LibraryUnavailable from error

    @staticmethod
    def _migrate(db: psycopg.Connection) -> None:
        db.execute("SELECT pg_advisory_xact_lock(7205759)")  # two copies may start together during a deploy
        db.execute("CREATE SCHEMA IF NOT EXISTS jyotish")
        db.execute("CREATE TABLE IF NOT EXISTS jyotish.version (number INTEGER NOT NULL)")
        db.execute("ALTER TABLE jyotish.version ENABLE ROW LEVEL SECURITY")
        done = db.execute("SELECT coalesce(max(number), 0) FROM jyotish.version").fetchone()[0]
        for number, script in enumerate(_MIGRATIONS[done:], done + 1):
            db.execute(script)
            db.execute("INSERT INTO jyotish.version VALUES (%s)", (number,))

    def _query(self, sql: str, args) -> list[Person]:
        return self._run(lambda db: db.cursor(row_factory=class_row(Person)).execute(sql, args).fetchall())

    def list(self, owner: str) -> list[Person]:
        return self._query(f'SELECT {_COLUMNS} FROM jyotish.people WHERE owner = %s ORDER BY lower(name) COLLATE "C", id', (owner,))

    def get(self, owner: str, person_id: str) -> Person | None:
        return next(iter(self._query(f"SELECT {_COLUMNS} FROM jyotish.people WHERE owner = %s AND id = %s", (owner, person_id))), None)

    def add(self, owner: str, person: Person) -> Person:
        at = now()
        person = replace(person, id=uuid.uuid4().hex, created_at=at, updated_at=at)
        values = ", ".join(f"%({f})s" for f in ("owner", *FIELDS))
        return self._query(f"INSERT INTO jyotish.people (owner, {_COLUMNS}) VALUES ({values}) RETURNING {_COLUMNS}",
                           {"owner": owner, **asdict(person)})[0]

    def update(self, owner: str, person_id: str, person: Person) -> Person | None:
        changes = ", ".join(f"{f} = %({f})s" for f in FIELDS if f not in ("id", "created_at"))
        values = {**asdict(replace(person, updated_at=now())), "id": person_id, "owner": owner}
        return next(iter(self._query(f"UPDATE jyotish.people SET {changes} WHERE owner = %(owner)s AND id = %(id)s "
                                     f"RETURNING {_COLUMNS}", values)), None)

    def delete(self, owner: str, person_id: str) -> bool:
        return self._run(lambda db: db.execute("DELETE FROM jyotish.people WHERE owner = %s AND id = %s",
                                               (owner, person_id)).rowcount) > 0
