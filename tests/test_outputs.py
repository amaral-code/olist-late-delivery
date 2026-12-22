"""What is published must be what was calculated: README, dashboard and Power BI against results/."""

import json
import re
from pathlib import Path

import pandas as pd
import pytest

from dashboard.build import build as dashboard
from powerbi.build import MEASURES, NAME, TABLES

ROOT = Path(__file__).resolve().parents[1]
N = json.loads((ROOT / "results/numbers.json").read_text(encoding="utf-8"))
README = (ROOT / "README.md").read_text(encoding="utf-8")


def test_dashboard_file_is_current():
    assert json.loads((ROOT / "dashboard/data.json").read_text(encoding="utf-8")) == json.loads(json.dumps(dashboard()))


@pytest.mark.parametrize("text", [
    f"{N['delivered_orders']:,}", f"{N['late_orders']:,}", f"{N['late_rate']:.1%}",
    f"{-N['late_effect']['score']['regression']['effect']:.2f}", f"{-N['speed_when_on_time']['effect']:.3f}",
    f"{N['repurchase']['rate_on_time']:.2%}", f"{N['repurchase']['rate_late']:.2%}", f"R$ {N['repurchase']['lost_total_worst_case']:,.0f}",
    f"{N['promise_targeted']['late_avoided']}", f"{N['promise_targeted']['late_now']:.1%}", f"{N['promise_targeted']['late_new']:.1%}", f"{N['survey_timing']['answered_before_share']:.0%}",
])
def test_readme_numbers_come_from_the_results(text):
    assert text in README


def test_power_bi_tables_match_the_results():
    f = pd.read_csv(ROOT / "powerbi/data/Deliveries.csv")
    assert list(f.columns) == list(TABLES["Deliveries"]["columns"])
    assert f.Orders.sum() == N["delivered_orders"]
    assert f["Late orders"].sum() == N["late_orders"]
    assert f["Goods value"].sum() == pytest.approx(N["goods_value"], abs=1)
    assert not f.duplicated(["Month", "State", "Category"]).any()
    assert set(f.State) == set(pd.read_csv(ROOT / "powerbi/data/States.csv").State)


def test_every_visual_uses_a_field_that_exists():
    known = {f"{t}.{c}" for t, spec in TABLES.items() for c in spec["columns"]} | {f"Measures.{m[0]}" for m in MEASURES}
    used = set()
    for path in (ROOT / f"powerbi/{NAME}.Report/definition/pages").rglob("visual.json"):
        used |= set(re.findall(r'"queryRef": "([^"]+)"', path.read_text(encoding="utf-8")))
    assert used and used <= known


def test_every_measure_uses_a_column_that_exists():
    for name, dax, *_ in MEASURES:
        for table, column in re.findall(r"(\w+)\[([^\]]+)\]", dax):
            assert column in TABLES[table]["columns"], name
