
import json
from pathlib import Path

import pandas as pd


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# DELIVERY PERFORMANCE DEEP DIVE
# ============================================================

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - DELIVERY PERFORMANCE ANALYSIS")
print("=" * 70)


# 1. PROJECT PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = BASE_DIR / "data" / "processed" / "orders_cleaned.csv"

OUTPUT_DIR = BASE_DIR / "outputs" / "delivery_performance"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. LOAD DATA

print("\n1. LOADING CLEANED ORDERS")

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"File not found: {INPUT_FILE}")

orders = pd.read_csv(INPUT_FILE)

print("Total records loaded:", len(orders))


# 3. VALIDATE REQUIRED COLUMNS

print("\n2. VALIDATING REQUIRED COLUMNS")

required_columns = [
    "is_test",
    "status",
    "city",
    "created_at",
    "delivered_minutes",
    "promised_minutes"
]

missing_columns = [
    col for col in required_columns
    if col not in orders.columns
]

if missing_columns:
    raise ValueError(
        f"Missing required columns: {missing_columns}"
    )

print("Required columns validated successfully.")


# 4. FILTER PRODUCTION DELIVERED ORDERS

print("\n3. FILTERING PRODUCTION DELIVERED ORDERS")

orders["is_test"] = orders["is_test"].astype(bool)

production = orders[
    orders["is_test"] == False
].copy()

delivered = production[
    production["status"] == "DELIVERED"
].copy()

delivered["delivered_minutes"] = pd.to_numeric(
    delivered["delivered_minutes"],
    errors="coerce"
)

delivered["promised_minutes"] = pd.to_numeric(
    delivered["promised_minutes"],
    errors="coerce"
)

print("Production orders:", len(production))
print("Delivered production orders:", len(delivered))

missing_delivery = delivered["delivered_minutes"].isna().sum()
missing_promised = delivered["promised_minutes"].isna().sum()

print("Missing actual delivery times:", missing_delivery)
print("Missing promised delivery times:", missing_promised)

if missing_delivery > 0 or missing_promised > 0:
    raise ValueError(
        "Delivered orders contain missing delivery-time values. "
        "Investigate before calculating delivery performance."
    )


# 5. CALCULATE DELIVERY PERFORMANCE

print("\n4. CALCULATING DELIVERY PERFORMANCE")

delivered["delay_minutes"] = (
    delivered["delivered_minutes"]
    - delivered["promised_minutes"]
)

delivered["delivery_result"] = (
    delivered["delay_minutes"] > 0
).map({
    True: "Late",
    False: "On Time"
})

total_delivered = len(delivered)

on_time_orders = (
    delivered["delivery_result"] == "On Time"
).sum()

late_orders = (
    delivered["delivery_result"] == "Late"
).sum()

on_time_rate = (
    on_time_orders / total_delivered * 100
    if total_delivered else 0
)

late_rate = (
    late_orders / total_delivered * 100
    if total_delivered else 0
)

print("Total delivered orders:", total_delivered)
print("On-time orders:", on_time_orders)
print("Late orders:", late_orders)
print(f"On-time delivery rate: {on_time_rate:.2f}%")
print(f"Late delivery rate: {late_rate:.2f}%")


# 6. DELIVERY TIME STATISTICS

print("\n5. DELIVERY TIME STATISTICS")

delivery_stats = {
    "total_delivered_orders": int(total_delivered),
    "average_delivery_minutes": round(
        delivered["delivered_minutes"].mean(), 2
    ),
    "median_delivery_minutes": round(
        delivered["delivered_minutes"].median(), 2
    ),
    "minimum_delivery_minutes": round(
        delivered["delivered_minutes"].min(), 2
    ),
    "maximum_delivery_minutes": round(
        delivered["delivered_minutes"].max(), 2
    ),
    "average_promised_minutes": round(
        delivered["promised_minutes"].mean(), 2
    ),
    "average_delay_minutes": round(
        delivered["delay_minutes"].mean(), 2
    ),
    "on_time_orders": int(on_time_orders),
    "late_orders": int(late_orders),
    "on_time_delivery_rate_pct": round(on_time_rate, 2),
    "late_delivery_rate_pct": round(late_rate, 2)
}

for metric, value in delivery_stats.items():
    print(f"{metric}: {value}")


# 7. CITY-WISE DELIVERY PERFORMANCE

print("\n6. CITY-WISE DELIVERY PERFORMANCE")

city_performance = (
    delivered.groupby("city")
    .agg(
        total_delivered_orders=("status", "count"),
        on_time_orders=("delivery_result",
                        lambda x: (x == "On Time").sum()),
        late_orders=("delivery_result",
                     lambda x: (x == "Late").sum()),
        avg_delivery_minutes=("delivered_minutes", "mean"),
        avg_promised_minutes=("promised_minutes", "mean"),
        avg_delay_minutes=("delay_minutes", "mean")
    )
)

city_performance["on_time_rate_pct"] = (
    city_performance["on_time_orders"]
    / city_performance["total_delivered_orders"] * 100
)

city_performance["late_rate_pct"] = (
    city_performance["late_orders"]
    / city_performance["total_delivered_orders"] * 100
)

city_performance = city_performance.round(2)

print(city_performance.to_string())

city_performance.to_csv(
    OUTPUT_DIR / "city_delivery_performance.csv"
)


# 8. HOURLY DELIVERY PERFORMANCE

print("\n7. HOURLY DELIVERY PERFORMANCE")

delivered["created_at"] = pd.to_datetime(
    delivered["created_at"],
    utc=True,
    errors="raise"
)

delivered["order_hour"] = (
    delivered["created_at"]
    .dt.tz_convert("Asia/Kolkata")
    .dt.hour
)

hourly_performance = (
    delivered.groupby("order_hour")
    .agg(
        total_delivered_orders=("status", "count"),
        on_time_orders=("delivery_result",
                        lambda x: (x == "On Time").sum()),
        late_orders=("delivery_result",
                     lambda x: (x == "Late").sum()),
        avg_delivery_minutes=("delivered_minutes", "mean"),
        avg_delay_minutes=("delay_minutes", "mean")
    )
)

hourly_performance["on_time_rate_pct"] = (
    hourly_performance["on_time_orders"]
    / hourly_performance["total_delivered_orders"] * 100
)

hourly_performance["late_rate_pct"] = (
    hourly_performance["late_orders"]
    / hourly_performance["total_delivered_orders"] * 100
)

hourly_performance = hourly_performance.round(2)

print(hourly_performance.to_string())

hourly_performance.to_csv(
    OUTPUT_DIR / "hourly_delivery_performance.csv"
)


# 9. DELIVERY TIME DISTRIBUTION

print("\n8. DELIVERY TIME DISTRIBUTION")

bins = [0, 5, 10, 15, 20, 25, float("inf")]

labels = [
    "0-5 minutes",
    "6-10 minutes",
    "11-15 minutes",
    "16-20 minutes",
    "21-25 minutes",
    "Above 25 minutes"
]

delivered["delivery_time_range"] = pd.cut(
    delivered["delivered_minutes"],
    bins=bins,
    labels=labels,
    include_lowest=True
)

delivery_distribution = (
    delivered["delivery_time_range"]
    .value_counts(sort=False)
    .rename_axis("delivery_time_range")
    .reset_index(name="order_count")
)

delivery_distribution["percentage"] = (
    delivery_distribution["order_count"]
    / total_delivered * 100
).round(2)

print(delivery_distribution.to_string(index=False))

delivery_distribution.to_csv(
    OUTPUT_DIR / "delivery_time_distribution.csv",
    index=False
)


# 10. DELAY SEVERITY ANALYSIS

print("\n9. DELAY SEVERITY ANALYSIS")

late = delivered[
    delivered["delay_minutes"] > 0
].copy()

delay_bins = [0, 2, 5, 10, 15, float("inf")]

delay_labels = [
    "1-2 minutes",
    "3-5 minutes",
    "6-10 minutes",
    "11-15 minutes",
    "Above 15 minutes"
]

late["delay_range"] = pd.cut(
    late["delay_minutes"],
    bins=delay_bins,
    labels=delay_labels,
    include_lowest=False
)

delay_distribution = (
    late["delay_range"]
    .value_counts(sort=False)
    .rename_axis("delay_range")
    .reset_index(name="order_count")
)

delay_distribution["percentage_of_late_orders"] = (
    delay_distribution["order_count"]
    / len(late) * 100
).round(2) if len(late) else 0

print(delay_distribution.to_string(index=False))

delay_distribution.to_csv(
    OUTPUT_DIR / "delay_severity_distribution.csv",
    index=False
)


# 11. IDENTIFY PERFORMANCE ISSUES

print("\n10. KEY PERFORMANCE FINDINGS")

worst_city = city_performance["late_rate_pct"].idxmax()
best_city = city_performance["on_time_rate_pct"].idxmax()

worst_hour = hourly_performance["late_rate_pct"].idxmax()
best_hour = hourly_performance["on_time_rate_pct"].idxmax()

print("City with highest late delivery rate:", worst_city)
print(
    "Late delivery rate:",
    city_performance.loc[worst_city, "late_rate_pct"], "%"
)

print("City with highest on-time delivery rate:", best_city)
print(
    "On-time delivery rate:",
    city_performance.loc[best_city, "on_time_rate_pct"], "%"
)

print("Hour with highest late delivery rate:", worst_hour)
print(
    "Late delivery rate:",
    hourly_performance.loc[worst_hour, "late_rate_pct"], "%"
)

print("Hour with highest on-time delivery rate:", best_hour)
print(
    "On-time delivery rate:",
    hourly_performance.loc[best_hour, "on_time_rate_pct"], "%"
)


# 12. SAVE FINAL SUMMARY

print("\n11. SAVING DELIVERY PERFORMANCE SUMMARY")

delivery_stats["worst_performing_city"] = str(worst_city)
delivery_stats["best_performing_city"] = str(best_city)
delivery_stats["worst_performing_hour"] = int(worst_hour)
delivery_stats["best_performing_hour"] = int(best_hour)

with open(
    OUTPUT_DIR / "delivery_performance_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(
        delivery_stats,
        file,
        indent=4
    )

print("All delivery performance reports saved successfully.")

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("DELIVERY PERFORMANCE ANALYSIS COMPLETED SUCCESSFULLY")
print("=" * 70)
