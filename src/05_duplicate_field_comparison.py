
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

dup = orders[
    orders.duplicated("order_id", keep=False)
].copy()

# Fields to compare
compare_cols = [
    "customer_id",
    "store_id",
    "rider_id",
    "city",
    "created_at",
    "source_system",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

print("=" * 60)
print("DUPLICATE FIELD-BY-FIELD COMPARISON")
print("=" * 60)

# Count duplicate IDs having different values per column
for col in compare_cols:
    different = dup.groupby("order_id")[col].nunique(dropna=False)
    count = (different > 1).sum()

    print(f"{col}: {count} order IDs have different values")

print("\nSample duplicate records:")
print(
    dup.groupby("order_id", sort=False)
    .head(2)
    .head(10)
    .to_string(index=False)
)

print("\nCOMPARISON COMPLETED")
