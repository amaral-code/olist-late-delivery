"""Delivered orders read from the dbt mart, with the controls used by every model."""

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATABASE = ROOT / "data" / "olist.duckdb"
CONTROLS = ("log_price + log_freight + log_distance + log_weight + items + promised_days"
            " + C(state) + C(month) + C(category_group) + C(payment_type)")


def delivered(database: Path = DATABASE) -> pd.DataFrame:
    with duckdb.connect(str(database), read_only=True) as con:
        df = con.execute("""
            select order_id, customer_key, seller_key, purchased_at, delivered_at, state, seller_state, category, payment_type,
                   items::double as items, goods_value::double as price, freight_value::double as freight, weight_kg, distance_km,
                   promised_days::double as promised_days, delivery_days::double as delivery_days, days_late::double as days_late,
                   is_late::int as late, seller_shipped_late, score::double as score, answered_before_delivery,
                   order_number, next_order_at, days_observed
            from fct_orders where order_status = 'delivered' and delivered_at is not null
            order by order_id""").df()
    return with_controls(df)


def with_controls(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["log_price"] = np.log(df.price)
    for column, source in (("log_freight", "freight"), ("log_distance", "distance_km"), ("log_weight", "weight_kg")):
        df[column] = np.log1p(df[source])
    df["month"] = df.purchased_at.dt.strftime("%Y-%m")
    counts = df.category.value_counts()
    common = set(counts[counts >= 500].index)
    df["category_group"] = df.category.where(df.category.isin(common), "other")
    df["one_star"] = (df.score == 1).astype(float).where(df.score.notna())
    return df


def for_models(df: pd.DataFrame) -> pd.DataFrame:
    """Rows with every control. The share dropped is reported in the results."""
    return df.dropna(subset=["log_price", "log_freight", "log_distance", "log_weight", "payment_type"])
