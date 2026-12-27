
import pandas as pd
import json
from pathlib import Path

# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS - PROCESSED DATA VALIDATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"

print("=" * 65)
print("ZIPPTO NIGHT OWL ANALYTICS - PROCESSED DATA VALIDATION")
print("=" * 65)

# 1. CHECK FILE AVAILABILITY
print("\n1. CHECKING PROCESSED FILES")

required_files = [
    "orders_cleaned.csv",
    "customers_cleaned.csv",
    "stores_cleaned.csv",
    "riders_cleaned.csv",
    "experiment_assignment_cleaned.csv",
    "cost_rider_by_hour_cleaned.csv",
    "cleaning_summary.json"
]

for filename in required_files:
    filepath = PROCESSED_DIR / filename

    if filepath.exists():
        print(f"FOUND: {filename}")
    else:
        raise FileNotFoundError(f"MISSING: {filename}")

# 2. LOAD PROCESSED DATASETS
print("\n2. LOADING PROCESSED DATASETS")

orders = pd.read_csv(PROCESSED_DIR / "orders_cleaned.csv")
customers = pd.read_csv(PROCESSED_DIR / "customers_cleaned.csv")
stores = pd.read_csv(PROCESSED_DIR / "stores_cleaned.csv")
riders = pd.read_csv(PROCESSED_DIR / "riders_cleaned.csv")
experiment = pd.read_csv(
    PROCESSED_DIR / "experiment_assignment_cleaned.csv"
)
rider_cost = pd.read_csv(
    PROCESSED_DIR / "cost_rider_by_hour_cleaned.csv"
)

print("All processed datasets loaded successfully.")

# 3. ROW COUNT VALIDATION
print("\n3. ROW COUNT VALIDATION")

datasets = {
    "Orders": orders,
    "Customers": customers,
    "Stores": stores,
    "Riders": riders,
    "Experiment Assignment": experiment,
    "Rider Cost": rider_cost
}

for name, dataframe in datasets.items():
    print(f"{name}: {len(dataframe):,} rows")

# 4. ORDER ID VALIDATION
print("\n4. ORDER ID VALIDATION")

duplicate_orders = orders["order_id"].duplicated().sum()

print("Total orders:", len(orders))
print("Unique order IDs:", orders["order_id"].nunique())
print("Duplicate order IDs:", duplicate_orders)

if duplicate_orders > 0:
    raise ValueError("Duplicate order IDs found!")

# 5. CITY STANDARDIZATION VALIDATION
print("\n5. CITY STANDARDIZATION VALIDATION")

print(orders["city"].value_counts(dropna=False))

if orders["city"].isna().any():
    raise ValueError("Missing city values found!")

# 6. TIMESTAMP VALIDATION
print("\n6. TIMESTAMP VALIDATION")

orders["created_at"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="coerce"
)

invalid_timestamps = orders["created_at"].isna().sum()

print("Invalid timestamps:", invalid_timestamps)

if invalid_timestamps > 0:
    raise ValueError("Invalid timestamps found!")

print("All timestamps are valid UTC timestamps.")

# 7. MISSING VALUE ANALYSIS
print("\n7. MISSING VALUE ANALYSIS")

print("Missing values in orders dataset:")

print(
    orders.isnull()
    .sum()
    .sort_values(ascending=False)
    .to_string()
)

# 8. CLEANING SUMMARY VALIDATION
print("\n8. CLEANING SUMMARY VALIDATION")

with open(PROCESSED_DIR / "cleaning_summary.json", "r") as file:
    summary = json.load(file)

print(json.dumps(summary, indent=4))

if len(orders) != summary["final_order_rows"]:
    raise ValueError("Order count does not match cleaning summary!")

if orders["order_id"].nunique() != summary["final_unique_order_ids"]:
    raise ValueError("Unique order count mismatch!")

# 9. FINAL VALIDATION SUMMARY
print("\n9. FINAL VALIDATION SUMMARY")

print("Processed datasets:", len(datasets))
print("Final order rows:", len(orders))
print("Unique order IDs:", orders["order_id"].nunique())
print("Duplicate order IDs:", duplicate_orders)
print("Invalid timestamps:", invalid_timestamps)
print("Unmapped cities:", orders["city"].isna().sum())

print("\n" + "=" * 65)
print("PROCESSED DATA VALIDATION COMPLETED SUCCESSFULLY")
print("=" * 65)
