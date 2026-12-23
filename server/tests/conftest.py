import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1]))

from jyotish.calc.chart import Birth, compute_chart  # noqa: E402
from jyotish.report_parser import find_reports, parse_report  # noqa: E402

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
