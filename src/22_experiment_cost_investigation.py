
import pandas as pd
from pathlib import Path


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# EXPERIMENT COST AND OPERATIONAL INVESTIGATION
# ============================================================

print("=" * 70)
print("EXPERIMENT COST AND OPERATIONAL INVESTIGATION")
print("=" * 70)


# 1. PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data" / "processed"

ORDERS_FILE = DATA_DIR / "orders_cleaned.csv"

EXPERIMENT_FILE = (
    DATA_DIR / "experiment_assignment_cleaned.csv"
)

RIDER_COST_FILE = (
    DATA_DIR / "cost_rider_by_hour_cleaned.csv"
)

OUTPUT_DIR = (
    BASE_DIR / "outputs" / "experiment_cost_investigation"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. LOAD DATA

print("\n1. LOADING DATASETS")

orders = pd.read_csv(ORDERS_FILE)
experiment = pd.read_csv(EXPERIMENT_FILE)
rider_cost = pd.read_csv(RIDER_COST_FILE)

print("Orders:", orders.shape)
print("Experiment assignments:", experiment.shape)
print("Rider cost data:", rider_cost.shape)


# 3. INSPECT ORDER COLUMNS

print("\n2. ORDER DATA COLUMN INVESTIGATION")

for column in orders.columns:

    print(
        f"{column}: "
        f"type={orders[column].dtype}, "
        f"missing={orders[column].isna().sum()}, "
        f"unique={orders[column].nunique()}"
    )


# 4. INSPECT RIDER COST COLUMNS

print("\n3. RIDER COST DATA COLUMN INVESTIGATION")

print("\nRider cost columns:")

for column in rider_cost.columns:

    print(
        f"{column}: "
        f"type={rider_cost[column].dtype}, "
        f"missing={rider_cost[column].isna().sum()}, "
        f"unique={rider_cost[column].nunique()}"
    )

print("\nRider cost sample:")

print(rider_cost.head(10).to_string(index=False))


# 5. INSPECT FINANCIAL AND DELIVERY COLUMNS

print("\n4. FINANCIAL AND DELIVERY FIELD INVESTIGATION")

keywords = [
    "fee",
    "cost",
    "gmv",
    "discount",
    "delivery",
    "promised",
    "minute",
    "rider",
    "distance",
    "status"
]

relevant_columns = [
    column for column in orders.columns
    if any(word in column.lower() for word in keywords)
]

print("Relevant order columns:", relevant_columns)

for column in relevant_columns:

    print(f"\nColumn: {column}")

    if pd.api.types.is_numeric_dtype(orders[column]):

        print(
            orders[column].describe().round(2).to_string()
        )

    else:

        print(
            orders[column]
            .value_counts(dropna=False)
            .head(10)
            .to_string()
        )


# 6. FILTER PRODUCTION ORDERS

print("\n5. FILTERING PRODUCTION ORDERS")

test_flag = (
    orders["is_test"]
    .astype(str)
    .str.strip()
    .str.lower()
    .map({
        "true": True,
        "false": False,
        "1": True,
        "0": False,
        "yes": True,
        "no": False
    })
)

if test_flag.isna().any():
    raise ValueError("Invalid is_test values found.")

orders = orders[test_flag == False].copy()

orders["customer_id"] = (
    orders["customer_id"].astype("string").str.strip()
)

experiment["customer_id"] = (
    experiment["customer_id"].astype(str).str.strip()
)

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"],
    errors="raise"
).dt.date

orders["created_at"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="raise"
).dt.tz_convert("Asia/Kolkata")

orders["order_date"] = orders["created_at"].dt.date


# 7. MATCH POST-ASSIGNMENT ORDERS

print("\n6. MATCHING POST-ASSIGNMENT ORDERS")

matched = orders.merge(
    experiment[
        ["customer_id", "experiment_group", "assigned_at"]
    ],
    on="customer_id",
    how="inner"
)

matched = matched[
    matched["order_date"] >= matched["assigned_at"]
].copy()

print("Post-assignment production orders:", len(matched))

print(
    "Unique assigned customers with orders:",
    matched["customer_id"].nunique()
)


# 8. DELIVERY STATUS CHECK

print("\n7. DELIVERY STATUS CHECK")

print(
    matched["status"]
    .value_counts(dropna=False)
    .to_string()
)


# 9. GROUP-WISE BASIC ORDER COUNTS

print("\n8. GROUP-WISE ORDER COUNTS")

group_counts = (
    matched.groupby("experiment_group")
    .agg(
        total_orders=("customer_id", "size"),
        unique_customers=("customer_id", "nunique")
    )
)

print(group_counts.to_string())

group_counts.to_csv(
    OUTPUT_DIR / "experiment_group_order_counts.csv"
)


# 10. SAVE FIELD INVESTIGATION

print("\n9. SAVING COLUMN INVESTIGATION")

field_report = pd.DataFrame({
    "column": orders.columns,
    "dtype": [
        str(orders[column].dtype)
        for column in orders.columns
    ],
    "missing_values": [
        int(orders[column].isna().sum())
        for column in orders.columns
    ],
    "unique_values": [
        int(orders[column].nunique())
        for column in orders.columns
    ]
})

field_report.to_csv(
    OUTPUT_DIR / "order_field_investigation.csv",
    index=False
)

rider_report = pd.DataFrame({
    "column": rider_cost.columns,
    "dtype": [
        str(rider_cost[column].dtype)
        for column in rider_cost.columns
    ],
    "missing_values": [
        int(rider_cost[column].isna().sum())
        for column in rider_cost.columns
    ],
    "unique_values": [
        int(rider_cost[column].nunique())
        for column in rider_cost.columns
    ]
})

rider_report.to_csv(
    OUTPUT_DIR / "rider_cost_field_investigation.csv",
    index=False
)


# 11. FINAL SUMMARY

print("\n10. INVESTIGATION SUMMARY")

print("Order columns:", list(orders.columns))

print("Rider cost columns:", list(rider_cost.columns))

print("Post-assignment order count:", len(matched))

print("\nOutput files:")

for file in sorted(OUTPUT_DIR.iterdir()):
    print("-", file.name)

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("EXPERIMENT COST INVESTIGATION COMPLETED")
print("=" * 70)
