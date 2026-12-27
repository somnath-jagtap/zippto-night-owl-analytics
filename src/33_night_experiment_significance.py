
from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats
import json

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS")
print("SCRIPT 33 - NIGHT EXPERIMENT SIGNIFICANCE")
print("=" * 70)

BASE = Path(__file__).resolve().parent.parent
PROCESSED = BASE / "data" / "processed"
OUT = BASE / "outputs" / "final_business_analysis"

orders = pd.read_csv(PROCESSED / "orders_cleaned.csv")
assignments = pd.read_csv(
    PROCESSED / "experiment_assignment_cleaned.csv"
)

def parse_bool(series):
    return series.astype(str).str.strip().str.lower().isin(
        ["true", "1", "yes", "y"]
    )

orders = orders[~parse_bool(orders["is_test"])].copy()

orders["status"] = orders["status"].astype(str).str.upper()

orders["created_at"] = pd.to_datetime(
    orders["created_at"], utc=True, errors="coerce"
)

orders["created_at_ist"] = (
    orders["created_at"].dt.tz_convert("Asia/Kolkata")
)

launch = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")

orders = orders[
    (orders["status"] == "DELIVERED")
    & (orders["created_at_ist"] >= launch)
    & (orders["created_at_ist"].dt.hour < 4)
].copy()

assignments["experiment_group"] = (
    assignments["experiment_group"].astype(str).str.lower()
)

# All assigned users remain in the denominator, including zero-night-order users.
night_counts = (
    orders.groupby("customer_id")["order_id"]
    .nunique()
    .rename("night_orders")
)

user_metrics = assignments[
    ["customer_id", "experiment_group"]
].drop_duplicates().copy()

user_metrics = user_metrics.merge(
    night_counts,
    left_on="customer_id",
    right_index=True,
    how="left"
)

user_metrics["night_orders"] = (
    user_metrics["night_orders"].fillna(0)
)

control = user_metrics.loc[
    user_metrics["experiment_group"] == "control",
    "night_orders"
]

treatment = user_metrics.loc[
    user_metrics["experiment_group"] == "free_delivery",
    "night_orders"
]

print("\n1. GROUP SUMMARY")

summary = user_metrics.groupby("experiment_group").agg(
    assigned_users=("customer_id", "nunique"),
    total_night_orders=("night_orders", "sum"),
    mean_night_orders=("night_orders", "mean"),
    std_night_orders=("night_orders", "std")
).reset_index()

print(summary.to_string(index=False))

control_mean = control.mean()
treatment_mean = treatment.mean()

lift = (
    (treatment_mean / control_mean - 1) * 100
    if control_mean else np.nan
)

print("\n2. TREATMENT EFFECT")
print(f"Control mean: {control_mean:.6f}")
print(f"Free-delivery mean: {treatment_mean:.6f}")
print(f"Absolute difference: {treatment_mean - control_mean:.6f}")
print(f"Relative lift: {lift:.2f}%")

# Welch independent-samples t-test
test = stats.ttest_ind(
    treatment,
    control,
    equal_var=False,
    nan_policy="omit"
)

# Welch confidence interval for difference in means
n_t = len(treatment)
n_c = len(control)

var_t = treatment.var(ddof=1)
var_c = control.var(ddof=1)

se = np.sqrt(var_t / n_t + var_c / n_c)

df_num = (var_t / n_t + var_c / n_c) ** 2
df_den = (
    (var_t / n_t) ** 2 / (n_t - 1)
    + (var_c / n_c) ** 2 / (n_c - 1)
)

welch_df = df_num / df_den

critical = stats.t.ppf(0.975, welch_df)

difference = treatment_mean - control_mean
ci_low = difference - critical * se
ci_high = difference + critical * se

print("\n3. STATISTICAL TEST")
print("Test: Welch independent-samples t-test")
print(f"t-statistic: {test.statistic:.6f}")
print(f"Degrees of freedom: {welch_df:.2f}")
print(f"p-value: {test.pvalue:.10f}")
print(f"95% CI: [{ci_low:.6f}, {ci_high:.6f}]")
print("Significant at 5%:", test.pvalue < 0.05)

result = {
    "control_users": int(n_c),
    "treatment_users": int(n_t),
    "control_mean_night_orders": float(control_mean),
    "treatment_mean_night_orders": float(treatment_mean),
    "absolute_difference": float(difference),
    "relative_lift_pct": float(lift),
    "welch_t_statistic": float(test.statistic),
    "welch_degrees_of_freedom": float(welch_df),
    "p_value": float(test.pvalue),
    "ci_95_lower": float(ci_low),
    "ci_95_upper": float(ci_high),
    "significant_at_5_pct": bool(test.pvalue < 0.05)
}

summary.to_csv(
    OUT / "night_experiment_group_summary.csv",
    index=False
)

user_metrics.to_csv(
    OUT / "night_experiment_customer_metrics.csv",
    index=False
)

(OUT / "night_experiment_significance.json").write_text(
    json.dumps(result, indent=4),
    encoding="utf-8"
)

print("\n4. FILES SAVED")
print("night_experiment_group_summary.csv")
print("night_experiment_customer_metrics.csv")
print("night_experiment_significance.json")

print("\nSCRIPT 33 COMPLETED")
print("=" * 70)
