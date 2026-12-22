"""Does a late delivery reduce the next purchase, and what is that worth?"""

import pandas as pd

from analysis.data import CONTROLS
from analysis.effect import estimate, ols

WINDOW = 180  # days after delivery


def first_orders(df: pd.DataFrame) -> pd.DataFrame:
    """First order of each person, only when the full window was observed."""
    first = df[(df.order_number == 1) & (df.days_observed >= WINDOW)].copy()
    first["repeat"] = ((first.next_order_at - first.delivered_at).dt.total_seconds() <= WINDOW * 86400).astype(float)
    return first


def effect(df: pd.DataFrame) -> dict:
    first = first_orders(df)
    rates = first.groupby("late").repeat.mean()
    return {"customers": len(first), "rate_on_time": float(rates[0]), "rate_late": float(rates[1]),
            "raw": estimate(ols(first, "repeat ~ late"), "late"),
            "regression": estimate(ols(first, f"repeat ~ late + {CONTROLS}"), "late")}


def value(df: pd.DataFrame, repeat: dict) -> pd.DataFrame:
    """Goods value lost in the window by state: late orders x lost repeat rate x average order.

    'worst case' uses the end of the interval that hurts most, so it is a ceiling, not an estimate.
    """
    g = df.groupby("state").agg(orders=("late", "size"), late_orders=("late", "sum"), late_rate=("late", "mean"),
                                average_order=("price", "mean"), days_late=("days_late", lambda s: s[s > 0].sum()))
    g["lost"] = g.late_orders * -repeat["regression"]["effect"] * g.average_order
    g["lost_worst_case"] = g.late_orders * -repeat["regression"]["low"] * g.average_order
    return g.sort_values("late_orders", ascending=False).reset_index()
