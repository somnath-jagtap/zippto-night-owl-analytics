
import pandas as pd
from pathlib import Path

# Project data path
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

# Load orders
orders = pd.read_csv(DATA_DIR / "orders.csv")

print("=" * 60)
print("ZIPPTO - ORDER DATA PROFILING")
print("=" * 60)

# 1. Order status distribution
print("\n1. ORDER STATUS DISTRIBUTION")
print(orders["status"].value_counts(dropna=False))

# 2. Missing delivery time by status
print("\n2. MISSING DELIVERY TIME BY STATUS")
print(
    orders.groupby("status")["delivered_minutes"]
    .agg(total_orders="count", missing_values=lambda x: x.isna().sum())
)

# 3. Test vs genuine orders
print("\n3. TEST ORDER DISTRIBUTION")
print(orders["is_test"].value_counts(dropna=False))

# 4. Source system distribution
print("\n4. SOURCE SYSTEM DISTRIBUTION")
print(orders["source_system"].value_counts(dropna=False))

# 5. Duplicate order IDs
print("\n5. DUPLICATE ORDER IDs")
print(orders["order_id"].duplicated().sum())

print("\nPROFILING COMPLETED")
