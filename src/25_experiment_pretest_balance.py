
"""
ZIPPTO NIGHT OWL ANALYTICS
SCRIPT 25: PRE-EXPERIMENT BALANCE VALIDATION

Purpose:
- Verify whether control and free_delivery groups were comparable
  before the experiment assignment date.
- Use all assigned customers, including customers with no prior orders.
- Compare baseline customer-level metrics.
- Run Welch's t-tests.
- Apply Holm correction for multiple comparisons.

Experiment assignment date: 2026-09-28
"""

from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats

print("=" * 70)
print("PRE-EXPERIMENT BALANCE VALIDATION")
print("=" * 70)

# ------------------------------------------------------------
# 1. PATHS
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

ORDERS_PATH = BASE_DIR / "data" / "processed" / "orders_cleaned.csv"

EXPERIMENT_PATH = (
    BASE_DIR / "data" / "processed" / "experiment_assignment_cleaned.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs" / "experiment_pretest_balance"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------
# 2. LOAD DATA
# ------------------------------------------------------------

print("\n1. LOADING DATASETS")

orders = pd.read_csv(ORDERS_PATH)
experiment = pd.read_csv(EXPERIMENT_PATH)

print("Orders:", orders.shape)
print("Experiment assignments:", experiment.shape)

# ------------------------------------------------------------
# 3. VALIDATE COLUMNS
# ------------------------------------------------------------

print("\n2. VALIDATING COLUMNS")

required_order_columns = [
    "order_id",
    "customer_id",
    "created_at",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "is_test"
]

required_experiment_columns = [
    "customer_id",
    "experiment_group",
    "assigned_at"
]

for column in required_order_columns:
    if column not in orders.columns:
        raise ValueError(f"Missing order column: {column}")

for column in required_experiment_columns:
    if column not in experiment.columns:
        raise ValueError(f"Missing experiment column: {column}")

orders["customer_id"] = orders["customer_id"].astype("string")
experiment["customer_id"] = experiment["customer_id"].astype("string")

if experiment["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs in experiment assignments.")

# ------------------------------------------------------------
# 4. FILTER TEST ORDERS
# ------------------------------------------------------------

print("\n3. FILTERING TEST ORDERS")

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

print("Production orders:", len(orders))

# ------------------------------------------------------------
# 5. PREPARE DATA TYPES
# ------------------------------------------------------------

print("\n4. PREPARING DATA TYPES")

for column in ["gmv", "discount", "delivery_fee"]:
    orders[column] = pd.to_numeric(
        orders[column],
        errors="coerce"
    )

orders["created_at"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="coerce"
)

orders = orders.dropna(subset=["created_at"]).copy()

orders["created_at_ist"] = orders["created_at"].dt.tz_convert(
    "Asia/Kolkata"
)

orders["order_date"] = orders["created_at_ist"].dt.date

experiment["assigned_at"] = pd.to_datetime(
    experiment["assigned_at"],
    errors="coerce"
).dt.date

if experiment["assigned_at"].isna().any():
    raise ValueError("Missing or invalid experiment assignment dates.")

print(
    "Assignment dates:",
    sorted(experiment["assigned_at"].unique().tolist())
)

# ------------------------------------------------------------
# 6. MATCH ASSIGNMENTS WITH ORDERS
# ------------------------------------------------------------

print("\n5. MATCHING ASSIGNED CUSTOMERS")

matched = orders.merge(
    experiment[
        ["customer_id", "experiment_group", "assigned_at"]
    ],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

print("Matched production orders:", len(matched))

# ------------------------------------------------------------
# 7. FILTER PRE-ASSIGNMENT ORDERS
# ------------------------------------------------------------

print("\n6. FILTERING PRE-EXPERIMENT ORDERS")

pre_orders = matched.loc[
    matched["order_date"] < matched["assigned_at"]
].copy()

print("Pre-experiment production orders:", len(pre_orders))

if len(pre_orders) == 0:
    raise ValueError("No pre-experiment orders found.")

print("\nPre-experiment status distribution:")
print(pre_orders["status"].value_counts().to_string())

# ------------------------------------------------------------
# 8. BUILD CUSTOMER-LEVEL BASELINE METRICS
# ------------------------------------------------------------

print("\n7. CALCULATING BASELINE CUSTOMER METRICS")

pre_orders["is_delivered"] = (
    pre_orders["status"] == "DELIVERED"
).astype(int)

pre_orders["delivered_gmv"] = np.where(
    pre_orders["status"] == "DELIVERED",
    pre_orders["gmv"].fillna(0),
    0
)

pre_orders["delivered_discount"] = np.where(
    pre_orders["status"] == "DELIVERED",
    pre_orders["discount"].fillna(0),
    0
)

pre_orders["delivered_delivery_fee"] = np.where(
    pre_orders["status"] == "DELIVERED",
    pre_orders["delivery_fee"].fillna(0),
    0
)

customer_baseline = (
    pre_orders.groupby(
        ["customer_id", "experiment_group"]
    )
    .agg(
        pre_experiment_orders=("order_id", "nunique"),
        pre_experiment_delivered_orders=("is_delivered", "sum"),
        pre_experiment_gmv=("delivered_gmv", "sum"),
        pre_experiment_discounts=("delivered_discount", "sum"),
        pre_experiment_delivery_fees=("delivered_delivery_fee", "sum")
    )
    .reset_index()
)

# ------------------------------------------------------------
# 9. INCLUDE ALL ASSIGNED CUSTOMERS
# ------------------------------------------------------------

print("\n8. BUILDING FULL ASSIGNED POPULATION")

full_population = experiment[
    ["customer_id", "experiment_group"]
].copy()

full_population = full_population.merge(
    customer_baseline,
    on=["customer_id", "experiment_group"],
    how="left",
    validate="one_to_one"
)

baseline_metrics = [
    "pre_experiment_orders",
    "pre_experiment_delivered_orders",
    "pre_experiment_gmv",
    "pre_experiment_discounts",
    "pre_experiment_delivery_fees"
]

full_population[baseline_metrics] = (
    full_population[baseline_metrics].fillna(0)
)

full_population["had_pre_experiment_order"] = (
    full_population["pre_experiment_orders"] > 0
).astype(int)

print("Full assigned population:", len(full_population))

print("\nGroup sizes:")
print(
    full_population.groupby("experiment_group")
    .size()
    .to_string()
)

print("\nCustomers with pre-experiment orders:")
print(
    full_population.groupby("experiment_group")[
        "had_pre_experiment_order"
    ].sum().to_string()
)

# ------------------------------------------------------------
# 10. DESCRIPTIVE BASELINE COMPARISON
# ------------------------------------------------------------

print("\n9. BASELINE GROUP SUMMARY")

group_summary = (
    full_population.groupby("experiment_group")
    [baseline_metrics + ["had_pre_experiment_order"]]
    .mean()
    .reset_index()
)

print(group_summary.round(4).to_string(index=False))

group_summary.to_csv(
    OUTPUT_DIR / "pre_experiment_group_summary.csv",
    index=False
)

# ------------------------------------------------------------
# 11. WELCH'S T-TESTS
# ------------------------------------------------------------

print("\n10. BASELINE STATISTICAL TESTS")

control = full_population.loc[
    full_population["experiment_group"] == "control"
]

treatment = full_population.loc[
    full_population["experiment_group"] == "free_delivery"
]

if len(control) == 0 or len(treatment) == 0:
    raise ValueError("One experiment group is empty.")

test_metrics = baseline_metrics + ["had_pre_experiment_order"]

results = []

for metric in test_metrics:

    control_values = control[metric].astype(float).to_numpy()
    treatment_values = treatment[metric].astype(float).to_numpy()

    test = stats.ttest_ind(
        treatment_values,
        control_values,
        equal_var=False,
        alternative="two-sided"
    )

    control_mean = np.mean(control_values)
    treatment_mean = np.mean(treatment_values)

    difference = treatment_mean - control_mean

    control_variance = np.var(control_values, ddof=1)
    treatment_variance = np.var(treatment_values, ddof=1)

    standard_error = np.sqrt(
        control_variance / len(control_values)
        + treatment_variance / len(treatment_values)
    )

    if standard_error > 0:
        degrees_freedom = (
            (control_variance / len(control_values)
             + treatment_variance / len(treatment_values)) ** 2
            /
            (
                (control_variance / len(control_values)) ** 2
                / (len(control_values) - 1)
                +
                (treatment_variance / len(treatment_values)) ** 2
                / (len(treatment_values) - 1)
            )
        )

        critical_value = stats.t.ppf(
            0.975,
            degrees_freedom
        )

        ci_lower = difference - critical_value * standard_error
        ci_upper = difference + critical_value * standard_error

    else:
        ci_lower = difference
        ci_upper = difference

    results.append({
        "metric": metric,
        "control_mean": control_mean,
        "treatment_mean": treatment_mean,
        "treatment_minus_control": difference,
        "confidence_interval_95_lower": ci_lower,
        "confidence_interval_95_upper": ci_upper,
        "welch_t_statistic": test.statistic,
        "p_value": test.pvalue
    })

results_df = pd.DataFrame(results)

# ------------------------------------------------------------
# 12. HOLM MULTIPLE-TEST CORRECTION
# ------------------------------------------------------------

print("\n11. APPLYING HOLM CORRECTION")

p_values = results_df["p_value"].to_numpy()

number_of_tests = len(p_values)

sorted_indices = np.argsort(p_values)

adjusted_p_values = np.empty(number_of_tests)

running_max = 0.0

for rank, original_index in enumerate(sorted_indices):

    adjusted = (
        number_of_tests - rank
    ) * p_values[original_index]

    running_max = max(running_max, adjusted)

    adjusted_p_values[original_index] = min(
        running_max,
        1.0
    )

results_df["holm_adjusted_p_value"] = adjusted_p_values

results_df["significant_at_5_percent"] = (
    results_df["holm_adjusted_p_value"] < 0.05
)

print(
    results_df.round(6).to_string(index=False)
)

results_df.to_csv(
    OUTPUT_DIR / "pre_experiment_balance_tests.csv",
    index=False
)

# ------------------------------------------------------------
# 13. BASELINE BALANCE INTERPRETATION
# ------------------------------------------------------------

print("\n12. BASELINE BALANCE INTERPRETATION")

imbalanced_metrics = results_df.loc[
    results_df["significant_at_5_percent"],
    "metric"
].tolist()

if len(imbalanced_metrics) == 0:
    print(
        "No statistically significant baseline differences "
        "were detected after Holm correction."
    )
else:
    print(
        "Statistically significant baseline differences detected:"
    )
    for metric in imbalanced_metrics:
        print("-", metric)

# ------------------------------------------------------------
# 14. SAVE SUMMARY
# ------------------------------------------------------------

summary = {
    "assigned_customers": int(len(full_population)),
    "control_customers": int(len(control)),
    "free_delivery_customers": int(len(treatment)),
    "pre_experiment_production_orders": int(len(pre_orders)),
    "customers_with_pre_experiment_orders": int(
        full_population["had_pre_experiment_order"].sum()
    ),
    "baseline_imbalanced_metrics_after_holm": imbalanced_metrics,
    "baseline_balance_passed": len(imbalanced_metrics) == 0,
    "assignment_dates": sorted(
        [str(x) for x in experiment["assigned_at"].unique()]
    ),
    "interpretation": (
        "Baseline balance is assessed using customer-level "
        "pre-assignment metrics and Holm-adjusted Welch tests. "
        "This does not independently prove random assignment."
    )
}

with open(
    OUTPUT_DIR / "pre_experiment_balance_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4, default=str)

# ------------------------------------------------------------
# 15. FINAL OUTPUT
# ------------------------------------------------------------

print("\n13. OUTPUT FILES")

for file_path in sorted(OUTPUT_DIR.iterdir()):
    if file_path.is_file():
        print("-", file_path.name)

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("PRE-EXPERIMENT BALANCE VALIDATION COMPLETED")
print("=" * 70)
