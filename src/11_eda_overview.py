
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS - EDA OVERVIEW
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR = BASE_DIR / "outputs" / "eda"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

sns.set_theme(style="whitegrid")

print("=" * 65)
print("ZIPPTO NIGHT OWL ANALYTICS - EDA OVERVIEW")
print("=" * 65)

# 1. LOAD DATA
print("\n1. LOADING CLEANED DATA")

orders = pd.read_csv(PROCESSED_DIR / "orders_cleaned.csv")

orders["created_at"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="raise"
)

print("Orders loaded successfully.")
print("Total records:", len(orders))

# 2. BASIC DATA OVERVIEW
print("\n2. BASIC DATA OVERVIEW")

print("\nDataset Shape:", orders.shape)

print("\nColumn Information:")
print(orders.info())

print("\nStatistical Summary:")
print(orders.describe(include="all").to_string())

# 3. ORDER STATUS DISTRIBUTION
print("\n3. ORDER STATUS DISTRIBUTION")

status_distribution = orders["status"].value_counts()

print(status_distribution.to_string())

print("\nStatus Percentages:")
print(
    (orders["status"].value_counts(normalize=True) * 100)
    .round(2)
    .to_string()
)

plt.figure(figsize=(9, 5))
sns.countplot(
    data=orders,
    x="status",
    order=status_distribution.index
)
plt.title("Order Status Distribution")
plt.xlabel("Order Status")
plt.ylabel("Number of Orders")
plt.xticks(rotation=30)
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "01_order_status_distribution.png")
plt.close()

# 4. CITY-WISE ORDER DISTRIBUTION
print("\n4. CITY-WISE ORDER DISTRIBUTION")

city_distribution = orders["city"].value_counts()

print(city_distribution.to_string())

plt.figure(figsize=(9, 5))
sns.barplot(
    x=city_distribution.index,
    y=city_distribution.values
)
plt.title("City-wise Order Distribution")
plt.xlabel("City")
plt.ylabel("Number of Orders")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "02_city_order_distribution.png")
plt.close()

# 5. DAILY ORDER TREND
print("\n5. DAILY ORDER TREND")

orders["order_date"] = (
    orders["created_at"]
    .dt.tz_convert("Asia/Kolkata")
    .dt.date
)

daily_orders = (
    orders.groupby("order_date")
    .size()
    .reset_index(name="order_count")
)

print("\nFirst 10 Days:")
print(daily_orders.head(10).to_string(index=False))

plt.figure(figsize=(14, 5))
sns.lineplot(
    data=daily_orders,
    x="order_date",
    y="order_count"
)
plt.title("Daily Order Trend")
plt.xlabel("Date")
plt.ylabel("Number of Orders")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "03_daily_order_trend.png")
plt.close()

# 6. HOURLY ORDER TREND
print("\n6. HOURLY ORDER TREND")

orders["order_hour"] = (
    orders["created_at"]
    .dt.tz_convert("Asia/Kolkata")
    .dt.hour
)

hourly_orders = (
    orders.groupby("order_hour")
    .size()
    .reindex(range(24), fill_value=0)
)

print(hourly_orders.to_string())

plt.figure(figsize=(12, 5))
sns.barplot(
    x=hourly_orders.index,
    y=hourly_orders.values
)
plt.title("Hourly Order Distribution")
plt.xlabel("Hour of Day (IST)")
plt.ylabel("Number of Orders")
plt.xticks(range(24))
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "04_hourly_order_distribution.png")
plt.close()

# 7. GMV AND DISCOUNT ANALYSIS
print("\n7. GMV AND DISCOUNT ANALYSIS")

print("\nGMV Summary:")
print(orders["gmv"].describe().round(2).to_string())

print("\nDiscount Summary:")
print(orders["discount"].describe().round(2).to_string())

print("\nTotal GMV:", round(orders["gmv"].sum(), 2))
print("Total Discount:", round(orders["discount"].sum(), 2))

fig, axes = plt.subplots(1, 2, figsize=(13, 5))

sns.histplot(
    orders["gmv"].dropna(),
    bins=40,
    ax=axes[0]
)
axes[0].set_title("GMV Distribution")
axes[0].set_xlabel("GMV")

sns.histplot(
    orders["discount"].dropna(),
    bins=40,
    ax=axes[1]
)
axes[1].set_title("Discount Distribution")
axes[1].set_xlabel("Discount")

plt.tight_layout()
plt.savefig(OUTPUT_DIR / "05_gmv_discount_distribution.png")
plt.close()

# 8. DELIVERY TIME ANALYSIS
print("\n8. DELIVERY TIME ANALYSIS")

delivery_summary = orders["delivered_minutes"].describe()

print(delivery_summary.round(2).to_string())

missing_delivery = orders["delivered_minutes"].isna().sum()

print("\nMissing Delivery Times:", missing_delivery)

plt.figure(figsize=(10, 5))
sns.histplot(
    orders["delivered_minutes"].dropna(),
    bins=40
)
plt.title("Delivery Time Distribution")
plt.xlabel("Delivery Time (Minutes)")
plt.ylabel("Number of Orders")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "06_delivery_time_distribution.png")
plt.close()

# 9. PROMO CODE ANALYSIS
print("\n9. PROMO CODE ANALYSIS")

promo_orders = orders["promo_code"].notna().sum()
non_promo_orders = orders["promo_code"].isna().sum()

print("Orders with promo code:", promo_orders)
print("Orders without promo code:", non_promo_orders)

promo_summary = pd.DataFrame({
    "Category": ["With Promo", "Without Promo"],
    "Orders": [promo_orders, non_promo_orders]
})

plt.figure(figsize=(7, 5))
sns.barplot(
    data=promo_summary,
    x="Category",
    y="Orders"
)
plt.title("Promo Code Usage")
plt.tight_layout()
plt.savefig(OUTPUT_DIR / "07_promo_code_usage.png")
plt.close()

# 10. SAVE EDA OUTPUTS
print("\n10. SAVING EDA OUTPUTS")

daily_orders.to_csv(
    OUTPUT_DIR / "daily_order_trend.csv",
    index=False
)

hourly_orders.rename("order_count").to_csv(
    OUTPUT_DIR / "hourly_order_trend.csv"
)

city_distribution.rename("order_count").to_csv(
    OUTPUT_DIR / "city_order_distribution.csv"
)

status_distribution.rename("order_count").to_csv(
    OUTPUT_DIR / "order_status_distribution.csv"
)

print("EDA tables saved successfully.")

# 11. FINAL SUMMARY
print("\n11. FINAL EDA SUMMARY")

print("Total Orders:", len(orders))
print("Total Cities:", orders["city"].nunique())
print("Total GMV:", round(orders["gmv"].sum(), 2))
print("Total Discounts:", round(orders["discount"].sum(), 2))
print("Orders with Promo:", promo_orders)
print("Missing Delivery Times:", missing_delivery)

print("\nCharts and tables saved in:", OUTPUT_DIR)

print("\n" + "=" * 65)
print("EDA OVERVIEW COMPLETED SUCCESSFULLY")
print("=" * 65)
