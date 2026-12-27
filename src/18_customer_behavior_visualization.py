
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# CUSTOMER BEHAVIOR VISUALIZATION
# ============================================================

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - CUSTOMER VISUALIZATION")
print("=" * 70)


# 1. PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "outputs" / "customer_analysis"

OUTPUT_DIR = (
    BASE_DIR / "outputs" / "customer_visualizations"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. LOAD DATA

print("\n1. LOADING CUSTOMER ANALYSIS DATA")

customer = pd.read_csv(
    INPUT_DIR / "customer_level_summary.csv"
)

segment = pd.read_csv(
    INPUT_DIR / "customer_segment_summary.csv",
    index_col=0
)

city = pd.read_csv(
    INPUT_DIR / "city_customer_summary.csv",
    index_col=0
)

monthly = pd.read_csv(
    INPUT_DIR / "monthly_customer_activity.csv",
    index_col=0
)

frequency = pd.read_csv(
    INPUT_DIR / "customer_purchase_frequency.csv"
)

top_customers = pd.read_csv(
    INPUT_DIR / "top_10_customers.csv"
)

print("Customer records:", len(customer))
print("Customer segments:", len(segment))
print("City records:", len(city))
print("Monthly records:", len(monthly))
print("Purchase frequency records:", len(frequency))
print("Top customer records:", len(top_customers))


# 3. VALIDATE COLUMNS

print("\n2. VALIDATING REQUIRED COLUMNS")

required_files = {
    "customer": [
        "customer_id", "total_orders", "delivered_gmv",
        "customer_type"
    ],
    "segment": [
        "customers", "delivered_gmv",
        "customer_percentage", "gmv_percentage"
    ],
    "city": [
        "unique_customers", "repeat_customer_rate_pct",
        "delivered_gmv"
    ],
    "monthly": [
        "total_orders", "unique_customers"
    ],
    "frequency": [
        "number_of_orders", "customer_count"
    ],
    "top_customers": [
        "customer_id", "delivered_gmv"
    ]
}

loaded_data = {
    "customer": customer,
    "segment": segment,
    "city": city,
    "monthly": monthly,
    "frequency": frequency,
    "top_customers": top_customers
}

for name, columns in required_files.items():
    missing = [
        col for col in columns
        if col not in loaded_data[name].columns
    ]

    if missing:
        raise ValueError(
            f"Missing columns in {name}: {missing}"
        )

print("All required columns validated successfully.")


# 4. CUSTOMER SEGMENT DISTRIBUTION

print("\n3. CREATING CUSTOMER SEGMENT CHART")

segment_plot = segment[
    segment["customers"] > 0
]

plt.figure(figsize=(9, 6))

plt.bar(
    segment_plot.index.astype(str),
    segment_plot["customers"]
)

plt.title("Customer Distribution by Segment")
plt.xlabel("Customer Segment")
plt.ylabel("Number of Customers")
plt.xticks(rotation=20)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "01_customer_segment_distribution.png",
    dpi=300
)

plt.close()


# 5. SEGMENT GMV CONTRIBUTION

print("\n4. CREATING SEGMENT GMV CHART")

plt.figure(figsize=(9, 6))

plt.bar(
    segment_plot.index.astype(str),
    segment_plot["delivered_gmv"]
)

plt.title("Delivered GMV Contribution by Customer Segment")
plt.xlabel("Customer Segment")
plt.ylabel("Delivered GMV (INR)")
plt.xticks(rotation=20)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "02_segment_gmv_contribution.png",
    dpi=300
)

plt.close()


# 6. CITY-WISE REPEAT CUSTOMER RATE

print("\n5. CREATING CITY REPEAT CUSTOMER CHART")

city_plot = city.sort_values(
    "repeat_customer_rate_pct",
    ascending=False
)

plt.figure(figsize=(9, 6))

plt.bar(
    city_plot.index.astype(str),
    city_plot["repeat_customer_rate_pct"]
)

plt.title("City-wise Repeat Customer Rate")
plt.xlabel("City")
plt.ylabel("Repeat Customer Rate (%)")
plt.xticks(rotation=20)
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "03_city_repeat_customer_rate.png",
    dpi=300
)

plt.close()


# 7. MONTHLY CUSTOMER ACTIVITY

print("\n6. CREATING MONTHLY CUSTOMER ACTIVITY CHART")

monthly_plot = monthly.copy()

monthly_plot.index = monthly_plot.index.astype(str)

plt.figure(figsize=(12, 6))

plt.plot(
    monthly_plot.index,
    monthly_plot["total_orders"],
    marker="o",
    label="Total Orders"
)

plt.plot(
    monthly_plot.index,
    monthly_plot["unique_customers"],
    marker="o",
    label="Unique Customers"
)

plt.title("Monthly Customer Activity")
plt.xlabel("Month")
plt.ylabel("Count")
plt.xticks(rotation=45)
plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "04_monthly_customer_activity.png",
    dpi=300
)

plt.close()


# 8. CUSTOMER PURCHASE FREQUENCY

print("\n7. CREATING PURCHASE FREQUENCY CHART")

frequency_plot = frequency.copy()

frequency_plot = frequency_plot.sort_values(
    "number_of_orders"
)

plt.figure(figsize=(11, 6))

plt.bar(
    frequency_plot["number_of_orders"].astype(str),
    frequency_plot["customer_count"]
)

plt.title("Customer Purchase Frequency Distribution")
plt.xlabel("Number of Orders per Customer")
plt.ylabel("Number of Customers")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "05_customer_purchase_frequency.png",
    dpi=300
)

plt.close()


# 9. TOP 10 CUSTOMERS BY DELIVERED GMV

print("\n8. CREATING TOP CUSTOMER GMV CHART")

top_plot = top_customers.sort_values(
    "delivered_gmv",
    ascending=True
)

plt.figure(figsize=(11, 7))

plt.barh(
    top_plot["customer_id"].astype(str),
    top_plot["delivered_gmv"]
)

plt.title("Top 10 Customers by Delivered GMV")
plt.xlabel("Delivered GMV (INR)")
plt.ylabel("Customer ID")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "06_top_10_customers_by_gmv.png",
    dpi=300
)

plt.close()


# 10. CUSTOMER ORDERS VS DELIVERED GMV

print("\n9. CREATING CUSTOMER ORDER VALUE CHART")

plt.figure(figsize=(9, 6))

plt.scatter(
    customer["total_orders"],
    customer["delivered_gmv"],
    alpha=0.5
)

plt.title("Customer Order Frequency vs Delivered GMV")
plt.xlabel("Total Orders per Customer")
plt.ylabel("Delivered GMV (INR)")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "07_customer_orders_vs_gmv.png",
    dpi=300
)

plt.close()


# 11. FINAL VALIDATION

print("\n10. VALIDATING GENERATED CHARTS")

chart_files = sorted(
    OUTPUT_DIR.glob("*.png")
)

for chart in chart_files:
    print("-", chart.name)

print("\nTotal charts generated:", len(chart_files))

if len(chart_files) != 7:
    raise RuntimeError(
        f"Expected 7 charts, but found {len(chart_files)}"
    )

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("CUSTOMER VISUALIZATION COMPLETED SUCCESSFULLY")
print("=" * 70)
