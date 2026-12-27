
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

# Find all rows with duplicate order IDs
duplicates = orders[
    orders.duplicated(subset="order_id", keep=False)
].sort_values("order_id")

print("=" * 60)
print("DUPLICATE ORDER ID ANALYSIS")
print("=" * 60)

print("\nTotal duplicate rows:", len(duplicates))
print("Unique duplicated order IDs:", duplicates["order_id"].nunique())

print("\nFirst 20 duplicate records:")
print(duplicates.head(20).to_string(index=False))

print("\nDuplicate order IDs with multiple statuses:")
print(
    duplicates.groupby("order_id")["status"]
    .nunique()
    .value_counts()
)

print("\nDUPLICATE ANALYSIS COMPLETED")
