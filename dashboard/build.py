"""Turns results/ into dashboard/data.json, the only file the web page reads."""

import json

import pandas as pd

from analysis.data import ROOT

RESULTS = ROOT / "results"
OUT = ROOT / "dashboard" / "data.json"
PCT = {"suf": "%", "d": 1}
STARS = {"d": 2}


def pct(series: pd.Series) -> list[float]:
    return (series * 100).round(2).tolist()


def build() -> dict:
    n = json.loads((RESULTS / "numbers.json").read_text(encoding="utf-8"))
    dose, state, category, monthly = (pd.read_csv(RESULTS / f"{t}.csv") for t in ("dose", "state", "category", "monthly"))
    effect, repeat, plan = n["late_effect"], n["repurchase"], n["promise_targeted"]
    big = state[state.orders >= 300]
    after = dose[dose.bucket.str.contains("late")]
    return {
        "title": "What a late delivery costs an online marketplace",
        "question": "Should Olist pay for faster freight? The logistics lead decides which states get a new delivery date or a faster carrier; the metric is the review score.",
        "answer": f"Fix the promise, not the speed. A late order loses {-effect['score']['regression']['effect']:.1f} stars; a day faster on an on-time order gains "
                  f"{-n['speed_when_on_time']['effect']:.2f}. Route-based dates in {', '.join(plan['states'])} would add {plan['days_added']:.0f} days to the promise there and avoid {plan['late_avoided']} late orders.",
        "kpis": [
            {"label": "Orders delivered late", "value": f"{n['late_rate']:.1%}", "note": f"{n['late_orders']:,} of {n['delivered_orders']:,}"},
            {"label": "Score lost when late", "value": f"{effect['score']['regression']['effect']:.2f} stars", "note": f"95% interval {effect['score']['regression']['low']:.2f} to {effect['score']['regression']['high']:.2f}"},
            {"label": "Repeat purchase in 180 days", "value": f"{repeat['rate_on_time']:.1%} vs {repeat['rate_late']:.1%}", "note": "on time vs late; not significant after controls"},
            {"label": "Late customers who answered before the parcel came", "value": f"{n['survey_timing']['answered_before_share']:.0%}", "note": "the survey is sent about 2 days after the promised date, parcel or not"},
        ],
        "charts": [
            {"title": "The score falls with each day after the promise, then stops falling", "subtitle": "Change in stars against orders 8 to 14 days early, controls included, 95% interval", "type": "bar", "wide": True, "diverging": True, "format": STARS,
             "data": {"rows": [{"label": r.bucket, "v": [r.effect], "lo": r.low, "hi": r.high, "note": f"{r.orders:,} orders, average score {r.score:.2f}"} for r in dose.itertuples()]},
             "note": f"From 1 to 6 days late each day costs about {(after.effect.iloc[0] - after.effect.iloc[5]) / 5:.2f} star. After that the customer has already given the lowest score."},
            {"title": "Late orders by customer state", "subtitle": "Share of delivered orders", "type": "brazil", "format": {"suf": "%", "d": 0}, "min": 0,
             "data": {"values": dict(zip(state.state, pct(state.late_rate), strict=True)), "notes": {r.state: f"{r.late_orders:,} of {r.orders:,} orders" for r in state.itertuples()}}},
            {"title": "Two crises explain the bad months", "subtitle": "Share of orders delivered late, by month of purchase", "type": "line", "format": PCT,
             "data": {"x": monthly.month.tolist(), "series": [{"name": "Late", "y": pct(monthly.late_rate)}]}, "note": "November 2017 is Black Friday. February and March 2018 are the second peak."},
            {"title": "Late rate with Olist's dates and with route-based dates", "subtitle": f"States with 300 or more orders since May 2017; average promise goes from {n['promise_all']['promised_now']:.1f} to {n['promise_all']['promised_new']:.1f} days", "type": "bar", "format": PCT,
             "data": {"names": ["Olist's date", "Route-based date"], "rows": [{"label": r.state, "v": [round(r.late_now * 100, 2), round(r.late_new * 100, 2)], "note": f"promise {r.promised_now:.0f} → {r.promised_new:.0f} days"} for r in big.sort_values("late_now", ascending=False).itertuples()]}},
            {"title": "Categories with 1,000 or more orders", "subtitle": "The category matters less than the state", "type": "table",
             "data": {"cols": ["Category", "Orders", "Late", "Score"], "rows": [[r.category.replace("_", " "), r.orders, round(r.late_rate * 100, 1), round(r.score, 2)] for r in category.itertuples()], "formats": [{}, {}, PCT, STARS]}},
        ],
        "source": f"Olist public dataset on Kaggle (CC BY-NC-SA 4.0), orders from {n['first_day']} to {n['last_day']}.",
        "repo": "https://github.com/amaral-code/olist-late-delivery",
    }


def main() -> None:
    OUT.write_text(json.dumps(build(), ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
    print("dashboard/data.json written")


if __name__ == "__main__":
    main()
