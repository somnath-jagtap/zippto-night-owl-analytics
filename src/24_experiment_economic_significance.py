
"""
ZIPPTO NIGHT OWL ANALYTICS
SCRIPT 24: EXPERIMENT ECONOMIC SIGNIFICANCE

Uses all assigned customers (intent-to-treat population).
Customers with no delivered orders receive zero for delivered metrics.

Welch's t-test compares customer-level means.
The results are not a complete profitability analysis.
"""

from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats

print("=" * 70)
print("EXPERIMENT ECONOMIC SIGNIFICANCE ANALYSIS")
print("=" * 70)

# ------------------------------------------------------------
# 1. PATHS AND DATA
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

ORDERS_PATH = BASE_DIR / "data" / "processed" / "orders_cleaned.csv"
EXPERIMENT_PATH = (
    BASE_DIR / "data" / "processed" / "experiment_assignment_cleaned.csv"
)
RIDER_COST_PATH = (
    BASE_DIR / "data" / "processed" / "cost_rider_by_hour_cleaned.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs" / "experiment_economic_significance"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("\n1. LOADING DATASETS")

orders = pd.read_csv(ORDERS_PATH)
experiment = pd.read_csv(EXPERIMENT_PATH)
rider_cost = pd.read_csv(RIDER_COST_PATH)

print("Orders:", orders.shape)
print("Assignments:", experiment.shape)
print("Rider costs:", rider_cost.shape)

# ------------------------------------------------------------
# 2. VALIDATE AND PREPARE DATA
# ------------------------------------------------------------

print("\n2. VALIDATING DATA")

required_orders = [
    "order_id", "customer_id", "created_at", "status",
    "gmv", "discount", "delivery_fee", "is_test"
]

for column in required_orders:
    if column not in orders.columns:
        raise ValueError(f"Missing order column: {column}")

for column in ["customer_id", "experiment_group", "assigned_at"]:
    if column not in experiment.columns:
        raise ValueError(f"Missing experiment column: {column}")

for column in ["hour", "rider_cost_per_order"]:
    if column not in rider_cost.columns:
        raise ValueError(f"Missing rider-cost column: {column}")

orders["customer_id"] = orders["customer_id"].astype("string")
experiment["customer_id"] = experiment["customer_id"].astype("string")

if experiment["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs in experiment assignments.")

# Robust test-order filtering.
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

# Numeric columns.
for column in ["gmv", "discount", "delivery_fee"]:
    orders[column] = pd.to_numeric(
        orders[column], errors="coerce"
    )

rider_cost["hour"] = pd.to_numeric(
    rider_cost["hour"], errors="coerce"
)
rider_cost["rider_cost_per_order"] = pd.to_numeric(
    rider_cost["rider_cost_per_order"], errors="coerce"
)

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"], errors="coerce"
).dt.date

print("Production orders:", len(orders))
print("Assigned customers:", len(experiment))

# ------------------------------------------------------------
# 3. PREPARE POST-ASSIGNMENT ORDERS
# ------------------------------------------------------------

print("\n3. FILTERING POST-ASSIGNMENT ORDERS")

orders["created_at"] = pd.to_datetime(
    orders["created_at"], utc=True, errors="coerce"
)

orders = orders.dropna(subset=["created_at"]).copy()

orders["created_at_ist"] = orders["created_at"].dt.tz_convert(
    "Asia/Kolkata"
)

orders["order_date"] = orders["created_at_ist"].dt.date
orders["order_hour"] = orders["created_at_ist"].dt.hour

matched_orders = orders.merge(
    experiment[
        ["customer_id", "experiment_group", "assigned_at"]
    ],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

matched_orders = matched_orders.loc[
    matched_orders["order_date"] >= matched_orders["assigned_at"]
].copy()

print("Post-assignment production orders:", len(matched_orders))

# ------------------------------------------------------------
# 4. MATCH RIDER COST
# ------------------------------------------------------------

print("\n4. MATCHING RIDER COST")

if rider_cost["hour"].duplicated().any():
    raise ValueError("Duplicate hours in rider-cost data.")

matched_orders = matched_orders.merge(
    rider_cost[["hour", "rider_cost_per_order"]],
    left_on="order_hour",
    right_on="hour",
    how="left",
    validate="many_to_one"
)

if matched_orders["rider_cost_per_order"].isna().any():
    raise ValueError("Some orders do not have a matching rider cost.")

matched_orders = matched_orders.drop(columns=["hour"])

# ------------------------------------------------------------
# 5. FILTER DELIVERED ORDERS
# ------------------------------------------------------------

print("\n5. FILTERING DELIVERED ORDERS")

delivered = matched_orders.loc[
    matched_orders["status"] == "DELIVERED"
].copy()

print("Delivered orders:", len(delivered))
print("Customers with delivered orders:", delivered["customer_id"].nunique())

# ------------------------------------------------------------
# 6. CUSTOMER-LEVEL METRICS
# ------------------------------------------------------------

print("\n6. CALCULATING CUSTOMER-LEVEL METRICS")

customer_metrics = (
    delivered.groupby(
        ["customer_id", "experiment_group"]
    )
    .agg(
        delivered_orders=("order_id", "nunique"),
        delivered_gmv=("gmv", "sum"),
        delivered_discounts=("discount", "sum"),
        recorded_delivery_fees=("delivery_fee", "sum"),
        estimated_rider_cost=("rider_cost_per_order", "sum")
    )
    .reset_index()
)

customer_metrics["fee_minus_rider_cost"] = (
    customer_metrics["recorded_delivery_fees"]
    - customer_metrics["estimated_rider_cost"]
)

# ------------------------------------------------------------
# 7. INCLUDE ALL ASSIGNED CUSTOMERS
# ------------------------------------------------------------

print("\n7. BUILDING FULL INTENT-TO-TREAT POPULATION")

full_population = experiment[
    ["customer_id", "experiment_group"]
].drop_duplicates().copy()

full_population = full_population.merge(
    customer_metrics,
    on=["customer_id", "experiment_group"],
    how="left",
    validate="one_to_one"
)

metric_columns = [
    "delivered_orders",
    "delivered_gmv",
    "delivered_discounts",
    "recorded_delivery_fees",
    "estimated_rider_cost",
    "fee_minus_rider_cost"
]

full_population[metric_columns] = (
    full_population[metric_columns].fillna(0)
)

full_population["has_delivered_order"] = (
    full_population["delivered_orders"] > 0
).astype(int)

print("Full assigned population:", len(full_population))

print(
    full_population.groupby("experiment_group")
    .agg(
        assigned_customers=("customer_id", "nunique"),
        customers_with_deliveries=("has_delivered_order", "sum")
    )
    .to_string()
)

# ------------------------------------------------------------
# 8. DESCRIPTIVE GROUP SUMMARY
# ------------------------------------------------------------

print("\n8. CUSTOMER-LEVEL GROUP SUMMARY")

metrics = [
    "has_delivered_order",
    "delivered_orders",
    "delivered_gmv",
    "delivered_discounts",
    "recorded_delivery_fees",
    "estimated_rider_cost",
    "fee_minus_rider_cost"
]

group_summary = (
    full_population.groupby("experiment_group")[metrics]
    .mean()
    .reset_index()
)

group_summary = group_summary.rename(
    columns={
        "has_delivered_order": "delivered_customer_rate",
        "delivered_orders": "delivered_orders_per_assigned_customer",
        "delivered_gmv": "gmv_per_assigned_customer",
        "delivered_discounts": "discount_per_assigned_customer",
        "recorded_delivery_fees": "delivery_fee_per_assigned_customer",
        "estimated_rider_cost": "rider_cost_per_assigned_customer",
        "fee_minus_rider_cost": "fee_minus_rider_cost_per_assigned_customer"
    }
)

print(group_summary.round(4).to_string(index=False))

group_summary.to_csv(
    OUTPUT_DIR / "customer_economic_group_summary.csv",
    index=False
)

# ------------------------------------------------------------
# 9. WELCH'S T-TEST AND 95% CONFIDENCE INTERVAL
# ------------------------------------------------------------

print("\n9. STATISTICAL TESTS")

control = full_population.loc[
    full_population["experiment_group"] == "control"
].copy()

treatment = full_population.loc[
    full_population["experiment_group"] == "free_delivery"
].copy()

if len(control) == 0 or len(treatment) == 0:
    raise ValueError("One experiment group has no customers.")

test_metrics = [
    "has_delivered_order",
    "delivered_orders",
    "delivered_gmv",
    "delivered_discounts",
    "recorded_delivery_fees",
    "estimated_rider_cost",
    "fee_minus_rider_cost"
]

test_results = []

for metric in test_metrics:

    control_values = control[metric].astype(float).to_numpy()
    treatment_values = treatment[metric].astype(float).to_numpy()

    control_mean = np.mean(control_values)
    treatment_mean = np.mean(treatment_values)

    difference = treatment_mean - control_mean

    control_variance = np.var(control_values, ddof=1)
    treatment_variance = np.var(treatment_values, ddof=1)

    control_n = len(control_values)
    treatment_n = len(treatment_values)

    standard_error = np.sqrt(
        control_variance / control_n
        + treatment_variance / treatment_n
    )

    test = stats.ttest_ind(
        treatment_values,
        control_values,
        equal_var=False,
        alternative="two-sided"
    )

    if standard_error > 0:
        degrees_of_freedom = (
            (control_variance / control_n
             + treatment_variance / treatment_n) ** 2
            /
            (
                (control_variance / control_n) ** 2
                / (control_n - 1)
                +
                (treatment_variance / treatment_n) ** 2
                / (treatment_n - 1)
            )
        )

        critical_value = stats.t.ppf(
            0.975, degrees_of_freedom
        )

        ci_lower = difference - critical_value * standard_error
        ci_upper = difference + critical_value * standard_error
    else:
        ci_lower = difference
        ci_upper = difference

    test_results.append({
        "metric": metric,
        "control_mean": control_mean,
        "treatment_mean": treatment_mean,
        "treatment_minus_control": difference,
        "confidence_interval_95_lower": ci_lower,
        "confidence_interval_95_upper": ci_upper,
        "welch_t_statistic": test.statistic,
        "p_value": test.pvalue,
        "significant_at_5_percent": test.pvalue < 0.05
    })

test_results_df = pd.DataFrame(test_results)

print(
    test_results_df.round(6).to_string(index=False)
)

test_results_df.to_csv(
    OUTPUT_DIR / "economic_statistical_test_results.csv",
    index=False
)

# ------------------------------------------------------------
# 10. SAVE FULL CUSTOMER-LEVEL DATA
# ------------------------------------------------------------

print("\n10. SAVING CUSTOMER-LEVEL DATA")

full_population.to_csv(
    OUTPUT_DIR / "full_population_customer_economics.csv",
    index=False
)

# ------------------------------------------------------------
# 11. SAVE JSON SUMMARY
# ------------------------------------------------------------

summary = {
    "assigned_customers": int(len(full_population)),
    "control_customers": int(len(control)),
    "free_delivery_customers": int(len(treatment)),
    "delivered_orders": int(len(delivered)),
    "customers_with_delivered_orders": int(
        full_population["has_delivered_order"].sum()
    ),
    "group_means": group_summary.to_dict(orient="records"),
    "statistical_tests": test_results_df.to_dict(orient="records"),
    "method": (
        "Intent-to-treat customer-level comparison using Welch's "
        "two-sample t-test and 95% confidence intervals."
    ),
    "limitations": [
        "Rider cost is estimated from hourly cost data.",
        "Recorded delivery fees are not confirmed cash collections.",
        "Fee minus rider cost is not net profit.",
        "Welch tests compare customer-level means.",
        "Statistical significance does not establish profitability."
    ]
}

with open(
    OUTPUT_DIR / "economic_significance_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4, default=str)

# ------------------------------------------------------------
# 12. FINAL OUTPUT
# ------------------------------------------------------------

print("\n11. OUTPUT FILES")

for file_path in sorted(OUTPUT_DIR.iterdir()):
    if file_path.is_file():
        print("-", file_path.name)

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("EXPERIMENT ECONOMIC SIGNIFICANCE COMPLETED")
print("=" * 70)
