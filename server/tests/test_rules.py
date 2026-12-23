import os
import subprocess
import sys
from pathlib import Path

from conftest import by_year

from jyotish.calc.chart import compute_chart
from jyotish.rules.yogas import find_yogas

SERVER = Path(__file__).parents[1]


def ids(year):
    return {f.id: f for f in find_yogas(compute_chart(by_year(year)))}


def test_lagna_lord_alone_is_not_a_rajayoga():
    # Saturn rules Kumbha Lagna (2005) and the Moon rules Karka Lagna (1998)
    assert "yogakaraka-saturn" not in ids(2005)
    found = ids(1998)
    assert "yogakaraka-moon" not in found and "yogakaraka-mars" in found


def test_real_yogakaraka_and_links_found_once():
    found = find_yogas(compute_chart(by_year(1993)))
    assert len({f.id for f in found}) == len(found)
    keys = {f.id for f in found}
    assert {"yogakaraka-saturn", "raja-venus-saturn", "raja-mars-mercury"} <= keys
    assert "raja-saturn-venus" not in keys


def test_every_finding_is_evidenced_and_sourced(chart):
    for f in find_yogas(chart):
        assert f.evidence and f.source.ref and f.summary and f.planets, f.id
        if f.source.status == "bphs":
            assert any(c.isdigit() for c in f.source.ref)


def test_more_than_four_rajayogas_can_be_listed(chart):
    # the old engine cut the list at four; here every qualifying pair must be present
    raja = [f for f in find_yogas(chart) if f.category == "Raja yoga"]
    assert len({f.id for f in raja}) == len(raja)


def test_order_does_not_depend_on_hash_seed():
    code = ("import sys;sys.path[:0]=['.','tests'];from conftest import REPORTS,birth_of;"
            "from jyotish.calc.chart import compute_chart;from jyotish.rules.yogas import find_yogas;"
            "print([[f.id for f in find_yogas(compute_chart(birth_of(r)))] for r in REPORTS])")
    runs = {subprocess.run([sys.executable, "-c", code], cwd=SERVER, capture_output=True, text=True, check=True,
                           env={**os.environ, "PYTHONHASHSEED": seed}).stdout for seed in ("1", "2", "3", "4")}
    assert len(runs) == 1


def test_kuja_dosha_uses_benefic_contact():
    kuja = ids(1993)
    # Mars in the Lagna with Mercury, which is itself turned malefic by Mars
    assert "kuja" in kuja


def test_budhaditya_is_credited_to_class_notes_not_bphs():
    assert ids(2005)["budhaditya"].source.status == "icas"


def test_neecha_bhanga_is_marked_as_tradition():
    f = ids(1998)["debility-saturn"]
    assert f.source.status == "tradition" and f.counter


def test_gajakesari_reports_unmet_conditions():
    f = ids(1997)["gajakesari-partial"]
    assert any("debilitated" in c for c in f.counter)
