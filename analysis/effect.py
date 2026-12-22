"""How much does a late delivery change the review score?

Three estimates of the same quantity, from the simplest to the most careful:
the raw difference, a regression with controls, and a comparison inside groups of similar orders.
"""

import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

from analysis.data import CONTROLS

STRATA = ["state", "month", "distance_band", "price_band"]
BINS = [-np.inf, -15, -8, -4, -1, 0, 1, 2, 3, 4, 5, 6, 10, 20, np.inf]
LABELS = ["15+ early", "8-14 early", "4-7 early", "1-3 early", "on the day", "1 late", "2 late", "3 late", "4 late",
          "5 late", "6 late", "7-10 late", "11-20 late", "21+ late"]


def ols(df: pd.DataFrame, formula: str):
    """Errors are clustered by seller: orders of one seller share its delays."""
    groups = df.seller_key.astype("category").cat.codes
    return smf.ols(formula, df).fit(cov_type="cluster", cov_kwds={"groups": groups})


def estimate(model, name: str) -> dict:
    low, high = model.conf_int().loc[name]
    return {"effect": float(model.params[name]), "low": float(low), "high": float(high)}


def add_strata(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["distance_band"] = pd.cut(df.distance_km, [-1, 100, 400, 800, 1500, 5000]).astype(str)
    df["price_band"] = pd.qcut(df.price, 3, labels=["low", "mid", "high"]).astype(str)
    return df


def within_strata(df: pd.DataFrame, outcome: str) -> tuple[float, float]:
    """Late minus on time inside each group, weighted by the late orders. Also the share of late orders matched."""
    g = df.groupby([*STRATA, "late"], observed=True)[outcome].agg(["sum", "count"]).unstack("late", fill_value=0)
    n0, n1 = g["count"][0].to_numpy(float), g["count"][1].to_numpy(float)
    ok = (n0 > 0) & (n1 > 0)
    diff = g["sum"][1].to_numpy(float)[ok] / n1[ok] - g["sum"][0].to_numpy(float)[ok] / n0[ok]
    return float(np.average(diff, weights=n1[ok])), float(n1[ok].sum() / n1.sum())


def bootstrap(df: pd.DataFrame, outcome: str, rounds: int = 200, seed: int = 7) -> tuple[float, float]:
    """95% interval drawing whole sellers, not orders."""
    rng = np.random.default_rng(seed)
    codes, sellers = pd.factorize(df.seller_key, sort=True)
    small = df[[*STRATA, "late", outcome]].copy()
    keys = small.groupby(STRATA, observed=True).ngroup().to_numpy()
    y, late, size = small[outcome].to_numpy(), small.late.to_numpy().astype(bool), keys.max() + 1
    draws = []
    for _ in range(rounds):
        w = np.bincount(rng.integers(0, len(sellers), len(sellers)), minlength=len(sellers))[codes].astype(float)
        n1, n0 = np.bincount(keys, w * late, size), np.bincount(keys, w * ~late, size)
        s1, s0 = np.bincount(keys, w * late * y, size), np.bincount(keys, w * ~late * y, size)
        ok = (n1 > 0) & (n0 > 0)
        draws.append(np.average(s1[ok] / n1[ok] - s0[ok] / n0[ok], weights=n1[ok]))
    low, high = np.percentile(draws, [2.5, 97.5])
    return float(low), float(high)


def e_value(risk_ratio: float) -> float:
    """How strong a hidden cause would have to be, with both delay and score, to explain the whole effect."""
    return risk_ratio + np.sqrt(risk_ratio * (risk_ratio - 1))


def late_effect(df: pd.DataFrame) -> dict:
    df = add_strata(df.dropna(subset=["score"]))
    out = {}
    for outcome in ("score", "one_star"):
        matched, share = within_strata(df, outcome)
        low, high = bootstrap(df, outcome)
        out[outcome] = {
            "raw": estimate(ols(df, f"{outcome} ~ late"), "late"),
            "regression": estimate(ols(df, f"{outcome} ~ late + {CONTROLS}"), "late"),
            "similar_orders": {"effect": matched, "low": low, "high": high},
            "late_orders_matched": share,
        }
    base = float(df[df.late == 0].one_star.mean())
    out["e_value"] = float(e_value((base + out["one_star"]["regression"]["effect"]) / base))
    out["orders"] = len(df)
    return out


def dose(df: pd.DataFrame) -> pd.DataFrame:
    """Score by days early or late, against orders that arrived 8 to 14 days early."""
    df = df.dropna(subset=["score"]).copy()
    # pd.cut is closed on the right: (-8, -4] holds 4 to 7 days early
    df["bucket"] = pd.cut(df.days_late, BINS, labels=LABELS).astype(str)
    model = ols(df, f"score ~ C(bucket, Treatment('8-14 early')) + {CONTROLS}")
    ci = model.conf_int()
    rows = []
    for label in LABELS:
        name = f"C(bucket, Treatment('8-14 early'))[T.{label}]"
        part = df[df.bucket == label]
        effect, low, high = (model.params[name], *ci.loc[name]) if name in model.params else (0.0, 0.0, 0.0)
        rows.append((label, len(part), part.score.mean(), effect, low, high))
    return pd.DataFrame(rows, columns=["bucket", "orders", "score", "effect", "low", "high"])


def speed_when_on_time(df: pd.DataFrame) -> dict:
    """Effect of one more day in transit when the promise was kept: this is what faster freight buys."""
    ok = df[df.late == 0].dropna(subset=["score"])
    return estimate(ols(ok, f"score ~ delivery_days + {CONTROLS}"), "delivery_days")


def survey_timing(df: pd.DataFrame) -> dict:
    """Late orders split by whether the customer answered before or after the parcel arrived."""
    late = df[(df.late == 1) & df.score.notna()]
    before = late.answered_before_delivery.astype(bool)
    return {"answered_before_share": float(before.mean()), "score_before": float(late[before].score.mean()),
            "score_after": float(late[~before].score.mean()), "score_on_time": float(df[df.late == 0].score.mean())}
