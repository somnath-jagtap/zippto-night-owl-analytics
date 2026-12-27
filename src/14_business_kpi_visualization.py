
import json
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS - BUSINESS KPI VISUALIZATION
# ============================================================

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - BUSINESS KPI VISUALIZATION")
print("=" * 70)

# 1. PROJECT PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "outputs" / "business_kpis"
OUTPUT_DIR = BASE_DIR / "outputs" / "business_kpi_visualizations"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. LOAD ACTUAL SCRIPT 13 OUTPUT FILES

print("\n1. LOADING BUSINESS KPI DATA")

with open(
    INPUT_DIR / "overall_business_kpi_summary.json",
    "r",
    encoding="utf-8"
) as file:
    kpi = json.load(file)

city = pd.read_csv(INPUT_DIR / "city_business_kpis.csv")
daily = pd.read_csv(INPUT_DIR / "daily_business_kpis.csv")
hourly = pd.read_csv(INPUT_DIR / "hourly_business_kpis.csv")
status = pd.read_csv(INPUT_DIR / "order_status_kpis.csv")
promotion = pd.read_csv(INPUT_DIR / "promotion_business_kpis.csv")

print("All six KPI datasets loaded successfully.")
print("City records:", len(city))
print("Daily records:", len(daily))
print("Hourly records:", len(hourly))
print("Status records:", len(status))
print("Promotion records:", len(promotion))


# 3. VALIDATE REQUIRED COLUMNS

required_columns = {
    "city": ["city", "delivered_gmv", "delivery_rate_pct"],
    "daily": ["order_date", "total_orders"],
    "hourly": ["order_hour", "total_orders"],
    "status": ["status", "order_count"],
    "promotion": ["category", "delivered_orders"],
}

datasets = {
    "city": city,
    "daily": daily,
    "hourly": hourly,
    "status": status,
    "promotion": promotion,
}

for dataset_name, columns in required_columns.items():
    missing = [
        column for column in columns
        if column not in datasets[dataset_name].columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in {dataset_name}: {missing}"
        )

print("Column validation passed.")


# 4. VISUALIZATION SETTINGS

sns.set_theme(style="whitegrid")

plt.rcParams["figure.figsize"] = (12, 6)
plt.rcParams["figure.dpi"] = 120
plt.rcParams["axes.titlesize"] = 15
plt.rcParams["axes.labelsize"] = 11


def save_chart(filename):
    plt.tight_layout()
    plt.savefig(
        OUTPUT_DIR / filename,
        bbox_inches="tight"
    )
    plt.close()
    print("Saved:", filename)


# 5. ORDER STATUS DISTRIBUTION

print("\n2. CREATING ORDER STATUS CHART")

plt.figure()

plt.pie(
    status["order_count"],
    labels=status["status"],
    autopct="%1.1f%%",
    startangle=90
)

plt.title("Production Order Status Distribution")

save_chart("01_order_status_distribution.png")


# 6. CITY-WISE DELIVERED GMV

print("\n3. CREATING CITY GMV CHART")

city = city.sort_values(
    "delivered_gmv",
    ascending=False
)

plt.figure()

sns.barplot(
    data=city,
    x="city",
    y="delivered_gmv"
)

plt.title("City-wise Delivered GMV")
plt.xlabel("City")
plt.ylabel("Delivered GMV (INR)")
plt.xticks(rotation=15)

save_chart("02_city_delivered_gmv.png")


# 7. CITY-WISE DELIVERY RATE

print("\n4. CREATING CITY DELIVERY RATE CHART")

plt.figure()

sns.barplot(
    data=city,
    x="city",
    y="delivery_rate_pct"
)

plt.title("City-wise Delivery Rate")
plt.xlabel("City")
plt.ylabel("Delivery Rate (%)")
plt.ylim(0, 100)
plt.xticks(rotation=15)

save_chart("03_city_delivery_rate.png")


# 8. DAILY ORDER TREND

print("\n5. CREATING DAILY ORDER TREND")

daily["order_date"] = pd.to_datetime(daily["order_date"])

plt.figure(figsize=(14, 6))

sns.lineplot(
    data=daily,
    x="order_date",
    y="total_orders",
    marker="o"
)

plt.title("Daily Production Order Trend")
plt.xlabel("Order Date")
plt.ylabel("Total Orders")
plt.xticks(rotation=45)

save_chart("04_daily_order_trend.png")


# 9. HOURLY ORDER TREND

print("\n6. CREATING HOURLY ORDER TREND")

hourly["order_hour"] = pd.to_numeric(
    hourly["order_hour"]
)

plt.figure()

sns.barplot(
    data=hourly,
    x="order_hour",
    y="total_orders"
)

plt.title("Hourly Production Order Distribution")
plt.xlabel("Hour of Day (IST)")
plt.ylabel("Total Orders")
plt.xticks(range(24))

save_chart("05_hourly_order_trend.png")


# 10. ON-TIME VS LATE DELIVERY

print("\n7. CREATING DELIVERY PERFORMANCE CHART")

delivery_data = pd.DataFrame({
    "Delivery Type": ["On Time", "Late"],
    "Orders": [
        kpi["on_time_orders"],
        kpi["late_orders"]
    ]
})

plt.figure()

sns.barplot(
    data=delivery_data,
    x="Delivery Type",
    y="Orders"
)

plt.title("On-time vs Late Deliveries")
plt.xlabel("Delivery Performance")
plt.ylabel("Number of Orders")

save_chart("06_delivery_performance.png")


# 11. PROMOTION PERFORMANCE

print("\n8. CREATING PROMOTION PERFORMANCE CHART")

plt.figure()

sns.barplot(
    data=promotion,
    x="category",
    y="delivered_orders"
)

plt.title("Delivered Orders: Promo vs Non-Promo")
plt.xlabel("Promotion Category")
plt.ylabel("Delivered Orders")
plt.xticks(rotation=10)

save_chart("07_promotion_performance.png")


# 12. OVERALL KPI SUMMARY

print("\n9. CREATING OVERALL KPI SUMMARY")

summary_data = pd.DataFrame({
    "Metric": [
        "Delivery Rate",
        "On-time Delivery",
        "Cancellation Rate",
        "Refund Rate"
    ],
    "Percentage": [
        kpi["delivery_rate_pct"],
        kpi["on_time_delivery_rate_pct"],
        kpi["cancellation_rate_pct"],
        kpi["refund_rate_pct"]
    ]
})

plt.figure()

sns.barplot(
    data=summary_data,
    x="Metric",
    y="Percentage"
)

plt.title("Overall Business Performance KPIs")
plt.xlabel("Business KPI")
plt.ylabel("Percentage (%)")
plt.ylim(0, 100)
plt.xticks(rotation=15)

save_chart("08_overall_kpi_summary.png")


# 13. FINAL OUTPUT SUMMARY

print("\n10. VISUALIZATION SUMMARY")

chart_files = sorted(
    OUTPUT_DIR.glob("*.png")
)

print("Total charts generated:", len(chart_files))

for chart in chart_files:
    print("-", chart.name)

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("BUSINESS KPI VISUALIZATION COMPLETED SUCCESSFULLY")
print("=" * 70)
