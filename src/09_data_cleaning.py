
import pandas as pd
import json
from pathlib import Path

# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS - DATA CLEANING
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 65)
print("ZIPPTO NIGHT OWL ANALYTICS - DATA CLEANING")
print("=" * 65)

# 1. LOAD DATA
print("\n1. LOADING DATASETS")

orders = pd.read_csv(RAW_DIR / "orders.csv")
customers = pd.read_csv(RAW_DIR / "customers.csv")
stores = pd.read_csv(RAW_DIR / "stores.csv")
riders = pd.read_csv(RAW_DIR / "riders.csv")
experiment = pd.read_csv(RAW_DIR / "experiment_assignment.csv")
rider_cost = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv")

print("All datasets loaded successfully.")

# 2. STANDARDIZE CITY NAMES
print("\n2. STANDARDIZING CITY NAMES")

CITY_MAPPING = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

orders["city"] = (
    orders["city"]
    .astype("string")
    .str.strip()
    .str.lower()
    .map(CITY_MAPPING)
)

if orders["city"].isna().any():
    raise ValueError("Unmapped city values found. Cleaning stopped.")

print("City names standardized successfully.")


# 3. STANDARDIZE TIMESTAMPS
print("\n3. STANDARDIZING TIMESTAMPS")

app_mask = orders["source_system"].eq("app")
legacy_mask = orders["source_system"].eq("legacy_pos")

# Convert column to object to support datetime assignments
orders["created_at"] = orders["created_at"].astype("object")

# APP timestamps: localize IST and convert to UTC
app_timestamps = pd.to_datetime(
    orders.loc[app_mask, "created_at"],
    errors="raise"
)

orders.loc[app_mask, "created_at"] = (
    app_timestamps
    .dt.tz_localize("Asia/Kolkata")
    .dt.tz_convert("UTC")
)

# LEGACY POS timestamps: already represent UTC
legacy_timestamps = pd.to_datetime(
    orders.loc[legacy_mask, "created_at"],
    utc=True,
    errors="raise"
)

orders.loc[legacy_mask, "created_at"] = legacy_timestamps

# Standardize complete column to UTC datetime
orders["created_at"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="raise"
)

print("All timestamps converted to UTC.")


# 4. REMOVE EXACT DUPLICATE ROWS
print("\n4. REMOVING EXACT DUPLICATES")

initial_rows = len(orders)

orders = orders.drop_duplicates()

exact_duplicates_removed = initial_rows - len(orders)

print("Exact duplicate rows removed:", exact_duplicates_removed)

# 5. HANDLE DUPLICATE ORDER IDs
print("\n5. HANDLING DUPLICATE ORDER IDs")

duplicate_id_rows = orders[
    orders.duplicated("order_id", keep=False)
].copy()

# Validate important business fields
business_fields = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test"
]

for col in business_fields:
    inconsistent = (
        duplicate_id_rows.groupby("order_id")[col]
        .nunique(dropna=False)
        .gt(1)
    )

    if inconsistent.any():
        raise ValueError(
            f"Inconsistent duplicate order data found in {col}. "
            "Cleaning stopped."
        )

# Verify timestamp consistency after timezone conversion
timestamp_counts = (
    duplicate_id_rows.groupby("order_id")["created_at"]
    .nunique(dropna=False)
)

if timestamp_counts.gt(1).any():
    raise ValueError(
        "Duplicate order timestamps are inconsistent. "
        "Cleaning stopped."
    )

# Keep app record when available; otherwise keep legacy record.
orders["source_priority"] = orders["source_system"].map({
    "app": 1,
    "legacy_pos": 2
})

orders = orders.sort_values(
    ["order_id", "source_priority"]
)

before_id_dedup = len(orders)

orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
)

duplicate_ids_removed = before_id_dedup - len(orders)

orders = orders.drop(columns=["source_priority"])

print("Duplicate order ID rows removed:", duplicate_ids_removed)

# 6. VALIDATE FINAL ORDERS
print("\n6. FINAL VALIDATION")

if orders["order_id"].duplicated().any():
    raise ValueError("Duplicate order IDs still exist.")

print("Final order rows:", len(orders))
print("Unique order IDs:", orders["order_id"].nunique())
print("Missing delivery times:", orders["delivered_minutes"].isna().sum())

# 7. SAVE CLEANED DATASETS
print("\n7. SAVING CLEANED DATASETS")

datasets = {
    "orders_cleaned.csv": orders,
    "customers_cleaned.csv": customers,
    "stores_cleaned.csv": stores,
    "riders_cleaned.csv": riders,
    "experiment_assignment_cleaned.csv": experiment,
    "cost_rider_by_hour_cleaned.csv": rider_cost
}

for filename, dataframe in datasets.items():
    dataframe.to_csv(PROCESSED_DIR / filename, index=False)
    print(f"Saved: {filename}")

# 8. SAVE CLEANING SUMMARY
summary = {
    "original_order_rows": initial_rows,
    "exact_duplicate_rows_removed": exact_duplicates_removed,
    "duplicate_order_id_rows_removed": duplicate_ids_removed,
    "final_order_rows": len(orders),
    "final_unique_order_ids": int(orders["order_id"].nunique()),
    "unmapped_cities": int(orders["city"].isna().sum()),
    "missing_delivery_times": int(orders["delivered_minutes"].isna().sum())
}

with open(PROCESSED_DIR / "cleaning_summary.json", "w") as file:
    json.dump(summary, file, indent=4)

print("\n8. CLEANING SUMMARY")
print(json.dumps(summary, indent=4))

print("\n" + "=" * 65)
print("DATA CLEANING COMPLETED")
print("=" * 65)
