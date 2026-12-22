"""Downloads the Olist public dataset from Kaggle. No account or token is needed.

The expected files and row counts are written down here: if Kaggle serves a new version or a
truncated file, the run stops instead of producing numbers that no longer match the README.
"""

import io
import zipfile
from pathlib import Path

import requests

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
URL = "https://www.kaggle.com/api/v1/datasets/download/olistbr/brazilian-ecommerce"
FILES = {
    "olist_customers_dataset.csv": 9033957,
    "olist_geolocation_dataset.csv": 61273883,
    "olist_order_items_dataset.csv": 15438671,
    "olist_order_payments_dataset.csv": 5777138,
    "olist_order_reviews_dataset.csv": 14451670,
    "olist_orders_dataset.csv": 17654914,
    "olist_products_dataset.csv": 2379446,
    "olist_sellers_dataset.csv": 174703,
    "product_category_name_translation.csv": 2613,
}


class UnexpectedSource(Exception):
    """The dataset is not the version this study was written for."""


def problems(sizes: dict[str, int]) -> list[str]:
    missing = [f"missing {name}" for name in FILES if name not in sizes]
    changed = [f"{name}: {sizes[name]} bytes, expected {size}" for name, size in FILES.items() if sizes.get(name, size) != size]
    return missing + changed


def on_disk() -> dict[str, int]:
    return {p.name: p.stat().st_size for p in RAW.glob("*.csv")}


def main() -> None:
    if not problems(on_disk()):
        print("raw files already here")
        return
    response = requests.get(URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=300)
    response.raise_for_status()
    RAW.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(io.BytesIO(response.content)) as z:
        if found := problems({i.filename: i.file_size for i in z.infolist()}):
            raise UnexpectedSource("; ".join(found))
        z.extractall(RAW, members=list(FILES))
    print(f"downloaded {len(FILES)} files, {len(response.content) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
