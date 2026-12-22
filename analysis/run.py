"""Runs every analysis and writes results/ (tables, numbers) and the dashboard data."""

import json

import pandas as pd

from analysis import effect, promise, repurchase
from analysis.data import ROOT, delivered, for_models

RESULTS = ROOT / "results"


def calculate(df: pd.DataFrame) -> tuple[dict, dict[str, pd.DataFrame]]:
    m = for_models(df)
    late = effect.late_effect(m)
    repeat = repurchase.effect(m)
    sim = promise.simulate(df)
    numbers = {
        "delivered_orders": len(df),
        "used_in_models": len(m),
        "first_day": str(df.purchased_at.min().date()),
        "last_day": str(df.purchased_at.max().date()),
        "late_orders": int(df.late.sum()),
        "late_rate": float(df.late.mean()),
        "goods_value": float(df.price.sum()),
        "late_effect": late,
        "speed_when_on_time": effect.speed_when_on_time(m),
        "survey_timing": effect.survey_timing(df),
        "late_when_seller_ships_late": float(df[df.seller_shipped_late == True].late.mean()),  # noqa: E712
        "late_when_seller_ships_on_time": float(df[df.seller_shipped_late == False].late.mean()),  # noqa: E712
        "late_orders_with_seller_late": float(df[df.late == 1].seller_shipped_late.mean()),
        "repurchase": repeat,
        "promise_all": {k: float(v) for k, v in promise.summary(sim.assign(all="all"), "all").iloc[0].items() if k != "all"},
        "promise_targeted": promise.targeted(sim, late["one_star"]["regression"]["effect"]),
    }
    value = repurchase.value(df, repeat)
    numbers["repurchase"]["lost_total"] = float(value.lost.sum())
    numbers["repurchase"]["lost_total_worst_case"] = float(value.lost_worst_case.sum())
    category = (df.groupby("category").agg(orders=("late", "size"), late_rate=("late", "mean"), score=("score", "mean"))
                .query("orders >= 1000").sort_values(["late_rate", "category"], ascending=[False, True]).reset_index())
    monthly = (df.groupby("month").agg(orders=("late", "size"), late_rate=("late", "mean"), score=("score", "mean"),
                                       delivery_days=("delivery_days", "mean"), promised_days=("promised_days", "mean"))
               .query("orders >= 100").reset_index())
    averages = df.groupby("state").agg(score=("score", "mean"), delivery_days=("delivery_days", "mean")).reset_index()
    simulated = promise.summary(sim, "state").drop(columns="orders")
    state = value.merge(averages, on="state").merge(simulated, on="state")
    return numbers, {"dose": effect.dose(m), "state": state, "category": category, "monthly": monthly}


def rounded(value, digits: int = 4):
    if isinstance(value, dict):
        return {k: rounded(v, digits) for k, v in value.items()}
    return round(value, digits) if isinstance(value, float) else value


def main() -> None:
    numbers, tables = calculate(delivered())
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "numbers.json").write_text(json.dumps(rounded(numbers), indent=2) + "\n", encoding="utf-8", newline="\n")
    for name, table in tables.items():
        table.round(4).to_csv(RESULTS / f"{name}.csv", index=False, lineterminator="\n")
    print(f"results written: {numbers['late_orders']} late orders in {numbers['delivered_orders']}")


if __name__ == "__main__":
    main()
