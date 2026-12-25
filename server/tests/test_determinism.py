"""The same birth and date must always give the same answer, whatever process or thread works it out."""
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from celebrities import EXAMPLES

from jyotish.calc.chart import compute_chart

SERVER = Path(__file__).parents[1]
EVERYTHING = """
import sys
sys.path[:0] = ['.', 'tests']
from datetime import date
from celebrities import EXAMPLES
from jyotish.agent.agent import answer
from jyotish.calc.chart import compute_chart
from jyotish.calc.dasha import dasha_tree
from jyotish.calc.sensitivity import sensitivity
from jyotish.calc.vimsopaka import vimsopaka
from jyotish.reading.builder import build_reading
from jyotish.reading.day_reading import read_day
from jyotish.reading.layers import read_layers
from jyotish.reading.life import build_life
from jyotish.reading.varga_reading import read_vargas
from jyotish.rules.matching import compare
charts = []
for e in list(EXAMPLES.values())[:6]:
    chart = compute_chart(e.birth)
    charts.append(chart)
    reading = build_reading(chart, dasha_tree(chart, e.birth), date(2026, 1, 1), e.gender)
    day = read_day(chart, dasha_tree(chart, e.birth), date(2026, 1, 1), 5.5)
    print(ascii((chart, reading, read_layers(chart, dasha_tree(chart, e.birth), day), build_life(chart, dasha_tree(chart, e.birth), reading, e.birth.local.date()), read_vargas(chart),
                 vimsopaka(chart), day,
                 [answer(q, chart, dasha_tree(chart, e.birth), date(2026, 1, 1), e.birth.local.date(), 5.5) for q in ('When will I get a job?', 'mariage', 'who am i')])))
print(ascii((sensitivity(e.birth), compare(charts[0], charts[1], date(2026, 1, 1)))))
"""


def test_separate_runs_agree_word_for_word():
    # Python orders sets of words differently for each hash seed, so an unordered step would show here
    runs = [subprocess.run([sys.executable, "-c", EVERYTHING], cwd=SERVER, capture_output=True, check=True,
                           env={**os.environ, "PYTHONHASHSEED": seed}).stdout for seed in ("0", "1", "2", "3")]
    assert len(runs[0]) > 50_000 and len(set(runs)) == 1


def test_charts_worked_out_at_the_same_time_do_not_disturb_each_other():
    births = [e.birth for e in EXAMPLES.values()] * 4
    alone = [compute_chart(b) for b in births]
    with ThreadPoolExecutor(8) as pool:
        assert list(pool.map(compute_chart, births)) == alone
