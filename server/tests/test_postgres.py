"""The hosted library: private, encrypted, fed by the Supabase migrations, and able to explain itself when it is away."""
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import psycopg
import pytest
from conftest import migrate
from fastapi.testclient import TestClient
from psycopg.conninfo import conninfo_to_dict

from jyotish import __main__ as launcher
from jyotish.api.app import create_app
from jyotish.storage.library import check_library_is_kept, open_library
from jyotish.storage.people import Person, SqlitePeople
from jyotish.storage.postgres import PostgresPeople, connection_text

A = Person(name="ಕನ್ನಡ %s 'x'; --", gender="Other", birth_local="1990-01-01T06:07:08", place="Town, India", lat=12.971612345,
           lon=-77.594612345, timezone="Asia/Kolkata", tz_offset=5.5, notes="line one\nline two")
AWAY = "postgresql://me:secretword@127.0.0.1:1/postgres"


@pytest.fixture(autouse=True)
def clean_environment(monkeypatch):
    for name in ("JYOTISH_DATABASE_URL", "JYOTISH_DATA_DIR", "RENDER_EXTERNAL_HOSTNAME", "JYOTISH_HOST"):
        monkeypatch.delenv(name, raising=False)


def test_a_person_comes_back_exactly(repo):
    saved = repo.add("local", A)
    assert repo.get("local", saved.id) == saved
    assert (saved.name, saved.lat, saved.lon, saved.notes) == (A.name, A.lat, A.lon, A.notes)


def test_changes_need_the_right_owner_and_an_existing_person(repo):
    saved = repo.add("local", A)
    assert repo.update("other", saved.id, A) is None and repo.update("local", "missing", A) is None
    assert repo.delete("other", saved.id) is False and repo.get("local", saved.id) == saved
    changed = repo.update("local", saved.id, Person(**{**saved.__dict__, "name": "New"}))
    assert (changed.name, changed.id, changed.created_at) == ("New", saved.id, saved.created_at)
    assert repo.delete("local", saved.id) is True and repo.list("local") == []


def test_names_are_listed_without_regard_to_capitals(repo):
    for name in ("banu", "Asha", "chitra", "Deepa"):
        repo.add("local", Person(**{**A.__dict__, "name": name}))
    assert [p.name for p in repo.list("local")] == ["Asha", "banu", "chitra", "Deepa"]


def test_people_outlive_the_app_and_copies_can_start_together(postgres_url):
    first = [PostgresPeople(postgres_url) for _ in range(5)]
    with ThreadPoolExecutor(5) as pool:
        list(pool.map(lambda library: library.add("local", A), first))
    for library in first:
        library.close()
    later = PostgresPeople(postgres_url)
    assert len(later.list("local")) == 5
    later.close()


def test_migrations_keep_people_saved_by_the_early_version(postgres_url):
    library = PostgresPeople(postgres_url)
    saved = library.add("local", A)
    with psycopg.connect(postgres_url) as db:  # what the early version left behind
        db.execute("CREATE TABLE jyotish.version (number INTEGER NOT NULL)")
        db.execute("DROP TABLE jyotish.sessions, jyotish.accounts")
    migrate(postgres_url)
    assert library.list("local") == [saved]
    with psycopg.connect(postgres_url) as db:
        assert db.execute("SELECT to_regclass('jyotish.version')").fetchone()[0] is None
    library.close()


def test_missing_tables_are_explained(postgres_url, tmp_path):
    with psycopg.connect(postgres_url) as db:
        db.execute("DROP SCHEMA jyotish CASCADE")
    library = PostgresPeople(postgres_url)
    client = TestClient(create_app(library, tmp_path), base_url="http://127.0.0.1")
    reply = client.get("/api/v1/people")
    assert reply.status_code == 503 and "Deploy to production" in reply.json()["detail"]
    migrate(postgres_url)
    assert client.get("/api/v1/people").json() == []  # works without a restart once Supabase has deployed
    library.close()


def test_migration_files_are_named_as_supabase_expects():
    names = [p.name for p in (Path(__file__).parents[2] / "supabase" / "migrations").iterdir()]
    assert names and all(re.fullmatch(r"\d{14}_[a-z0-9_]+\.sql", n) for n in names)


def test_a_dropped_connection_is_replaced(postgres_url):
    library = PostgresPeople(postgres_url)
    library.add("local", A)
    with psycopg.connect(postgres_url, autocommit=True) as db:
        db.execute("SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name = 'jyotish'")
    assert len(library.list("local")) == 1
    library.close()


def test_supabase_web_roles_cannot_read_people(postgres_url):
    library = PostgresPeople(postgres_url)
    library.add("local", A)
    library.close()
    with psycopg.connect(postgres_url, autocommit=True) as db:
        for role in ("anon", "authenticated"):
            assert db.execute("SELECT has_schema_privilege(%s, 'jyotish', 'USAGE')", (role,)).fetchone()[0] is False
            assert db.execute("SELECT has_table_privilege(%s, 'jyotish.people', 'SELECT') OR "
                              "has_table_privilege(%s, 'jyotish.accounts', 'SELECT') OR has_table_privilege(%s, 'jyotish.sessions', 'SELECT')",
                              (role, role, role)).fetchone()[0] is False
        rows = db.execute("SELECT relname, relrowsecurity FROM pg_class c JOIN pg_namespace n ON n.oid = relnamespace "
                          "WHERE nspname = 'jyotish' AND relkind = 'r'").fetchall()
        assert sorted(rows) == [("accounts", True), ("people", True), ("sessions", True)]
        assert db.execute("SELECT count(*) FROM pg_tables WHERE schemaname = 'public'").fetchone()[0] == 0


@pytest.mark.parametrize("extra, mode", [("", "require"), ("?sslmode=disable", "require"), ("?sslmode=prefer", "require"),
                                         ("?sslmode=verify-full", "verify-full")])
def test_the_link_to_a_remote_database_is_always_encrypted(extra, mode):
    text = connection_text("postgresql://postgres.ref:pw@pool.example:5432/postgres" + extra)
    assert conninfo_to_dict(text)["sslmode"] == mode


@pytest.mark.parametrize("typed, meant", [("plain123", "plain123"), ("p@ss/w#rd?[1]:x", "p@ss/w#rd?[1]:x"), ("50%off", "50%off"),
                                          ("p%40ss", "p@ss"), ("a+b=c&d", "a+b=c&d"), ("a@h.example:1/x", "a@h.example:1/x")])
def test_a_password_works_as_typed_or_encoded(typed, meant):
    given = conninfo_to_dict(connection_text(f"postgresql://postgres.ref:{typed}@pool.example:5432/postgres?sslmode=verify-full"))
    assert (given["password"], given["user"], given["host"], given["port"], given["dbname"], given["sslmode"]) == (
        meant, "postgres.ref", "pool.example", "5432", "postgres", "verify-full")


def test_the_app_starts_and_explains_itself_while_the_database_is_away(tmp_path):
    (tmp_path / "index.html").write_text("<p>app</p>")
    library = PostgresPeople(AWAY, wait=1)
    client = TestClient(create_app(library, tmp_path), base_url="http://127.0.0.1")
    assert client.get("/healthz").status_code == client.get("/").status_code == 200
    reply = client.get("/api/v1/people")
    assert reply.status_code == 503 and "Supabase" in reply.json()["detail"] and "secretword" not in reply.text
    library.close()


def test_the_library_is_chosen_from_the_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    assert isinstance(open_library(), SqlitePeople)
    monkeypatch.setenv("JYOTISH_DATABASE_URL", f" {AWAY}\n")
    assert isinstance(open_library(), PostgresPeople)


@pytest.mark.parametrize("url", ["https://ref.supabase.co", "postgresql://", "mysql://u:secret@h/db"])
def test_a_wrong_address_stops_the_start_without_showing_it(monkeypatch, url):
    monkeypatch.setenv("JYOTISH_DATABASE_URL", url)
    with pytest.raises(SystemExit) as stop:
        open_library()
    assert "Session pooler" in str(stop.value) and url not in str(stop.value) and "secret" not in str(stop.value)


def test_online_it_will_not_start_without_somewhere_to_keep_people(monkeypatch, tmp_path):
    monkeypatch.setenv("RENDER_EXTERNAL_HOSTNAME", "chart.example")
    with pytest.raises(SystemExit, match="JYOTISH_DATABASE_URL"):
        launcher.main()
    monkeypatch.setenv("JYOTISH_DATA_DIR", str(tmp_path))
    check_library_is_kept()
