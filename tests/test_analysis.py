"""The estimators are checked on made-up orders whose true effect is known."""

import numpy as np
import pandas as pd
import pytest

from analysis import effect, promise, repurchase
from analysis.data import with_controls
from extract.kaggle import FILES, problems

TRUE_EFFECT = -1.5


@pytest.fixture(scope="module")
def orders() -> pd.DataFrame:
    """RJ is late more often AND scores lower for another reason, so the raw difference is wrong on purpose."""
    rng = np.random.default_rng(1)
    n = 12000
    state = rng.choice(["SP", "RJ"], n)
    rj = state == "RJ"
    late = rng.random(n) < np.where(rj, 0.4, 0.05)
    day = pd.Timestamp("2017-01-01") + pd.to_timedelta(rng.integers(0, 500, n), unit="D")
    promised = np.full(n, 20.0)
    days = np.where(late, 24.0, 10.0)
    return with_controls(pd.DataFrame({
        "order_id": [f"o{i}" for i in range(n)], "seller_key": rng.integers(0, 200, n).astype(str), "purchased_at": day,
        "delivered_at": day + pd.to_timedelta(days, unit="D"), "state": state, "seller_state": "SP", "category": rng.choice(["toys", "baby"], n),
        "payment_type": rng.choice(["card", "slip"], n), "items": rng.integers(1, 4, n).astype(float), "price": rng.uniform(20, 200, n), "freight": rng.uniform(5, 40, n),
        "weight_kg": rng.uniform(0.1, 5, n), "distance_km": rng.uniform(10, 900, n), "promised_days": promised + rng.integers(0, 3, n), "delivery_days": days,
        "late": late.astype(int), "days_late": days - promised, "score": 4.5 + TRUE_EFFECT * late - 1.0 * rj + rng.normal(0, 0.3, n)}))


def test_controls_recover_the_planted_effect(orders):
    raw = effect.estimate(effect.ols(orders, "score ~ late"), "late")["effect"]
    controlled = effect.estimate(effect.ols(orders, "score ~ late + C(state)"), "late")
    matched, share = effect.within_strata(effect.add_strata(orders), "score")
    assert raw < TRUE_EFFECT - 0.2
    assert controlled["low"] < TRUE_EFFECT < controlled["high"]
    assert matched == pytest.approx(TRUE_EFFECT, abs=0.05)
    assert share > 0.9


def test_bootstrap_interval_holds_the_estimate(orders):
    df = effect.add_strata(orders)
    low, high = effect.bootstrap(df, "score", rounds=60)
    assert low < effect.within_strata(df, "score")[0] < high


def test_e_value_known_case():
    # VanderWeele and Ding (2017): a risk ratio of 3.9 gives 7.26
    assert effect.e_value(3.9) == pytest.approx(7.26, abs=0.01)


def test_buckets_cover_every_day_once():
    days = pd.Series([-15, -14, -8, -7, -4, -3, -1, 0, 1, 6, 7, 10, 11, 20, 21])
    got = pd.cut(days, effect.BINS, labels=effect.LABELS).astype(str).tolist()
    assert got == ["15+ early", "8-14 early", "8-14 early", "4-7 early", "4-7 early", "1-3 early", "1-3 early", "on the day", "1 late", "6 late",
                   "7-10 late", "7-10 late", "11-20 late", "11-20 late", "21+ late"]


def test_repeat_purchase_needs_the_full_window():
    t = pd.Timestamp("2017-01-01")
    df = pd.DataFrame({"order_number": [1, 1, 1, 2], "days_observed": [400, 400, 100, 400], "delivered_at": [t] * 4,
                       "next_order_at": [t + pd.Timedelta(days=180), t + pd.Timedelta(days=181), t + pd.Timedelta(days=5), t + pd.Timedelta(days=5)]})
    assert repurchase.first_orders(df).repeat.tolist() == [1.0, 0.0]


def test_lost_value_is_late_orders_times_rate_times_ticket():
    df = pd.DataFrame({"state": ["SP"] * 4, "late": [1, 1, 0, 0], "price": [100.0] * 4, "days_late": [2, 3, -1, 0]})
    out = repurchase.value(df, {"regression": {"effect": -0.01, "low": -0.02}}).iloc[0]
    assert out.lost == pytest.approx(2 * 0.01 * 100)
    assert out.lost_worst_case == pytest.approx(4)
    assert out.days_late == 5


def test_promise_never_uses_the_future(orders):
    """Changing every delivery after a date must not change the dates promised before it."""
    cut = pd.Timestamp("2017-09-04")  # a Monday
    changed = orders.copy()
    later = changed.delivered_at >= cut
    changed.loc[later, "delivery_days"] = 90.0
    a, b = promise.simulate(orders), promise.simulate(changed)
    before = a.week <= cut
    assert before.sum() > 1000
    assert (a[before].new_promise.to_numpy() == b[before].new_promise.to_numpy()).all()


def test_wrong_download_is_reported():
    assert problems(dict(FILES)) == []
    assert problems({**FILES, "olist_orders_dataset.csv": 10}) == ["olist_orders_dataset.csv: 10 bytes, expected 17654914"]
    assert "missing olist_orders_dataset.csv" in problems({k: v for k, v in FILES.items() if k != "olist_orders_dataset.csv"})
