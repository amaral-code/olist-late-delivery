"""Writes the tables read by Power BI and the PBIP project (model, measures, three pages)."""

import json
from pathlib import Path

import pandas as pd

from analysis.data import ROOT, delivered
from powerbi.pbip import build, text, visual

HERE = Path(__file__).resolve().parent
NAME = "Olist Deliveries"
DATA_URL = "https://raw.githubusercontent.com/amaral-code/olist-late-delivery/main/powerbi/data/"
NAMES = {
    "AC": "Acre", "AL": "Alagoas", "AP": "Amapá", "AM": "Amazonas", "BA": "Bahia", "CE": "Ceará", "DF": "Distrito Federal", "ES": "Espírito Santo", "GO": "Goiás",
    "MA": "Maranhão", "MT": "Mato Grosso", "MS": "Mato Grosso do Sul", "MG": "Minas Gerais", "PA": "Pará", "PB": "Paraíba", "PR": "Paraná", "PE": "Pernambuco", "PI": "Piauí",
    "RJ": "Rio de Janeiro", "RN": "Rio Grande do Norte", "RS": "Rio Grande do Sul", "RO": "Rondônia", "RR": "Roraima", "SC": "Santa Catarina", "SP": "São Paulo", "SE": "Sergipe", "TO": "Tocantins",
}

TABLES = {
    "Deliveries": {"columns": {"Month": "dateTime", "State": "string", "Category": "string", "Orders": "int64", "Late orders": "int64", "Reviews": "int64", "Stars": "int64",
                               "One star": "int64", "Delivery days": "int64", "Promised days": "int64", "Goods value": "double", "First orders": "int64", "Repeat buyers": "int64"},
                   "hidden": ("Orders", "Late orders", "Reviews", "Stars", "One star", "Delivery days", "Promised days", "Goods value", "First orders", "Repeat buyers")},
    "Months": {"columns": {"Month": "dateTime", "Label": "string", "Year": "int64"}, "formats": {"Month": "mmm yyyy"}},
    "States": {"columns": {"State": "string", "Name": "string", "Late now": "double", "Late with route dates": "double", "Promise now": "double", "Promise with route dates": "double"},
               "formats": {"Late now": "0.0%", "Late with route dates": "0.0%", "Promise now": "0.0", "Promise with route dates": "0.0"}},
    "Dose": {"columns": {"Order": "int64", "Days": "string", "Effect": "double", "Low": "double", "High": "double"}, "hidden": ("Order",)},
}

MEASURES = [
    ("Delivered orders", "SUM(Deliveries[Orders])", "#,0", "Orders with a delivery date."),
    ("Late rate", "DIVIDE(SUM(Deliveries[Late orders]), [Delivered orders])", "0.0%", "Delivered on a calendar day after the promised date."),
    ("Average score", "DIVIDE(SUM(Deliveries[Stars]), SUM(Deliveries[Reviews]))", "0.00", "Stars from 1 to 5, first review of each order."),
    ("One-star share", "DIVIDE(SUM(Deliveries[One star]), SUM(Deliveries[Reviews]))", "0.0%", "Used in place of NPS, which Olist does not measure."),
    ("Average delivery days", "DIVIDE(SUM(Deliveries[Delivery days]), [Delivered orders])", "0.0", "Calendar days from purchase to delivery."),
    ("Average promised days", "DIVIDE(SUM(Deliveries[Promised days]), [Delivered orders])", "0.0", "Calendar days from purchase to the promised date."),
    ("Repeat purchase in 180 days", "DIVIDE(SUM(Deliveries[Repeat buyers]), SUM(Deliveries[First orders]))", "0.00%", "First orders with the full 180 days observed."),
    ("Goods sold", "SUM(Deliveries[Goods value])", "\\R\\$ #,0", "Price of the goods, without freight."),
    ("Effect on score", "SUM(Dose[Effect])", "0.00", "Regression estimate against orders 8 to 14 days early."),
    ("Late rate, route dates", "AVERAGE(States[Late with route dates])", "0.0%", "Walk-forward simulation, by state."),
    ("Late rate, Olist dates", "AVERAGE(States[Late now])", "0.0%", "Same orders as the simulation."),
]


def tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    from analysis.repurchase import first_orders

    first = first_orders(df).set_index("order_id").repeat
    f = pd.DataFrame({
        "Month": df.purchased_at.dt.strftime("%Y-%m-01"), "State": df.state, "Category": df.category_group.str.replace("_", " "), "Orders": 1, "Late orders": df.late,
        "Reviews": df.score.notna().astype(int), "Stars": df.score.fillna(0).astype(int), "One star": (df.score == 1).astype(int), "Delivery days": df.delivery_days.astype(int),
        "Promised days": df.promised_days.astype(int), "Goods value": df.price, "First orders": df.order_id.isin(first.index).astype(int),
        "Repeat buyers": df.order_id.map(first).fillna(0).astype(int),
    }).groupby(["Month", "State", "Category"], as_index=False).sum()
    f["Goods value"] = f["Goods value"].round(2)
    months = pd.DataFrame({"Month": sorted(f.Month.unique())})
    months["Label"], months["Year"] = months.Month.str[:7], months.Month.str[:4]
    s = pd.read_csv(ROOT / "results/state.csv").sort_values("state")
    states = pd.DataFrame({"State": s.state, "Name": s.state.map(NAMES), "Late now": s.late_now, "Late with route dates": s.late_new, "Promise now": s.promised_now, "Promise with route dates": s.promised_new})
    d = pd.read_csv(ROOT / "results/dose.csv")
    dose = pd.DataFrame({"Order": range(1, len(d) + 1), "Days": d.bucket, "Effect": d.effect, "Low": d.low, "High": d.high})
    return {"Deliveries": f, "Months": months, "States": states, "Dose": dose}


def pages() -> list:
    n = json.loads((ROOT / "results/numbers.json").read_text(encoding="utf-8"))
    cards = ["Delivered orders", "Late rate", "Average score", "Repeat purchase in 180 days"]
    overview = [
        text("title", (40, 20, 1300, 90), "Olist deliveries", f"Orders from {n['first_day']} to {n['last_day']}. A late order loses {-n['late_effect']['score']['regression']['effect']:.1f} stars."),
        visual("stateFilter", "slicer", (1500, 20, 380, 90), {"Values": ["States.Name"]}, "State"),
        *[visual(f"card{i}", "card", (40 + i * 470, 130, 430, 150), {"Values": [f"Measures.{m}"]}, m) for i, m in enumerate(cards)],
        visual("lateByMonth", "lineChart", (40, 310, 900, 730), {"Category": ["Months.Month"], "Y": ["Measures.Late rate"]}, "Late rate by month of purchase"),
        visual("lateByState", "clusteredBarChart", (980, 310, 900, 730), {"Category": ["States.Name"], "Y": ["Measures.Late rate"]}, "Late rate by state", ("Measures.Late rate", "Descending")),
    ]
    effect = [
        text("title", (40, 20, 1840, 90), "What each day of delay does to the score", "Regression with controls for state, month, category, price, freight, distance and weight."),
        visual("dose", "clusteredColumnChart", (40, 130, 1840, 440), {"Category": ["Dose.Days"], "Y": ["Measures.Effect on score"]}, "Change in stars against orders 8 to 14 days early"),
        visual("byCategory", "tableEx", (40, 600, 1840, 440), {"Values": ["Deliveries.Category", *[f"Measures.{m}" for m in ("Delivered orders", "Late rate", "Average score", "One-star share", "Goods sold")]]}, "Categories", ("Measures.Delivered orders", "Descending")),
    ]
    promise = [
        text("title", (40, 20, 1840, 90), "Dates set by route", "Each week uses only orders already delivered. Same orders under both rules."),
        visual("nowAndNew", "clusteredBarChart", (40, 130, 900, 910), {"Category": ["States.Name"], "Y": ["Measures.Late rate, Olist dates", "Measures.Late rate, route dates"]}, "Late rate under each rule", ("Measures.Late rate, Olist dates", "Descending")),
        visual("promiseTable", "tableEx", (980, 130, 900, 910), {"Values": ["States.Name", "States.Late now", "States.Late with route dates", "States.Promise now", "States.Promise with route dates"]}, "Late rate and average promise in days"),
    ]
    return [("overview", "Overview", overview), ("effect", "Effect of delay", effect), ("promise", "Route dates", promise)]


def main() -> None:
    (HERE / "data").mkdir(exist_ok=True)
    for name, table in tables(delivered()).items():
        table.to_csv(HERE / "data" / f"{name}.csv", index=False, lineterminator="\n", encoding="utf-8")
    build(HERE, NAME, DATA_URL, TABLES, MEASURES, [("Deliveries.Month", "Months.Month"), ("Deliveries.State", "States.State")], pages())
    dose = HERE / f"{NAME}.SemanticModel/definition/tables/Dose.tmdl"
    dose.write_text(dose.read_text(encoding="utf-8").replace("\t\tsourceColumn: Days\n", "\t\tsourceColumn: Days\n\t\tsortByColumn: Order\n"), encoding="utf-8", newline="\n")
    print("Power BI project written")


if __name__ == "__main__":
    main()
