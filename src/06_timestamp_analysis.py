
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

# Find duplicate order IDs with different timestamp strings
dup = orders[
    orders.duplicated("order_id", keep=False)
].copy()

timestamp_counts = dup.groupby("order_id")["created_at"].nunique()
different_ids = timestamp_counts[timestamp_counts > 1].index

timestamp_dup = dup[
    dup["order_id"].isin(different_ids)
].copy()

# Parse each timestamp consistently
timestamp_dup["parsed_utc"] = pd.to_datetime(
    timestamp_dup["created_at"],
    format="mixed",
    utc=True,
    errors="coerce"
)

print("=" * 60)
print("CORRECTED TIMESTAMP ANALYSIS")
print("=" * 60)

print("\nTotal timestamp records:", len(timestamp_dup))

print(
    "\nFailed timestamp conversions:",
    timestamp_dup["parsed_utc"].isna().sum()
)

# Calculate time difference per order
differences = (
    timestamp_dup.groupby("order_id")["parsed_utc"]
    .agg(lambda x: (
        x.max() - x.min()
    ).total_seconds() / 60)
)

print("\nTimestamp difference in minutes:")
print(differences.describe())

print("\nMost common timestamp differences:")
print(differences.value_counts().head(10))

print("\nSample timestamp comparisons:")

print(
    timestamp_dup[
        ["order_id", "created_at", "source_system", "parsed_utc"]
    ].head(20).to_string(index=False)
)

print("\nCORRECTED ANALYSIS COMPLETED")
