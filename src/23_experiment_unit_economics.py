
"""
ZIPPTO NIGHT OWL ANALYTICS
SCRIPT 23: FREE-DELIVERY EXPERIMENT UNIT ECONOMICS

Purpose:
- Compare recorded delivery fees between experiment groups.
- Estimate rider costs using order creation hour.
- Calculate delivery-fee-minus-rider-cost indicators.
- Separate delivered orders from all order attempts.
- Save group and hourly financial summaries.

Note:
These are operational estimates, NOT actual profit calculations.
"""

from pathlib import Path
import json
import pandas as pd
import numpy as np

print("=" * 70)
print("FREE-DELIVERY EXPERIMENT UNIT ECONOMICS")
print("=" * 70)

# ------------------------------------------------------------
# 1. PATHS
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

ORDERS_PATH = BASE_DIR / "data" / "processed" / "orders_cleaned.csv"
EXPERIMENT_PATH = (
    BASE_DIR / "data" / "processed" / "experiment_assignment_cleaned.csv"
)
RIDER_COST_PATH = (
    BASE_DIR / "data" / "processed" / "cost_rider_by_hour_cleaned.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs" / "experiment_unit_economics"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------
# 2. LOAD DATA
# ------------------------------------------------------------

print("\n1. LOADING DATASETS")

orders = pd.read_csv(ORDERS_PATH)
experiment = pd.read_csv(EXPERIMENT_PATH)
rider_cost = pd.read_csv(RIDER_COST_PATH)

print("Orders:", orders.shape)
print("Experiment assignments:", experiment.shape)
print("Rider cost:", rider_cost.shape)

# ------------------------------------------------------------
# 3. VALIDATE REQUIRED COLUMNS
# ------------------------------------------------------------

print("\n2. VALIDATING REQUIRED COLUMNS")

required_order_columns = [
    "order_id", "customer_id", "created_at", "status",
    "gmv", "discount", "delivery_fee", "is_test"
]

required_experiment_columns = [
    "customer_id", "experiment_group", "assigned_at"
]

required_cost_columns = [
    "hour", "rider_cost_per_order"
]

for column in required_order_columns:
    if column not in orders.columns:
        raise ValueError(f"Missing order column: {column}")

for column in required_experiment_columns:
    if column not in experiment.columns:
        raise ValueError(f"Missing experiment column: {column}")

for column in required_cost_columns:
    if column not in rider_cost.columns:
        raise ValueError(f"Missing rider-cost column: {column}")

print("All required columns are available.")

# ------------------------------------------------------------
# 4. CLEAN DATA TYPES
# ------------------------------------------------------------

print("\n3. CLEANING DATA TYPES")

orders["customer_id"] = orders["customer_id"].astype("string")
experiment["customer_id"] = experiment["customer_id"].astype("string")

orders["gmv"] = pd.to_numeric(orders["gmv"], errors="coerce")
orders["discount"] = pd.to_numeric(orders["discount"], errors="coerce")
orders["delivery_fee"] = pd.to_numeric(
    orders["delivery_fee"], errors="coerce"
)

rider_cost["hour"] = pd.to_numeric(
    rider_cost["hour"], errors="coerce"
)
rider_cost["rider_cost_per_order"] = pd.to_numeric(
    rider_cost["rider_cost_per_order"], errors="coerce"
)

# Robust handling of boolean test-order values.
if orders["is_test"].dtype == bool:
    test_mask = orders["is_test"]
else:
    test_mask = (
        orders["is_test"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes", "y"])
    )

orders = orders.loc[~test_mask].copy()

print("Production orders:", len(orders))

# ------------------------------------------------------------
# 5. PREPARE ORDER DATE AND LOCAL HOUR
# ------------------------------------------------------------

print("\n4. PREPARING ORDER TIMESTAMPS")

orders["created_at"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="coerce"
)

orders = orders.dropna(subset=["created_at"]).copy()

orders["created_at_ist"] = orders["created_at"].dt.tz_convert(
    "Asia/Kolkata"
)

orders["order_date"] = (
    orders["created_at_ist"].dt.date
)

orders["order_hour"] = (
    orders["created_at_ist"].dt.hour
)

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"],
    errors="coerce"
).dt.date

print("Timestamp conversion completed.")

# ------------------------------------------------------------
# 6. MATCH EXPERIMENT AND FILTER POST-ASSIGNMENT ORDERS
# ------------------------------------------------------------

print("\n5. FILTERING POST-ASSIGNMENT ORDERS")

experiment = experiment.dropna(
    subset=["customer_id", "experiment_group", "assigned_at"]
).copy()

if experiment["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs found in experiment assignments.")

orders = orders.merge(
    experiment[
        ["customer_id", "experiment_group", "assigned_at"]
    ],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

orders = orders.loc[
    orders["order_date"] >= orders["assigned_at"]
].copy()

print("Post-assignment production orders:", len(orders))
print("Unique customers:", orders["customer_id"].nunique())

# ------------------------------------------------------------
# 7. MATCH HOURLY RIDER COST
# ------------------------------------------------------------

print("\n6. MATCHING RIDER COST BY ORDER HOUR")

if rider_cost["hour"].duplicated().any():
    raise ValueError("Duplicate hours found in rider-cost data.")

if rider_cost["rider_cost_per_order"].isna().any():
    raise ValueError("Missing rider-cost values found.")

orders = orders.merge(
    rider_cost[["hour", "rider_cost_per_order"]],
    left_on="order_hour",
    right_on="hour",
    how="left",
    validate="many_to_one"
)

if orders["rider_cost_per_order"].isna().any():
    missing_hours = sorted(
        orders.loc[
            orders["rider_cost_per_order"].isna(),
            "order_hour"
        ].unique().tolist()
    )
    raise ValueError(f"Rider costs missing for hours: {missing_hours}")

orders = orders.drop(columns=["hour"])

print("Rider cost successfully matched to every order.")

# ------------------------------------------------------------
# 8. CREATE DELIVERED-ORDER AND ALL-ORDER DATASETS
# ------------------------------------------------------------

print("\n7. PREPARING FINANCIAL DATASETS")

delivered = orders.loc[
    orders["status"] == "DELIVERED"
].copy()

print("All post-assignment orders:", len(orders))
print("Delivered post-assignment orders:", len(delivered))

# ------------------------------------------------------------
# 9. GROUP-WISE STATUS SUMMARY
# ------------------------------------------------------------

print("\n8. EXPERIMENT GROUP STATUS SUMMARY")

status_summary = (
    orders.groupby(
        ["experiment_group", "status"]
    )
    .size()
    .reset_index(name="order_count")
)

status_summary.to_csv(
    OUTPUT_DIR / "experiment_status_summary.csv",
    index=False
)

print(status_summary.to_string(index=False))

# ------------------------------------------------------------
# 10. GROUP-WISE UNIT ECONOMICS
# ------------------------------------------------------------

print("\n9. GROUP-WISE UNIT ECONOMICS")

all_order_summary = (
    orders.groupby("experiment_group")
    .agg(
        total_orders=("order_id", "nunique"),
        unique_customers=("customer_id", "nunique"),
        total_recorded_delivery_fees=("delivery_fee", "sum"),
        average_recorded_delivery_fee=("delivery_fee", "mean"),
        zero_fee_orders=(
            "delivery_fee",
            lambda x: (x == 0).sum()
        ),
        total_estimated_rider_cost=(
            "rider_cost_per_order", "sum"
        ),
        average_rider_cost_per_order=(
            "rider_cost_per_order", "mean"
        )
    )
    .reset_index()
)

all_order_summary["zero_fee_order_pct"] = (
    all_order_summary["zero_fee_orders"]
    / all_order_summary["total_orders"] * 100
)

all_order_summary["recorded_fee_minus_rider_cost"] = (
    all_order_summary["total_recorded_delivery_fees"]
    - all_order_summary["total_estimated_rider_cost"]
)

delivered_summary = (
    delivered.groupby("experiment_group")
    .agg(
        delivered_orders=("order_id", "nunique"),
        delivered_customers=("customer_id", "nunique"),
        delivered_gmv=("gmv", "sum"),
        delivered_discounts=("discount", "sum"),
        recorded_delivery_fees=("delivery_fee", "sum"),
        average_delivery_fee=("delivery_fee", "mean"),
        zero_fee_delivered_orders=(
            "delivery_fee",
            lambda x: (x == 0).sum()
        ),
        estimated_rider_cost=(
            "rider_cost_per_order", "sum"
        ),
        average_rider_cost=(
            "rider_cost_per_order", "mean"
        )
    )
    .reset_index()
)

delivered_summary["zero_fee_delivered_pct"] = (
    delivered_summary["zero_fee_delivered_orders"]
    / delivered_summary["delivered_orders"] * 100
)

delivered_summary["fee_minus_rider_cost"] = (
    delivered_summary["recorded_delivery_fees"]
    - delivered_summary["estimated_rider_cost"]
)

delivered_summary["fee_minus_rider_cost_per_delivered_order"] = (
    delivered_summary["fee_minus_rider_cost"]
    / delivered_summary["delivered_orders"]
)

# ------------------------------------------------------------
# 11. MERGE GROUP SUMMARIES
# ------------------------------------------------------------

print("\n10. COMBINED GROUP ECONOMICS")

group_economics = all_order_summary.merge(
    delivered_summary,
    on="experiment_group",
    how="left",
    validate="one_to_one"
)

group_economics.to_csv(
    OUTPUT_DIR / "experiment_group_unit_economics.csv",
    index=False
)

display_columns = [
    "experiment_group",
    "total_orders",
    "delivered_orders",
    "average_recorded_delivery_fee",
    "zero_fee_order_pct",
    "average_rider_cost_per_order",
    "recorded_fee_minus_rider_cost",
    "delivered_gmv",
    "recorded_delivery_fees",
    "estimated_rider_cost",
    "fee_minus_rider_cost",
    "fee_minus_rider_cost_per_delivered_order"
]

print(
    group_economics[display_columns]
    .round(2)
    .to_string(index=False)
)

# ------------------------------------------------------------
# 12. HOURLY GROUP-WISE ANALYSIS
# ------------------------------------------------------------

print("\n11. HOURLY GROUP-WISE ANALYSIS")

hourly_economics = (
    delivered.groupby(
        ["experiment_group", "order_hour"]
    )
    .agg(
        delivered_orders=("order_id", "nunique"),
        recorded_delivery_fees=("delivery_fee", "sum"),
        estimated_rider_cost=("rider_cost_per_order", "sum"),
        delivered_gmv=("gmv", "sum")
    )
    .reset_index()
)

hourly_economics["fee_minus_rider_cost"] = (
    hourly_economics["recorded_delivery_fees"]
    - hourly_economics["estimated_rider_cost"]
)

hourly_economics["fee_minus_rider_cost_per_order"] = (
    hourly_economics["fee_minus_rider_cost"]
    / hourly_economics["delivered_orders"]
)

hourly_economics.to_csv(
    OUTPUT_DIR / "hourly_experiment_unit_economics.csv",
    index=False
)

print(hourly_economics.round(2).to_string(index=False))

# ------------------------------------------------------------
# 13. DELIVERY FEE DISTRIBUTION BY GROUP AND STATUS
# ------------------------------------------------------------

print("\n12. DELIVERY FEE DISTRIBUTION")

fee_distribution = (
    orders.groupby(
        ["experiment_group", "status", "delivery_fee"],
        dropna=False
    )
    .size()
    .reset_index(name="order_count")
)

fee_distribution.to_csv(
    OUTPUT_DIR / "delivery_fee_distribution.csv",
    index=False
)

print(fee_distribution.to_string(index=False))

# ------------------------------------------------------------
# 14. CUSTOMER-LEVEL ECONOMICS
# ------------------------------------------------------------

print("\n13. CUSTOMER-LEVEL ECONOMICS")

customer_economics = (
    delivered.groupby(
        ["experiment_group", "customer_id"]
    )
    .agg(
        delivered_orders=("order_id", "nunique"),
        delivered_gmv=("gmv", "sum"),
        delivery_fees=("delivery_fee", "sum"),
        estimated_rider_cost=("rider_cost_per_order", "sum"),
        discounts=("discount", "sum")
    )
    .reset_index()
)

customer_economics["fee_minus_rider_cost"] = (
    customer_economics["delivery_fees"]
    - customer_economics["estimated_rider_cost"]
)

customer_economics.to_csv(
    OUTPUT_DIR / "customer_level_unit_economics.csv",
    index=False
)

print("Customer-level records:", len(customer_economics))

# ------------------------------------------------------------
# 15. SAVE SUMMARY JSON
# ------------------------------------------------------------

print("\n14. SAVING SUMMARY")

summary = {
    "post_assignment_production_orders": int(len(orders)),
    "post_assignment_delivered_orders": int(len(delivered)),
    "unique_assigned_customers_with_orders": int(
        orders["customer_id"].nunique()
    ),
    "experiment_groups": sorted(
        orders["experiment_group"].dropna().unique().tolist()
    ),
    "all_order_group_summary": (
        all_order_summary.round(4).to_dict(orient="records")
    ),
    "delivered_order_group_summary": (
        delivered_summary.round(4).to_dict(orient="records")
    ),
    "interpretation_notes": [
        "Recorded delivery fees are not confirmed cash collections.",
        "Rider costs are estimated using the hourly cost lookup.",
        "Fee minus rider cost is not net profit.",
        "Delivered-order calculations exclude cancelled and refunded orders.",
        "All-order calculations include every post-assignment order status."
    ]
}

with open(
    OUTPUT_DIR / "experiment_unit_economics_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4, default=str)

# ------------------------------------------------------------
# 16. FINAL OUTPUT
# ------------------------------------------------------------

print("\n15. OUTPUT FILES")

for file_path in sorted(OUTPUT_DIR.iterdir()):
    if file_path.is_file():
        print("-", file_path.name)

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("EXPERIMENT UNIT ECONOMICS ANALYSIS COMPLETED")
print("=" * 70)
