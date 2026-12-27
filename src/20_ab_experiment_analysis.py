
import json
import math
from pathlib import Path

import pandas as pd


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# A/B EXPERIMENT ANALYSIS
# Control vs Free Delivery
# ============================================================

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - A/B EXPERIMENT ANALYSIS")
print("=" * 70)


# 1. PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_DIR = BASE_DIR / "data" / "processed"

EXPERIMENT_FILE = (
    DATA_DIR / "experiment_assignment_cleaned.csv"
)

ORDERS_FILE = DATA_DIR / "orders_cleaned.csv"

OUTPUT_DIR = BASE_DIR / "outputs" / "ab_experiment"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# 2. LOAD DATA

print("\n1. LOADING EXPERIMENT AND ORDER DATA")

experiment = pd.read_csv(EXPERIMENT_FILE)
orders = pd.read_csv(ORDERS_FILE)

print("Assigned customers:", len(experiment))
print("Total order records:", len(orders))


# 3. VALIDATE EXPERIMENT DATA

print("\n2. VALIDATING EXPERIMENT DATA")

required_experiment_columns = [
    "customer_id",
    "experiment_group",
    "assigned_at"
]

required_order_columns = [
    "customer_id",
    "is_test",
    "status",
    "gmv"
]

for column in required_experiment_columns:
    if column not in experiment.columns:
        raise ValueError(
            f"Missing experiment column: {column}"
        )

for column in required_order_columns:
    if column not in orders.columns:
        raise ValueError(
            f"Missing order column: {column}"
        )

if experiment["customer_id"].isna().any():
    raise ValueError("Missing customer IDs in experiment data.")

if experiment["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs in experiment data.")

experiment["customer_id"] = (
    experiment["customer_id"].astype(str).str.strip()
)

orders["customer_id"] = (
    orders["customer_id"].astype("string").str.strip()
)

groups = set(experiment["experiment_group"].unique())

expected_groups = {"control", "free_delivery"}

if groups != expected_groups:
    raise ValueError(
        f"Unexpected experiment groups: {groups}"
    )

print("Experiment groups validated:", sorted(groups))


# 4. FILTER PRODUCTION ORDERS

print("\n3. FILTERING PRODUCTION ORDERS")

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
    raise ValueError(
        "Unable to interpret some is_test values."
    )

orders = orders[test_flag == False].copy()

orders["gmv"] = pd.to_numeric(
    orders["gmv"],
    errors="coerce"
)

orders["status"] = (
    orders["status"].astype(str).str.upper().str.strip()
)

print("Production orders:", len(orders))

# Convert order timestamps to Indian Standard Time

orders["created_at"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="raise"
).dt.tz_convert("Asia/Kolkata")

orders["order_date"] = orders["created_at"].dt.date

# 5. CHECK CUSTOMER OVERLAP

# Match production orders with experiment assignments

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"],
    errors="raise"
).dt.date

matched_orders = orders.merge(
    experiment[["customer_id", "assigned_at"]],
    on="customer_id",
    how="inner"
)

# Keep only orders placed on or after assignment

matched_orders = matched_orders[
    matched_orders["order_date"]
    >= matched_orders["assigned_at"]
].copy()

print(
    "Post-assignment production orders:",
    len(matched_orders)
)

print(
    "Unique customers with post-assignment orders:",
    matched_orders["customer_id"].nunique()
)

print(
    "Pre-assignment orders excluded:",
    len(orders) - len(matched_orders)
)
# 6. CREATE CUSTOMER-LEVEL EXPERIMENT METRICS

print("\n5. CREATING CUSTOMER-LEVEL EXPERIMENT METRICS")

customer_metrics = (
    matched_orders.groupby("customer_id")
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
        )
    )
)

delivered_orders_data = matched_orders[
    matched_orders["status"] == "DELIVERED"
]

delivered_gmv = (
    delivered_orders_data.groupby("customer_id")["gmv"]
    .sum()
)

customer_metrics["delivered_gmv"] = (
    delivered_gmv.reindex(customer_metrics.index)
    .fillna(0)
)

if "discount" in matched_orders.columns:

    matched_orders["discount"] = pd.to_numeric(
        matched_orders["discount"],
        errors="coerce"
    ).fillna(0)

    delivered_discount = (
        delivered_orders_data.groupby("customer_id")[
            "discount"
        ].sum()
    )

    customer_metrics["delivered_discount"] = (
        delivered_discount.reindex(customer_metrics.index)
        .fillna(0)
    )

else:
    customer_metrics["delivered_discount"] = 0


# 7. INCLUDE ALL ASSIGNED CUSTOMERS

print("\n6. BUILDING FULL ASSIGNED CUSTOMER BASE")

customer_metrics = customer_metrics.reset_index()

analysis = experiment.merge(
    customer_metrics,
    on="customer_id",
    how="left"
)

metric_columns = [
    "total_orders",
    "delivered_orders",
    "cancelled_orders",
    "refunded_orders",
    "delivered_gmv",
    "delivered_discount"
]

analysis[metric_columns] = (
    analysis[metric_columns].fillna(0)
)

analysis["placed_order"] = (
    analysis["total_orders"] > 0
).astype(int)

analysis["placed_delivered_order"] = (
    analysis["delivered_orders"] > 0
).astype(int)

print("Total assigned customers:", len(analysis))

print(
    "Customers with no orders:",
    (analysis["placed_order"] == 0).sum()
)

analysis.to_csv(
    OUTPUT_DIR / "experiment_customer_level_metrics.csv",
    index=False
)


# 8. GROUP-LEVEL BUSINESS METRICS

print("\n7. CALCULATING GROUP-LEVEL METRICS")

group_summary = (
    analysis.groupby("experiment_group")
    .agg(
        assigned_customers=("customer_id", "nunique"),
        customers_with_orders=("placed_order", "sum"),
        customers_with_delivered_orders=(
            "placed_delivered_order", "sum"
        ),
        total_orders=("total_orders", "sum"),
        delivered_orders=("delivered_orders", "sum"),
        cancelled_orders=("cancelled_orders", "sum"),
        refunded_orders=("refunded_orders", "sum"),
        delivered_gmv=("delivered_gmv", "sum"),
        delivered_discount=("delivered_discount", "sum")
    )
)

group_summary["order_conversion_rate_pct"] = (
    group_summary["customers_with_orders"]
    / group_summary["assigned_customers"] * 100
)

group_summary["delivered_customer_rate_pct"] = (
    group_summary["customers_with_delivered_orders"]
    / group_summary["assigned_customers"] * 100
)

group_summary["orders_per_assigned_customer"] = (
    group_summary["total_orders"]
    / group_summary["assigned_customers"]
)

group_summary["delivered_gmv_per_assigned_customer"] = (
    group_summary["delivered_gmv"]
    / group_summary["assigned_customers"]
)

group_summary["delivered_aov"] = (
    group_summary["delivered_gmv"]
    / group_summary["delivered_orders"].replace(0, float("nan"))
)

group_summary["delivered_discount_per_assigned_customer"] = (
    group_summary["delivered_discount"]
    / group_summary["assigned_customers"]
)

group_summary = group_summary.round(2)

print(group_summary.to_string())

group_summary.to_csv(
    OUTPUT_DIR / "ab_group_performance_summary.csv"
)


# 9. CALCULATE TREATMENT IMPACT

print("\n8. CALCULATING FREE DELIVERY IMPACT")

control = group_summary.loc["control"]

treatment = group_summary.loc["free_delivery"]

comparison_metrics = [
    "order_conversion_rate_pct",
    "delivered_customer_rate_pct",
    "orders_per_assigned_customer",
    "delivered_gmv_per_assigned_customer",
    "delivered_aov",
    "delivered_discount_per_assigned_customer"
]

comparison = pd.DataFrame({
    "metric": comparison_metrics,
    "control": [
        control[metric] for metric in comparison_metrics
    ],
    "free_delivery": [
        treatment[metric] for metric in comparison_metrics
    ]
})

comparison["absolute_difference"] = (
    comparison["free_delivery"] - comparison["control"]
)

comparison["relative_change_pct"] = (
    comparison["absolute_difference"]
    / comparison["control"].replace(0, float("nan"))
    * 100
)

comparison = comparison.round(2)

print(comparison.to_string(index=False))

comparison.to_csv(
    OUTPUT_DIR / "ab_treatment_impact.csv",
    index=False
)


# 10. TWO-PROPORTION Z-TEST

print("\n9. STATISTICAL SIGNIFICANCE TESTING")

def two_proportion_z_test(
    successes_control,
    total_control,
    successes_treatment,
    total_treatment
):

    p_control = successes_control / total_control
    p_treatment = successes_treatment / total_treatment

    pooled = (
        successes_control + successes_treatment
    ) / (
        total_control + total_treatment
    )

    standard_error = math.sqrt(
        pooled * (1 - pooled)
        * (
            1 / total_control
            + 1 / total_treatment
        )
    )

    if standard_error == 0:
        return 0.0, 1.0

    z_score = (
        p_treatment - p_control
    ) / standard_error

    p_value = math.erfc(
        abs(z_score) / math.sqrt(2)
    )

    return z_score, p_value


test_results = []

tests = [
    (
        "Order conversion rate",
        "customers_with_orders"
    ),
    (
        "Delivered customer rate",
        "customers_with_delivered_orders"
    )
]

for metric_name, success_column in tests:

    z_score, p_value = two_proportion_z_test(
        int(control[success_column]),
        int(control["assigned_customers"]),
        int(treatment[success_column]),
        int(treatment["assigned_customers"])
    )

    test_results.append({
        "metric": metric_name,
        "z_score": round(z_score, 4),
        "p_value": round(p_value, 6),
        "significant_at_5_pct": p_value < 0.05
    })

    print(f"\n{metric_name}")
    print("Z-score:", round(z_score, 4))
    print("P-value:", round(p_value, 6))
    print(
        "Significant at 5%:",
        "Yes" if p_value < 0.05 else "No"
    )


test_results_df = pd.DataFrame(test_results)

test_results_df.to_csv(
    OUTPUT_DIR / "ab_statistical_test_results.csv",
    index=False
)


# 11. EXPERIMENT INTERPRETATION

print("\n10. EXPERIMENT INTERPRETATION")

conversion_difference = (
    treatment["order_conversion_rate_pct"]
    - control["order_conversion_rate_pct"]
)

gmv_difference = (
    treatment["delivered_gmv_per_assigned_customer"]
    - control["delivered_gmv_per_assigned_customer"]
)

print(
    f"Order conversion difference: "
    f"{conversion_difference:.2f} percentage points"
)

print(
    f"Delivered GMV per assigned customer difference: "
    f"Rs. {gmv_difference:.2f}"
)

if conversion_difference > 0:
    print("Free delivery has a higher observed order conversion rate.")
elif conversion_difference < 0:
    print("Free delivery has a lower observed order conversion rate.")
else:
    print("Both groups have the same observed order conversion rate.")


# 12. SAVE SUMMARY

print("\n11. SAVING EXPERIMENT SUMMARY")

summary = {
    "experiment_name": "Free Delivery Experiment",
    "assignment_date": str(
        experiment["assigned_at"].iloc[0]
    ),
    "control_customers": int(
        control["assigned_customers"]
    ),
    "free_delivery_customers": int(
        treatment["assigned_customers"]
    ),
    "total_assigned_customers": int(len(analysis)),
    "customers_with_no_orders": int(
        (analysis["placed_order"] == 0).sum()
    ),
    "control_order_conversion_pct": float(
        control["order_conversion_rate_pct"]
    ),
    "free_delivery_order_conversion_pct": float(
        treatment["order_conversion_rate_pct"]
    ),
    "order_conversion_difference_percentage_points": float(
        conversion_difference
    ),
    "control_delivered_gmv_per_customer": float(
        control["delivered_gmv_per_assigned_customer"]
    ),
    "free_delivery_delivered_gmv_per_customer": float(
        treatment["delivered_gmv_per_assigned_customer"]
    ),
    "delivered_gmv_per_customer_difference": float(
        gmv_difference
    ),
    "statistical_tests": test_results
}

with open(
    OUTPUT_DIR / "ab_experiment_summary.json",
    "w",
    encoding="utf-8"
) as file:

    json.dump(summary, file, indent=4)


# 13. FINAL OUTPUT FILES

print("\n12. GENERATED OUTPUT FILES")

for file in sorted(OUTPUT_DIR.iterdir()):
    print("-", file.name)

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("A/B EXPERIMENT ANALYSIS COMPLETED SUCCESSFULLY")
print("=" * 70)
