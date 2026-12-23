import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from jyotish.calc.chart import Birth, compute_chart  # noqa: E402
from jyotish.report_parser import find_reports, parse_report  # noqa: E402
from jyotish.storage.people import SqlitePeople  # noqa: E402
from jyotish.storage.postgres import PostgresPeople  # noqa: E402

PROJECT = Path(__file__).parents[3]
REPORTS = [parse_report(p) for p in find_reports(PROJECT)]


needs_reports = pytest.mark.skipif(not REPORTS, reason="the private written reports are not in this copy")


def birth_of(report) -> Birth:
    return Birth(report.local, report.tz_offset, report.lat, report.lon)


def by_year(year):
    match = [r for r in REPORTS if r.local.year == year]
    if not match:
        pytest.skip("written report not available")
    return birth_of(match[0])


@pytest.fixture(params=REPORTS, ids=lambda r: str(r.local.year))
def report(request):
    return request.param


@pytest.fixture
def chart(report):
    return compute_chart(birth_of(report))


def migrate(url):
    """Each file in one transaction, in name order, as Supabase runs them."""
    import psycopg
    for path in sorted((Path(__file__).parents[2] / "supabase" / "migrations").glob("*.sql")):
        with psycopg.connect(url) as db:
            db.execute(path.read_text(encoding="utf-8"))


@pytest.fixture
def postgres_url():
    """A throwaway PostgreSQL database holding exactly what supabase/migrations creates."""
    url = os.environ.get("JYOTISH_TEST_DATABASE_URL")
    if not url:
        pytest.skip("JYOTISH_TEST_DATABASE_URL is not set")
    import psycopg
    if psycopg.conninfo.conninfo_to_dict(url)["host"] not in ("127.0.0.1", "localhost"):
        pytest.exit("JYOTISH_TEST_DATABASE_URL must be on this computer: these tests erase it")
    with psycopg.connect(url, autocommit=True) as db:
        db.execute("DROP SCHEMA IF EXISTS jyotish CASCADE")
    migrate(url)
    return url


@pytest.fixture(params=["sqlite", "postgres"])
def repo(request, tmp_path):
    """Every library test runs on both databases, so they cannot drift apart."""
    if request.param == "sqlite":
        yield SqlitePeople(tmp_path / "library.db")
        return
    library = PostgresPeople(request.getfixturevalue("postgres_url"))
    yield library
    library.close()
