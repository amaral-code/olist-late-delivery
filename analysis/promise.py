"""Would a delivery date set by route keep more promises than the date Olist gave?

Walk-forward: each week's dates use only orders already delivered before that week began.
"""

import numpy as np
import pandas as pd

QUANTILE = 0.95
HISTORY = 120  # days of past orders
SETTLE = 30  # the newest orders are left out: only the fast ones have been delivered
MIN_ORDERS = 50
START = "2017-05-01"
BANDS = [-1, 50, 150, 400, 700, 1000, 1500, 2500, 5000]


def dates_for_week(history: pd.DataFrame, week: pd.DataFrame, quantile: float = QUANTILE) -> np.ndarray:
    """Days to promise: the route's quantile, else the state's, else the country's."""
    route = history.groupby(["state", "band"]).delivery_days.agg(["size", lambda s: s.quantile(quantile)])
    route.columns = ["n", "q"]
    state = history.groupby("state").delivery_days.quantile(quantile)
    out = route.q.where(route.n >= MIN_ORDERS).reindex(pd.MultiIndex.from_frame(week[["state", "band"]])).to_numpy()
    out = np.where(np.isnan(out), state.reindex(week.state).to_numpy(), out)
    return np.ceil(np.where(np.isnan(out), history.delivery_days.quantile(quantile), out))


def simulate(df: pd.DataFrame, quantile: float = QUANTILE) -> pd.DataFrame:
    df = df.dropna(subset=["distance_km"]).copy()
    df["band"] = pd.cut(df.distance_km, BANDS).astype(str)
    df["week"] = df.purchased_at.dt.to_period("W").dt.start_time
    weeks = []
    for start, week in df[df.purchased_at >= START].groupby("week"):
        past = df[(df.delivered_at < start) & (df.purchased_at >= start - pd.Timedelta(days=HISTORY))
                  & (df.purchased_at < start - pd.Timedelta(days=SETTLE))]
        weeks.append(week.assign(new_promise=dates_for_week(past, week, quantile)))
    out = pd.concat(weeks)
    out["late_new"] = (out.delivery_days > out.new_promise).astype(int)
    return out


def summary(sim: pd.DataFrame, by: str) -> pd.DataFrame:
    return sim.groupby(by).agg(orders=("late", "size"), late_now=("late", "mean"), late_new=("late_new", "mean"),
                               promised_now=("promised_days", "mean"), promised_new=("new_promise", "mean")).reset_index()


def targeted(sim: pd.DataFrame, one_star_effect: float, cut: float = 0.10, min_orders: int = 1000) -> dict:
    """The recommendation: change the date only in states that break it most and have volume to measure."""
    s = summary(sim, "state")
    chosen = s[(s.late_now >= cut) & (s.orders >= min_orders)].sort_values("late_now", ascending=False)
    part = sim[sim.state.isin(chosen.state)]
    avoided = int(part.late.sum() - part.late_new.sum())
    return {"states": chosen.state.tolist(), "orders": len(part), "late_now": float(part.late.mean()), "late_new": float(part.late_new.mean()),
            "days_added": float((part.new_promise - part.promised_days).mean()), "late_avoided": avoided,
            "share_of_all_late": float(avoided / sim.late.sum()), "one_star_avoided": round(avoided * one_star_effect)}
