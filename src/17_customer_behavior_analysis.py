
import json
from pathlib import Path

import pandas as pd


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# CUSTOMER BEHAVIOR AND RETENTION ANALYSIS
# ============================================================

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - CUSTOMER BEHAVIOR ANALYSIS")
print("=" * 70)


# 1. PROJECT PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = (
    BASE_DIR / "data" / "processed" / "orders_cleaned.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs" / "customer_analysis"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. LOAD DATA

print("\n1. LOADING CLEANED ORDER DATA")

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"File not found: {INPUT_FILE}")

orders = pd.read_csv(INPUT_FILE)

print("Total orders loaded:", len(orders))


# 3. VALIDATE REQUIRED COLUMNS

print("\n2. VALIDATING REQUIRED COLUMNS")

required_columns = [
    "customer_id",
    "is_test",
    "status",
    "city",
    "created_at",
    "gmv"
]

missing_columns = [
    col for col in required_columns
    if col not in orders.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

print("All required columns are available.")


# 4. FILTER PRODUCTION ORDERS

print("\n3. FILTERING PRODUCTION ORDERS")

orders["is_test"] = orders["is_test"].astype(bool)

production = orders[
    orders["is_test"] == False
].copy()

production["created_at"] = pd.to_datetime(
    production["created_at"],
    utc=True,
    errors="raise"
)

production["gmv"] = pd.to_numeric(
    production["gmv"],
    errors="coerce"
)

print("Production orders:", len(production))
print("Test orders excluded:", len(orders) - len(production))


# 5. CUSTOMER ID QUALITY CHECK

print("\n4. CUSTOMER ID QUALITY CHECK")

missing_customer_ids = production["customer_id"].isna().sum()

print("Orders with missing customer IDs:", missing_customer_ids)

customer_orders = production.dropna(
    subset=["customer_id"]
).copy()

print("Orders available for customer analysis:", len(customer_orders))


# 6. BASIC CUSTOMER METRICS

print("\n5. BASIC CUSTOMER METRICS")

total_customers = customer_orders["customer_id"].nunique()

orders_per_customer = (
    customer_orders.groupby("customer_id")
    .size()
)

one_time_customers = (orders_per_customer == 1).sum()

repeat_customers = (orders_per_customer >= 2).sum()

repeat_customer_rate = (
    repeat_customers / total_customers * 100
    if total_customers else 0
)

one_time_customer_rate = (
    one_time_customers / total_customers * 100
    if total_customers else 0
)

average_orders_per_customer = (
    orders_per_customer.mean()
    if total_customers else 0
)

print("Total unique customers:", total_customers)
print("One-time customers:", one_time_customers)
print("Repeat customers:", repeat_customers)

print(
    f"Repeat customer rate: {repeat_customer_rate:.2f}%"
)

print(
    f"One-time customer rate: {one_time_customer_rate:.2f}%"
)

print(
    f"Average orders per customer: "
    f"{average_orders_per_customer:.2f}"
)


# 7. CUSTOMER-LEVEL SUMMARY

print("\n6. CREATING CUSTOMER-LEVEL SUMMARY")

customer_summary = (
    customer_orders.groupby("customer_id")
    .agg(
        total_orders=("customer_id", "size"),
        delivered_orders=(
            "status",
            lambda x: (x == "DELIVERED").sum()
        ),
        cancelled_orders=(
            "status",
            lambda x: (x == "CANCELLED").sum()
        ),
        refunded_orders=(
            "status",
            lambda x: (x == "REFUNDED").sum()
        ),
        first_order_date=("created_at", "min"),
        last_order_date=("created_at", "max"),
        city=("city", "last")
    )
)

delivered_gmv = (
    customer_orders[
        customer_orders["status"] == "DELIVERED"
    ]
    .groupby("customer_id")["gmv"]
    .sum()
)

customer_summary["delivered_gmv"] = (
    delivered_gmv.reindex(customer_summary.index)
    .fillna(0)
)

customer_summary["customer_type"] = pd.cut(
    customer_summary["total_orders"],
    bins=[0, 1, 5, 10, float("inf")],
    labels=[
        "One-time",
        "Occasional",
        "Frequent",
        "Loyal"
    ]
)

customer_summary["first_order_date"] = (
    customer_summary["first_order_date"]
    .dt.tz_convert("Asia/Kolkata")
)

customer_summary["last_order_date"] = (
    customer_summary["last_order_date"]
    .dt.tz_convert("Asia/Kolkata")
)

customer_summary["customer_lifetime_days"] = (
    customer_summary["last_order_date"]
    - customer_summary["first_order_date"]
).dt.days

customer_summary = customer_summary.reset_index()

customer_summary.to_csv(
    OUTPUT_DIR / "customer_level_summary.csv",
    index=False
)

print("Customer-level summary saved.")
print(customer_summary.head(10).to_string(index=False))


# 8. CUSTOMER SEGMENTATION

print("\n7. CUSTOMER SEGMENTATION")

segment_summary = (
    customer_summary.groupby(
        "customer_type",
        observed=False
    )
    .agg(
        customers=("customer_id", "count"),
        total_orders=("total_orders", "sum"),
        delivered_gmv=("delivered_gmv", "sum"),
        avg_orders_per_customer=("total_orders", "mean"),
        avg_delivered_gmv=("delivered_gmv", "mean")
    )
)

segment_summary["customer_percentage"] = (
    segment_summary["customers"]
    / total_customers * 100
).round(2)

segment_summary["gmv_percentage"] = (
    segment_summary["delivered_gmv"]
    / customer_summary["delivered_gmv"].sum() * 100
).round(2)

segment_summary = segment_summary.round(2)

print(segment_summary.to_string())

segment_summary.to_csv(
    OUTPUT_DIR / "customer_segment_summary.csv"
)


# 9. CITY-WISE CUSTOMER BEHAVIOR

print("\n8. CITY-WISE CUSTOMER BEHAVIOR")

city_customer_summary = (
    customer_summary.groupby("city")
    .agg(
        unique_customers=("customer_id", "nunique"),
        total_orders=("total_orders", "sum"),
        repeat_customers=(
            "total_orders",
            lambda x: (x >= 2).sum()
        ),
        delivered_gmv=("delivered_gmv", "sum"),
        avg_orders_per_customer=("total_orders", "mean")
    )
)

city_customer_summary["repeat_customer_rate_pct"] = (
    city_customer_summary["repeat_customers"]
    / city_customer_summary["unique_customers"] * 100
)

city_customer_summary = city_customer_summary.round(2)

print(city_customer_summary.to_string())

city_customer_summary.to_csv(
    OUTPUT_DIR / "city_customer_summary.csv"
)


# 10. MONTHLY CUSTOMER ACTIVITY

print("\n9. MONTHLY CUSTOMER ACTIVITY")

customer_orders["order_month"] = (
    customer_orders["created_at"]
    .dt.tz_convert("Asia/Kolkata")
    .dt.strftime("%Y-%m")
)

monthly_activity = (
    customer_orders.groupby("order_month")
    .agg(
        total_orders=("customer_id", "size"),
        unique_customers=("customer_id", "nunique")
    )
)

monthly_activity["orders_per_customer"] = (
    monthly_activity["total_orders"]
    / monthly_activity["unique_customers"]
)

monthly_activity = monthly_activity.round(2)

print(monthly_activity.to_string())

monthly_activity.to_csv(
    OUTPUT_DIR / "monthly_customer_activity.csv"
)


# 11. CUSTOMER PURCHASE FREQUENCY

print("\n10. CUSTOMER PURCHASE FREQUENCY")

frequency_distribution = (
    orders_per_customer
    .value_counts()
    .sort_index()
    .rename_axis("number_of_orders")
    .reset_index(name="customer_count")
)

frequency_distribution["customer_percentage"] = (
    frequency_distribution["customer_count"]
    / total_customers * 100
).round(2)

print(frequency_distribution.to_string(index=False))

frequency_distribution.to_csv(
    OUTPUT_DIR / "customer_purchase_frequency.csv",
    index=False
)


# 12. TOP CUSTOMERS BY DELIVERED GMV

print("\n11. TOP 10 CUSTOMERS BY DELIVERED GMV")

top_customers = customer_summary.sort_values(
    "delivered_gmv",
    ascending=False
).head(10)

print(
    top_customers[
        [
            "customer_id",
            "total_orders",
            "delivered_orders",
            "delivered_gmv",
            "customer_type"
        ]
    ].to_string(index=False)
)

top_customers.to_csv(
    OUTPUT_DIR / "top_10_customers.csv",
    index=False
)


# 13. OVERALL CUSTOMER SUMMARY

print("\n12. OVERALL CUSTOMER ANALYSIS SUMMARY")

summary = {
    "production_orders": int(len(production)),
    "orders_with_missing_customer_id": int(
        missing_customer_ids
    ),
    "total_unique_customers": int(total_customers),
    "one_time_customers": int(one_time_customers),
    "repeat_customers": int(repeat_customers),
    "one_time_customer_rate_pct": round(
        one_time_customer_rate, 2
    ),
    "repeat_customer_rate_pct": round(
        repeat_customer_rate, 2
    ),
    "average_orders_per_customer": round(
        average_orders_per_customer, 2
    ),
    "total_delivered_gmv": round(
        customer_summary["delivered_gmv"].sum(), 2
    )
}

print(json.dumps(summary, indent=4))

with open(
    OUTPUT_DIR / "customer_analysis_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4)


# 14. FINAL OUTPUT SUMMARY

print("\n13. OUTPUT FILES")

for file in sorted(OUTPUT_DIR.iterdir()):
    print("-", file.name)

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("CUSTOMER BEHAVIOR ANALYSIS COMPLETED SUCCESSFULLY")
print("=" * 70)
