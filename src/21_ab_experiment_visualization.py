
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# A/B EXPERIMENT VISUALIZATION
# ============================================================

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - A/B EXPERIMENT VISUALIZATION")
print("=" * 70)


# 1. PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_DIR = BASE_DIR / "outputs" / "ab_experiment"

OUTPUT_DIR = (
    BASE_DIR / "outputs" / "ab_experiment_visualizations"
)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. LOAD DATA

print("\n1. LOADING EXPERIMENT RESULTS")

group = pd.read_csv(
    INPUT_DIR / "ab_group_performance_summary.csv",
    index_col=0
)

impact = pd.read_csv(
    INPUT_DIR / "ab_treatment_impact.csv"
)

tests = pd.read_csv(
    INPUT_DIR / "ab_statistical_test_results.csv"
)

print("Experiment groups:", len(group))
print("Impact metrics:", len(impact))
print("Statistical tests:", len(tests))


# 3. VALIDATE DATA

print("\n2. VALIDATING DATA")

expected_groups = {"control", "free_delivery"}

if set(group.index) != expected_groups:
    raise ValueError("Unexpected experiment groups.")

required_group_columns = [
    "assigned_customers",
    "order_conversion_rate_pct",
    "delivered_customer_rate_pct",
    "orders_per_assigned_customer",
    "delivered_gmv_per_assigned_customer",
    "delivered_aov",
    "delivered_discount_per_assigned_customer"
]

for column in required_group_columns:
    if column not in group.columns:
        raise ValueError(
            f"Missing group column: {column}"
        )

required_impact_columns = [
    "metric",
    "control",
    "free_delivery",
    "absolute_difference",
    "relative_change_pct"
]

for column in required_impact_columns:
    if column not in impact.columns:
        raise ValueError(
            f"Missing impact column: {column}"
        )

print("All required columns validated successfully.")


# 4. GROUP LABELS

labels = ["Control", "Free Delivery"]

control = group.loc["control"]
treatment = group.loc["free_delivery"]


# 5. CONVERSION RATE COMPARISON

print("\n3. CREATING CONVERSION RATE CHART")

metrics = [
    "order_conversion_rate_pct",
    "delivered_customer_rate_pct"
]

metric_labels = [
    "Order Conversion",
    "Delivered Customer Rate"
]

x = range(len(metrics))
width = 0.35

plt.figure(figsize=(9, 6))

plt.bar(
    [i - width / 2 for i in x],
    [control[m] for m in metrics],
    width,
    label="Control"
)

plt.bar(
    [i + width / 2 for i in x],
    [treatment[m] for m in metrics],
    width,
    label="Free Delivery"
)

plt.xticks(list(x), metric_labels)
plt.ylabel("Rate (%)")
plt.title("Control vs Free Delivery: Customer Conversion")
plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "01_conversion_rate_comparison.png",
    dpi=300
)

plt.close()


# 6. ORDER FREQUENCY COMPARISON

print("\n4. CREATING ORDER FREQUENCY CHART")

plt.figure(figsize=(8, 6))

plt.bar(
    labels,
    [
        control["orders_per_assigned_customer"],
        treatment["orders_per_assigned_customer"]
    ]
)

plt.ylabel("Orders per Assigned Customer")
plt.title("Average Order Frequency by Experiment Group")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "02_order_frequency_comparison.png",
    dpi=300
)

plt.close()


# 7. DELIVERED GMV COMPARISON

print("\n5. CREATING DELIVERED GMV CHART")

plt.figure(figsize=(8, 6))

plt.bar(
    labels,
    [
        control["delivered_gmv_per_assigned_customer"],
        treatment["delivered_gmv_per_assigned_customer"]
    ]
)

plt.ylabel("Delivered GMV per Customer (INR)")
plt.title("Delivered GMV per Assigned Customer")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "03_delivered_gmv_comparison.png",
    dpi=300
)

plt.close()


# 8. AOV COMPARISON

print("\n6. CREATING AOV CHART")

plt.figure(figsize=(8, 6))

plt.bar(
    labels,
    [
        control["delivered_aov"],
        treatment["delivered_aov"]
    ]
)

plt.ylabel("Average Order Value (INR)")
plt.title("Delivered Average Order Value Comparison")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "04_aov_comparison.png",
    dpi=300
)

plt.close()


# 9. DISCOUNT PER CUSTOMER COMPARISON

print("\n7. CREATING DISCOUNT CHART")

plt.figure(figsize=(8, 6))

plt.bar(
    labels,
    [
        control["delivered_discount_per_assigned_customer"],
        treatment["delivered_discount_per_assigned_customer"]
    ]
)

plt.ylabel("Recorded Discount per Assigned Customer (INR)")
plt.title("Delivered Discount per Assigned Customer")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "05_discount_comparison.png",
    dpi=300
)

plt.close()


# 10. TREATMENT IMPACT CHART

print("\n8. CREATING TREATMENT IMPACT CHART")

impact_plot = impact[
    impact["metric"].isin([
        "order_conversion_rate_pct",
        "orders_per_assigned_customer",
        "delivered_gmv_per_assigned_customer",
        "delivered_aov",
        "delivered_discount_per_assigned_customer"
    ])
].copy()

impact_plot["display_metric"] = impact_plot["metric"].map({
    "order_conversion_rate_pct": "Conversion Rate",
    "orders_per_assigned_customer": "Orders per Customer",
    "delivered_gmv_per_assigned_customer": "Delivered GMV",
    "delivered_aov": "Average Order Value",
    "delivered_discount_per_assigned_customer": "Discount per Customer"
})

plt.figure(figsize=(11, 6))

plt.barh(
    impact_plot["display_metric"],
    impact_plot["relative_change_pct"]
)

plt.axvline(0, linewidth=1)

plt.xlabel("Relative Change (%)")
plt.title("Relative Impact of Free Delivery vs Control")
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "06_treatment_relative_impact.png",
    dpi=300
)

plt.close()


# 11. STATISTICAL SIGNIFICANCE SUMMARY

print("\n9. CREATING STATISTICAL TEST SUMMARY")

plt.figure(figsize=(9, 6))

plt.bar(
    tests["metric"],
    tests["p_value"]
)

plt.axhline(
    0.05,
    linestyle="--",
    label="5% Significance Threshold"
)

plt.ylabel("P-value")
plt.title("A/B Experiment Statistical Significance")
plt.xticks(rotation=15)
plt.legend()
plt.tight_layout()

plt.savefig(
    OUTPUT_DIR / "07_statistical_significance.png",
    dpi=300
)

plt.close()


# 12. PRINT EXPERIMENT FINDINGS

print("\n10. EXPERIMENT FINDINGS")

print(
    "Control conversion rate:",
    round(control["order_conversion_rate_pct"], 2), "%"
)

print(
    "Free delivery conversion rate:",
    round(treatment["order_conversion_rate_pct"], 2), "%"
)

print(
    "Control GMV per customer: Rs.",
    round(control["delivered_gmv_per_assigned_customer"], 2)
)

print(
    "Free delivery GMV per customer: Rs.",
    round(treatment["delivered_gmv_per_assigned_customer"], 2)
)

print("\nStatistical test results:")

print(tests.to_string(index=False))


# 13. FINAL VALIDATION

print("\n11. VALIDATING GENERATED CHARTS")

chart_files = sorted(
    OUTPUT_DIR.glob("*.png")
)

for chart in chart_files:
    print("-", chart.name)

print("\nTotal charts generated:", len(chart_files))

if len(chart_files) != 7:
    raise RuntimeError(
        f"Expected 7 charts, found {len(chart_files)}"
    )

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("A/B EXPERIMENT VISUALIZATION COMPLETED SUCCESSFULLY")
print("=" * 70)
