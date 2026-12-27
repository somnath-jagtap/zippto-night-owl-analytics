
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# DELIVERY PERFORMANCE VISUALIZATION
# ============================================================

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - DELIVERY PERFORMANCE VISUALIZATION")
print("=" * 70)


# 1. PROJECT PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "outputs" / "delivery_performance"

OUTPUT_DIR = (
    BASE_DIR / "outputs" / "delivery_performance_visualizations"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. LOAD DATASETS

print("\n1. LOADING DELIVERY PERFORMANCE DATA")

city = pd.read_csv(
    INPUT_DIR / "city_delivery_performance.csv"
)

hourly = pd.read_csv(
    INPUT_DIR / "hourly_delivery_performance.csv"
)

delivery_distribution = pd.read_csv(
    INPUT_DIR / "delivery_time_distribution.csv"
)

delay_distribution = pd.read_csv(
    INPUT_DIR / "delay_severity_distribution.csv"
)

print("All delivery performance datasets loaded.")
print("City records:", len(city))
print("Hourly records:", len(hourly))
print("Delivery time categories:", len(delivery_distribution))
print("Delay severity categories:", len(delay_distribution))


# 3. VALIDATE COLUMNS

print("\n2. VALIDATING DATA")

required_columns = {
    "city": [
        "city",
        "on_time_rate_pct",
        "late_rate_pct",
        "avg_delivery_minutes",
        "avg_promised_minutes"
    ],
    "hourly": [
        "order_hour",
        "on_time_rate_pct",
        "late_rate_pct",
        "total_delivered_orders"
    ],
    "delivery_distribution": [
        "delivery_time_range",
        "order_count",
        "percentage"
    ],
    "delay_distribution": [
        "delay_range",
        "order_count",
        "percentage_of_late_orders"
    ]
}

datasets = {
    "city": city,
    "hourly": hourly,
    "delivery_distribution": delivery_distribution,
    "delay_distribution": delay_distribution
}

for name, columns in required_columns.items():

    missing = [
        column for column in columns
        if column not in datasets[name].columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in {name}: {missing}"
        )

print("All required columns validated successfully.")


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


# 5. CITY-WISE ON-TIME DELIVERY RATE

print("\n3. CREATING CITY-WISE DELIVERY CHART")

city = city.sort_values(
    "on_time_rate_pct",
    ascending=False
)

plt.figure()

sns.barplot(
    data=city,
    x="city",
    y="on_time_rate_pct"
)

plt.title("City-wise On-time Delivery Rate")
plt.xlabel("City")
plt.ylabel("On-time Delivery Rate (%)")
plt.ylim(0, 100)

save_chart("01_city_on_time_delivery.png")


# 6. CITY-WISE LATE DELIVERY RATE

print("\n4. CREATING CITY-WISE LATE DELIVERY CHART")

city_late = city.sort_values(
    "late_rate_pct",
    ascending=False
)

plt.figure()

sns.barplot(
    data=city_late,
    x="city",
    y="late_rate_pct"
)

plt.title("City-wise Late Delivery Rate")
plt.xlabel("City")
plt.ylabel("Late Delivery Rate (%)")
plt.ylim(0, 100)

save_chart("02_city_late_delivery.png")


# 7. HOURLY DELIVERY PERFORMANCE

print("\n5. CREATING HOURLY DELIVERY PERFORMANCE CHART")

hourly = hourly.sort_values("order_hour")

plt.figure(figsize=(14, 6))

sns.lineplot(
    data=hourly,
    x="order_hour",
    y="on_time_rate_pct",
    marker="o",
    label="On-time rate"
)

sns.lineplot(
    data=hourly,
    x="order_hour",
    y="late_rate_pct",
    marker="o",
    label="Late rate"
)

plt.title("Hourly Delivery Performance")
plt.xlabel("Hour of Day (IST)")
plt.ylabel("Delivery Rate (%)")
plt.xticks(range(24))
plt.ylim(0, 100)
plt.legend()

save_chart("03_hourly_delivery_performance.png")


# 8. ACTUAL VS PROMISED DELIVERY TIME BY CITY

print("\n6. CREATING ACTUAL VS PROMISED TIME CHART")

city_comparison = city.melt(
    id_vars="city",
    value_vars=[
        "avg_delivery_minutes",
        "avg_promised_minutes"
    ],
    var_name="delivery_type",
    value_name="minutes"
)

city_comparison["delivery_type"] = (
    city_comparison["delivery_type"].map({
        "avg_delivery_minutes": "Actual Delivery",
        "avg_promised_minutes": "Promised Delivery"
    })
)

plt.figure()

sns.barplot(
    data=city_comparison,
    x="city",
    y="minutes",
    hue="delivery_type"
)

plt.title("Average Actual vs Promised Delivery Time")
plt.xlabel("City")
plt.ylabel("Average Minutes")
plt.legend(title="Delivery Type")

save_chart("04_actual_vs_promised_delivery.png")


# 9. DELIVERY TIME DISTRIBUTION

print("\n7. CREATING DELIVERY TIME DISTRIBUTION CHART")

plt.figure(figsize=(12, 6))

sns.barplot(
    data=delivery_distribution,
    x="delivery_time_range",
    y="order_count"
)

plt.title("Distribution of Actual Delivery Times")
plt.xlabel("Delivery Time Range")
plt.ylabel("Number of Orders")
plt.xticks(rotation=15)

save_chart("05_delivery_time_distribution.png")


# 10. DELAY SEVERITY DISTRIBUTION

print("\n8. CREATING DELAY SEVERITY CHART")

plt.figure(figsize=(12, 6))

sns.barplot(
    data=delay_distribution,
    x="delay_range",
    y="order_count"
)

plt.title("Late Delivery Severity Distribution")
plt.xlabel("Delay Duration")
plt.ylabel("Number of Late Orders")
plt.xticks(rotation=15)

save_chart("06_delay_severity_distribution.png")


# 11. ON-TIME VS LATE ORDERS BY CITY

print("\n9. CREATING CITY-WISE ORDER COMPARISON")

city_orders = city.melt(
    id_vars="city",
    value_vars=["on_time_orders", "late_orders"],
    var_name="delivery_result",
    value_name="orders"
)

city_orders["delivery_result"] = (
    city_orders["delivery_result"].map({
        "on_time_orders": "On Time",
        "late_orders": "Late"
    })
)

plt.figure()

sns.barplot(
    data=city_orders,
    x="city",
    y="orders",
    hue="delivery_result"
)

plt.title("On-time vs Late Orders by City")
plt.xlabel("City")
plt.ylabel("Number of Orders")
plt.legend(title="Delivery Result")

save_chart("07_city_delivery_comparison.png")


# 12. FINAL OUTPUT SUMMARY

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
print("DELIVERY PERFORMANCE VISUALIZATION COMPLETED SUCCESSFULLY")
print("=" * 70)
