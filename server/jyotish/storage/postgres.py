"""People library in PostgreSQL, such as a Supabase project. Used only when JYOTISH_DATABASE_URL is set.

The tables come from supabase/migrations, which Supabase applies on each push. Nothing here changes them.
"""
import re
import uuid
from dataclasses import asdict, replace
from urllib.parse import quote

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo
from psycopg.rows import class_row
from psycopg_pool import ConnectionPool

from .people import FIELDS, LibraryNotSetUp, LibraryUnavailable, Person, now

_COLUMNS = ", ".join(FIELDS)
_LOCAL = ("localhost", "127.0.0.1", "::1")


def _with_safe_password(url: str) -> str:
    """Encodes a password pasted as it is. Symbols such as @ / # would otherwise cut the address in the wrong place."""
    parts = re.fullmatch(r"(postgres(?:ql)?://[^:/@]+:)(.*)(@[^@]+)", url)
    if not parts:
        return url
    start, password, rest = parts.groups()
    encoded = re.fullmatch(r"(?:[^%@/?#\[\]:\s]|%[0-9A-Fa-f]{2})*", password)
    return url if encoded else start + quote(password, safe="") + rest


def connection_text(url: str) -> str:
    """The address with encryption required, unless it is this computer or the address already asks for more."""
    given = conninfo_to_dict(_with_safe_password(url))
    if not given.get("host"):
        raise ValueError("no host name")
    if given["host"] not in _LOCAL and given.get("sslmode") not in ("verify-ca", "verify-full"):
        given["sslmode"] = "require"
    return make_conninfo(**{"connect_timeout": 8, "application_name": "jyotish", **given})


class PostgresPeople:
    def __init__(self, url: str, wait: float = 10):
        # prepare_threshold: Supabase's transaction pooler cannot keep prepared statements
        self._pool = ConnectionPool(connection_text(url), min_size=0, max_size=4, timeout=wait, reconnect_timeout=wait,
                                    max_idle=240, check=ConnectionPool.check_connection, open=True,
                                    kwargs={"prepare_threshold": None})

    def close(self) -> None:
        self._pool.close()

    def _run(self, work):
        """Connects only when asked, so the app still starts and can explain itself while the database is paused."""
        try:
            with self._pool.connection() as db:
                return work(db)
        except (psycopg.errors.UndefinedTable, psycopg.errors.InvalidSchemaName) as error:
            raise LibraryNotSetUp from error
        except psycopg.OperationalError as error:
            raise LibraryUnavailable from error

    def execute(self, sql: str, args: tuple = ()) -> list[tuple]:
        def work(db):
            cursor = db.execute(sql, args)
            return cursor.fetchall() if cursor.description else []
        return self._run(work)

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
