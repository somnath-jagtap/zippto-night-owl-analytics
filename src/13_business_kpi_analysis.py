
import pandas as pd
import json
from pathlib import Path

# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS - BUSINESS KPI ANALYSIS
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR = BASE_DIR / "outputs" / "business_kpis"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - BUSINESS KPI ANALYSIS")
print("=" * 70)

# 1. LOAD DATA
print("\n1. LOADING CLEANED DATA")

orders = pd.read_csv(PROCESSED_DIR / "orders_cleaned.csv")

orders["created_at"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="raise"
)

print("Orders loaded:", len(orders))

# 2. EXCLUDE TEST ORDERS
print("\n2. FILTERING PRODUCTION ORDERS")

production = orders[orders["is_test"] == False].copy()

print("Total orders:", len(orders))
print("Test orders excluded:", len(orders) - len(production))
print("Production orders:", len(production))

# 3. ORDER STATUS KPIs
print("\n3. ORDER STATUS KPIs")

total_orders = len(production)

status_counts = production["status"].value_counts()

delivered_count = int(status_counts.get("DELIVERED", 0))
cancelled_count = int(status_counts.get("CANCELLED", 0))
refunded_count = int(status_counts.get("REFUNDED", 0))

delivery_rate = delivered_count / total_orders * 100
cancellation_rate = cancelled_count / total_orders * 100
refund_rate = refunded_count / total_orders * 100

status_kpis = pd.DataFrame({
    "status": status_counts.index,
    "order_count": status_counts.values
})

status_kpis["percentage"] = (
    status_kpis["order_count"] / total_orders * 100
).round(2)

print(status_kpis.to_string(index=False))

# 4. FINANCIAL KPIs
print("\n4. FINANCIAL KPIs")

delivered = production[
    production["status"] == "DELIVERED"
].copy()

delivered_gmv = delivered["gmv"].sum()
average_order_value = (
    delivered_gmv / len(delivered)
    if len(delivered) > 0 else 0
)

total_delivered_discount = delivered["discount"].sum()
average_discount = delivered["discount"].mean()

total_delivery_fees = delivered["delivery_fee"].sum()

print("Delivered GMV:", round(delivered_gmv, 2))
print("Average Order Value:", round(average_order_value, 2))
print("Total Delivered Order Discounts:", round(total_delivered_discount, 2))
print("Average Discount:", round(average_discount, 2))
print("Total Delivery Fees:", round(total_delivery_fees, 2))

# 5. DELIVERY PERFORMANCE KPIs
print("\n5. DELIVERY PERFORMANCE KPIs")

valid_delivery = delivered[
    delivered["delivered_minutes"].notna()
].copy()

average_delivery_time = valid_delivery["delivered_minutes"].mean()
median_delivery_time = valid_delivery["delivered_minutes"].median()

on_time_orders = valid_delivery[
    valid_delivery["delivered_minutes"]
    <= valid_delivery["promised_minutes"]
]

late_orders = valid_delivery[
    valid_delivery["delivered_minutes"]
    > valid_delivery["promised_minutes"]
]

on_time_count = len(on_time_orders)
late_count = len(late_orders)

on_time_rate = (
    on_time_count / len(valid_delivery) * 100
    if len(valid_delivery) > 0 else 0
)

late_rate = (
    late_count / len(valid_delivery) * 100
    if len(valid_delivery) > 0 else 0
)

print("Orders with valid delivery time:", len(valid_delivery))
print("Average delivery time:", round(average_delivery_time, 2))
print("Median delivery time:", round(median_delivery_time, 2))
print("On-time orders:", on_time_count)
print("Late orders:", late_count)
print("On-time delivery rate:", round(on_time_rate, 2), "%")
print("Late delivery rate:", round(late_rate, 2), "%")

# 6. CITY-WISE BUSINESS PERFORMANCE
print("\n6. CITY-WISE BUSINESS PERFORMANCE")

city_kpis = production.groupby("city").agg(
    total_orders=("order_id", "count"),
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
    )
)

city_gmv = delivered.groupby("city")["gmv"].sum()
city_discount = delivered.groupby("city")["discount"].sum()
city_delivery = delivered.groupby("city")["delivered_minutes"].mean()

city_kpis["delivered_gmv"] = city_gmv
city_kpis["total_discount"] = city_discount
city_kpis["avg_delivery_minutes"] = city_delivery

city_kpis["delivery_rate_pct"] = (
    city_kpis["delivered_orders"]
    / city_kpis["total_orders"] * 100
)

city_kpis["cancellation_rate_pct"] = (
    city_kpis["cancelled_orders"]
    / city_kpis["total_orders"] * 100
)

city_kpis["refund_rate_pct"] = (
    city_kpis["refunded_orders"]
    / city_kpis["total_orders"] * 100
)

city_kpis = city_kpis.round(2)

print(city_kpis.to_string())

city_kpis.to_csv(
    OUTPUT_DIR / "city_business_kpis.csv"
)

# 7. DAILY BUSINESS PERFORMANCE
print("\n7. DAILY BUSINESS PERFORMANCE")

production["order_date"] = (
    production["created_at"]
    .dt.tz_convert("Asia/Kolkata")
    .dt.date
)

daily_kpis = production.groupby("order_date").agg(
    total_orders=("order_id", "count"),
    delivered_orders=(
        "status",
        lambda x: (x == "DELIVERED").sum()
    )
)

daily_gmv = (
    delivered.groupby(
        delivered["created_at"]
        .dt.tz_convert("Asia/Kolkata")
        .dt.date
    )["gmv"]
    .sum()
)

daily_kpis["delivered_gmv"] = daily_gmv
daily_kpis = daily_kpis.fillna(0).round(2)

print("\nFirst 10 days:")
print(daily_kpis.head(10).to_string())

daily_kpis.to_csv(
    OUTPUT_DIR / "daily_business_kpis.csv"
)

# 8. HOURLY BUSINESS PERFORMANCE
print("\n8. HOURLY BUSINESS PERFORMANCE")

production["order_hour"] = (
    production["created_at"]
    .dt.tz_convert("Asia/Kolkata")
    .dt.hour
)

hourly_kpis = production.groupby("order_hour").agg(
    total_orders=("order_id", "count"),
    delivered_orders=(
        "status",
        lambda x: (x == "DELIVERED").sum()
    )
)

hourly_gmv = (
    delivered.groupby(
        delivered["created_at"]
        .dt.tz_convert("Asia/Kolkata")
        .dt.hour
    )["gmv"]
    .sum()
)

hourly_kpis["delivered_gmv"] = hourly_gmv
hourly_kpis = hourly_kpis.reindex(
    range(24),
    fill_value=0
).round(2)

print(hourly_kpis.to_string())

hourly_kpis.to_csv(
    OUTPUT_DIR / "hourly_business_kpis.csv"
)

# 9. PROMOTION PERFORMANCE
print("\n9. PROMOTION PERFORMANCE")

promo_delivered = delivered[
    delivered["promo_code"].notna()
]

non_promo_delivered = delivered[
    delivered["promo_code"].isna()
]

promo_kpis = pd.DataFrame({
    "category": ["With Promo", "Without Promo"],
    "delivered_orders": [
        len(promo_delivered),
        len(non_promo_delivered)
    ],
    "total_gmv": [
        promo_delivered["gmv"].sum(),
        non_promo_delivered["gmv"].sum()
    ],
    "total_discount": [
        promo_delivered["discount"].sum(),
        non_promo_delivered["discount"].sum()
    ]
})

promo_kpis["average_order_value"] = (
    promo_kpis["total_gmv"]
    / promo_kpis["delivered_orders"]
)

promo_kpis = promo_kpis.round(2)

print(promo_kpis.to_string(index=False))

promo_kpis.to_csv(
    OUTPUT_DIR / "promotion_business_kpis.csv",
    index=False
)

# 10. OVERALL BUSINESS KPI SUMMARY
print("\n10. OVERALL BUSINESS KPI SUMMARY")

summary = {
    "total_production_orders": int(total_orders),
    "test_orders_excluded": int(len(orders) - len(production)),
    "delivered_orders": int(delivered_count),
    "cancelled_orders": int(cancelled_count),
    "refunded_orders": int(refunded_count),
    "delivery_rate_pct": round(delivery_rate, 2),
    "cancellation_rate_pct": round(cancellation_rate, 2),
    "refund_rate_pct": round(refund_rate, 2),
    "delivered_gmv": round(float(delivered_gmv), 2),
    "average_order_value": round(float(average_order_value), 2),
    "total_delivered_discount": round(float(total_delivered_discount), 2),
    "total_delivery_fees": round(float(total_delivery_fees), 2),
    "average_delivery_minutes": round(float(average_delivery_time), 2),
    "median_delivery_minutes": round(float(median_delivery_time), 2),
    "on_time_orders": int(on_time_count),
    "late_orders": int(late_count),
    "on_time_delivery_rate_pct": round(on_time_rate, 2),
    "late_delivery_rate_pct": round(late_rate, 2)
}

print(json.dumps(summary, indent=4))

with open(
    OUTPUT_DIR / "overall_business_kpi_summary.json",
    "w"
) as file:
    json.dump(summary, file, indent=4)

# 11. SAVE STATUS KPIs
status_kpis.to_csv(
    OUTPUT_DIR / "order_status_kpis.csv",
    index=False
)

print("\n11. OUTPUT FILES SAVED")

print("Output folder:", OUTPUT_DIR)

print("\n" + "=" * 70)
print("BUSINESS KPI ANALYSIS COMPLETED SUCCESSFULLY")
print("=" * 70)
