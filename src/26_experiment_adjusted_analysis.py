
"""
ZIPPTO NIGHT OWL ANALYTICS
SCRIPT 26: BASELINE-ADJUSTED EXPERIMENT ANALYSIS

Method:
Customer-level OLS regression with HC3 robust standard errors.

Post-experiment outcomes are adjusted for baseline customer behavior.

This analysis does not independently prove random assignment.
"""

from pathlib import Path
import json
import numpy as np
import pandas as pd
from scipy import stats

print("=" * 70)
print("BASELINE-ADJUSTED EXPERIMENT ANALYSIS")
print("=" * 70)

# ------------------------------------------------------------
# 1. PATHS
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

POST_PATH = (
    BASE_DIR / "outputs" / "experiment_economic_significance"
    / "full_population_customer_economics.csv"
)

BASELINE_PATH = (
    BASE_DIR / "outputs" / "experiment_pretest_balance"
    / "pre_experiment_group_summary.csv"
)

# We use the customer-level baseline data, not the group summary.
# It is generated below from the original datasets.

ORDERS_PATH = BASE_DIR / "data" / "processed" / "orders_cleaned.csv"
EXPERIMENT_PATH = (
    BASE_DIR / "data" / "processed" / "experiment_assignment_cleaned.csv"
)

OUTPUT_DIR = BASE_DIR / "outputs" / "experiment_adjusted_analysis"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------
# 2. LOAD POST-EXPERIMENT CUSTOMER DATA
# ------------------------------------------------------------

print("\n1. LOADING POST-EXPERIMENT CUSTOMER DATA")

post = pd.read_csv(POST_PATH)
orders = pd.read_csv(ORDERS_PATH)
experiment = pd.read_csv(EXPERIMENT_PATH)

print("Post-experiment customer records:", post.shape)
print("Original orders:", orders.shape)
print("Experiment assignments:", experiment.shape)

# ------------------------------------------------------------
# 3. VALIDATE DATA
# ------------------------------------------------------------

print("\n2. VALIDATING DATA")

post["customer_id"] = post["customer_id"].astype("string")
orders["customer_id"] = orders["customer_id"].astype("string")
experiment["customer_id"] = experiment["customer_id"].astype("string")

if experiment["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs in experiment assignments.")

if post["customer_id"].duplicated().any():
    raise ValueError("Duplicate customer IDs in post-experiment data.")

# ------------------------------------------------------------
# 4. FILTER PRODUCTION ORDERS
# ------------------------------------------------------------

print("\n3. PREPARING PRE-EXPERIMENT DATA")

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

for column in ["gmv", "discount", "delivery_fee"]:
    orders[column] = pd.to_numeric(
        orders[column], errors="coerce"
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
    raise ValueError("Invalid assignment dates.")

# ------------------------------------------------------------
# 5. FILTER PRE-ASSIGNMENT ORDERS
# ------------------------------------------------------------

print("\n4. FILTERING PRE-EXPERIMENT ORDERS")

matched = orders.merge(
    experiment[
        ["customer_id", "experiment_group", "assigned_at"]
    ],
    on="customer_id",
    how="inner",
    validate="many_to_one"
)

pre = matched.loc[
    matched["order_date"] < matched["assigned_at"]
].copy()

print("Pre-experiment production orders:", len(pre))

pre["is_delivered"] = (
    pre["status"] == "DELIVERED"
).astype(int)

pre["delivered_gmv"] = np.where(
    pre["status"] == "DELIVERED",
    pre["gmv"].fillna(0),
    0
)

pre["delivered_discount"] = np.where(
    pre["status"] == "DELIVERED",
    pre["discount"].fillna(0),
    0
)

pre["delivered_delivery_fee"] = np.where(
    pre["status"] == "DELIVERED",
    pre["delivery_fee"].fillna(0),
    0
)

baseline = (
    pre.groupby(["customer_id", "experiment_group"])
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
# 6. BUILD FULL POPULATION
# ------------------------------------------------------------

print("\n5. BUILDING FULL CUSTOMER POPULATION")

full = experiment[
    ["customer_id", "experiment_group"]
].drop_duplicates().copy()

full = full.merge(
    post,
    on=["customer_id", "experiment_group"],
    how="left",
    validate="one_to_one"
)

full = full.merge(
    baseline,
    on=["customer_id", "experiment_group"],
    how="left",
    validate="one_to_one"
)

post_metrics = [
    "delivered_orders",
    "delivered_gmv",
    "delivered_discounts",
    "recorded_delivery_fees",
    "estimated_rider_cost",
    "fee_minus_rider_cost"
]

baseline_metrics = [
    "pre_experiment_orders",
    "pre_experiment_delivered_orders",
    "pre_experiment_gmv",
    "pre_experiment_discounts",
    "pre_experiment_delivery_fees"
]

for column in post_metrics + baseline_metrics:
    full[column] = pd.to_numeric(
        full[column], errors="coerce"
    ).fillna(0)

full["had_pre_experiment_order"] = (
    full["pre_experiment_orders"] > 0
).astype(int)

full["treatment"] = (
    full["experiment_group"] == "free_delivery"
).astype(int)

print("Full assigned customers:", len(full))
print(full["experiment_group"].value_counts().to_string())

# ------------------------------------------------------------
# 7. DEFINE REGRESSION MODEL
# ------------------------------------------------------------

print("\n6. PREPARING REGRESSION MODEL")

# All baseline covariates are standardized.
# This improves numerical stability.

covariates = [
    "pre_experiment_orders",
    "pre_experiment_gmv",
    "pre_experiment_discounts",
    "pre_experiment_delivery_fees"
]

standardized_covariates = []

for column in covariates:
    mean = full[column].mean()
    std = full[column].std(ddof=0)

    new_column = column + "_standardized"

    if std == 0 or pd.isna(std):
        full[new_column] = 0.0
    else:
        full[new_column] = (full[column] - mean) / std

    standardized_covariates.append(new_column)

# Intercept, treatment, and baseline covariates.
X = np.column_stack([
    np.ones(len(full)),
    full["treatment"].to_numpy(dtype=float),
    *[
        full[column].to_numpy(dtype=float)
        for column in standardized_covariates
    ]
])

if np.linalg.matrix_rank(X) < X.shape[1]:
    raise ValueError(
        "Regression design matrix is rank deficient. "
        "Check baseline covariates for perfect multicollinearity."
    )

print("Regression observations:", X.shape[0])
print("Regression predictors:", X.shape[1])

# ------------------------------------------------------------
# 8. HC3 ROBUST OLS FUNCTION
# ------------------------------------------------------------

def run_hc3_regression(X, y):

    y = np.asarray(y, dtype=float)

    n, k = X.shape

    if n <= k:
        raise ValueError("Insufficient observations.")

    xtx_inverse = np.linalg.inv(X.T @ X)

    coefficients = xtx_inverse @ X.T @ y

    residuals = y - X @ coefficients

    hat_matrix_diagonal = np.sum(
        (X @ xtx_inverse) * X,
        axis=1
    )

    adjusted_residuals = (
        residuals / np.maximum(1 - hat_matrix_diagonal, 1e-10)
    )

    weighted_x = X * adjusted_residuals[:, None]

    meat = weighted_x.T @ weighted_x

    covariance = (
        xtx_inverse @ meat @ xtx_inverse
    )

    standard_errors = np.sqrt(
        np.maximum(np.diag(covariance), 0)
    )

    degrees_freedom = n - k

    t_statistics = coefficients / standard_errors

    p_values = 2 * stats.t.sf(
        np.abs(t_statistics),
        df=degrees_freedom
    )

    critical_value = stats.t.ppf(
        0.975,
        df=degrees_freedom
    )

    lower = coefficients - critical_value * standard_errors
    upper = coefficients + critical_value * standard_errors

    return {
        "coefficients": coefficients,
        "standard_errors": standard_errors,
        "t_statistics": t_statistics,
        "p_values": p_values,
        "lower": lower,
        "upper": upper,
        "degrees_freedom": degrees_freedom
    }

# ------------------------------------------------------------
# 9. RUN ADJUSTED ANALYSIS
# ------------------------------------------------------------

print("\n7. RUNNING BASELINE-ADJUSTED REGRESSIONS")

outcomes = [
    "delivered_orders",
    "delivered_gmv",
    "delivered_discounts",
    "recorded_delivery_fees",
    "estimated_rider_cost",
    "fee_minus_rider_cost"
]

results = []

for outcome in outcomes:

    y = full[outcome].to_numpy(dtype=float)

    model = run_hc3_regression(X, y)

    # Treatment is the second column of the design matrix.
    treatment_effect = model["coefficients"][1]
    standard_error = model["standard_errors"][1]
    p_value = model["p_values"][1]

    results.append({
        "outcome": outcome,
        "unadjusted_control_mean": full.loc[
            full["treatment"] == 0, outcome
        ].mean(),
        "unadjusted_treatment_mean": full.loc[
            full["treatment"] == 1, outcome
        ].mean(),
        "unadjusted_difference": (
            full.loc[full["treatment"] == 1, outcome].mean()
            - full.loc[full["treatment"] == 0, outcome].mean()
        ),
        "adjusted_treatment_effect": treatment_effect,
        "robust_standard_error": standard_error,
        "confidence_interval_95_lower": model["lower"][1],
        "confidence_interval_95_upper": model["upper"][1],
        "t_statistic": model["t_statistics"][1],
        "p_value": p_value,
        "significant_at_5_percent": p_value < 0.05
    })

results_df = pd.DataFrame(results)

# ------------------------------------------------------------
# 10. HOLM MULTIPLE-TEST CORRECTION
# ------------------------------------------------------------

print("\n8. APPLYING HOLM CORRECTION")

p_values = results_df["p_value"].to_numpy()
number_of_tests = len(p_values)

sorted_indices = np.argsort(p_values)

adjusted_p_values = np.empty(number_of_tests)

running_max = 0.0

for rank, index in enumerate(sorted_indices):

    adjusted = (
        number_of_tests - rank
    ) * p_values[index]

    running_max = max(running_max, adjusted)

    adjusted_p_values[index] = min(
        running_max,
        1.0
    )

results_df["holm_adjusted_p_value"] = adjusted_p_values

results_df["holm_significant_at_5_percent"] = (
    results_df["holm_adjusted_p_value"] < 0.05
)

print(
    results_df.round(6).to_string(index=False)
)

# ------------------------------------------------------------
# 11. SAVE RESULTS
# ------------------------------------------------------------

print("\n9. SAVING RESULTS")

results_df.to_csv(
    OUTPUT_DIR / "adjusted_experiment_effects.csv",
    index=False
)

full.to_csv(
    OUTPUT_DIR / "adjusted_customer_level_dataset.csv",
    index=False
)

# ------------------------------------------------------------
# 12. SAVE SUMMARY
# ------------------------------------------------------------

significant_outcomes = results_df.loc[
    results_df["holm_significant_at_5_percent"],
    "outcome"
].tolist()

summary = {
    "assigned_customers": int(len(full)),
    "control_customers": int((full["treatment"] == 0).sum()),
    "treatment_customers": int((full["treatment"] == 1).sum()),
    "baseline_covariates": covariates,
    "outcomes_tested": outcomes,
    "holm_significant_adjusted_outcomes": significant_outcomes,
    "method": (
        "OLS customer-level regression with treatment indicator, "
        "standardized pre-experiment covariates, and HC3 robust "
        "standard errors."
    ),
    "caution": (
        "Adjustment addresses measured baseline differences but "
        "does not prove random assignment or remove unmeasured confounding."
    ),
    "results": results_df.to_dict(orient="records")
}

with open(
    OUTPUT_DIR / "adjusted_experiment_summary.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(summary, file, indent=4, default=str)

# ------------------------------------------------------------
# 13. FINAL OUTPUT
# ------------------------------------------------------------

print("\n10. OUTPUT FILES")

for file_path in sorted(OUTPUT_DIR.iterdir()):
    if file_path.is_file():
        print("-", file_path.name)

print("\nOutput folder:")
print(OUTPUT_DIR)

print("\n" + "=" * 70)
print("BASELINE-ADJUSTED EXPERIMENT ANALYSIS COMPLETED")
print("=" * 70)
