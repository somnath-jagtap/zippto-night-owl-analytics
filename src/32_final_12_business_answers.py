
from pathlib import Path
import pandas as pd
import numpy as np
import json
import re

print("=" * 80)
print("ZIPPTO NIGHT OWL ANALYTICS")
print("SCRIPT 32 - FINAL 12 BUSINESS QUESTIONS ANALYSIS")
print("=" * 80)

# =========================================================
# 1. PATHS AND CONFIGURATION
# =========================================================

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
PROCESSED = BASE / "data" / "processed"
OUT = BASE / "outputs" / "final_business_analysis"

OUT.mkdir(parents=True, exist_ok=True)

LAUNCH = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")

GROSS_MARGIN = 0.22
PACKAGING_COST = 7.0
NIGHT_STORE_COST = 2300.0

# =========================================================
# 2. LOAD DATA
# =========================================================

print("\n1. LOADING DATASETS")

orders = pd.read_csv(PROCESSED / "orders_cleaned.csv")
stores = pd.read_csv(PROCESSED / "stores_cleaned.csv")
assignments = pd.read_csv(
    PROCESSED / "experiment_assignment_cleaned.csv"
)
rider_costs = pd.read_csv(
    PROCESSED / "cost_rider_by_hour_cleaned.csv"
)
raw_orders = pd.read_csv(RAW / "orders.csv")

cost_sheet = json.loads(
    (RAW / "cost_sheet.json").read_text(encoding="utf-8")
)

GROSS_MARGIN = float(cost_sheet["gross_margin_on_goods"])
PACKAGING_COST = float(cost_sheet["packaging_cost_per_order"])
NIGHT_STORE_COST = float(
    cost_sheet["night_store_cost_per_store_per_night_inr"]
)

print("Orders:", len(orders))
print("Stores:", len(stores))
print("Experiment assignments:", len(assignments))
print("Rider cost rows:", len(rider_costs))
print("Raw orders:", len(raw_orders))

# =========================================================
# 3. CLEAN FLAGS AND TIMESTAMPS
# =========================================================

print("\n2. PREPARING ORDER DATA")

def parse_bool(series):
    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes", "y"])
    )

orders["is_test_flag"] = parse_bool(orders["is_test"])

orders["created_at_utc"] = pd.to_datetime(
    orders["created_at"],
    utc=True,
    errors="coerce"
)

orders["created_at_ist"] = (
    orders["created_at_utc"].dt.tz_convert("Asia/Kolkata")
)

orders["order_date_ist"] = (
    orders["created_at_ist"].dt.date
)

orders["hour_ist"] = orders["created_at_ist"].dt.hour

orders["period"] = np.where(
    orders["hour_ist"].between(0, 3),
    "Night",
    "Day"
)

orders["status_clean"] = (
    orders["status"].astype(str).str.strip().str.upper()
)

# Production records only
production = orders[~orders["is_test_flag"]].copy()

# Delivered orders are the base population for business answers
delivered = production[
    production["status_clean"].eq("DELIVERED")
].copy()

delivered["gmv"] = pd.to_numeric(
    delivered["gmv"], errors="coerce"
).fillna(0)

delivered["discount"] = pd.to_numeric(
    delivered["discount"], errors="coerce"
).fillna(0)

delivered["delivery_fee"] = pd.to_numeric(
    delivered["delivery_fee"], errors="coerce"
).fillna(0)

delivered["delivered_minutes"] = pd.to_numeric(
    delivered["delivered_minutes"], errors="coerce"
)

delivered["promised_minutes"] = pd.to_numeric(
    delivered["promised_minutes"], errors="coerce"
)

# All-week delivered count
all_week_delivered_count = len(delivered)

# Since-launch delivered orders
since = delivered[
    delivered["created_at_ist"] >= LAUNCH
].copy()

print("Production delivered orders:", all_week_delivered_count)
print("Since-launch delivered orders:", len(since))
print("Night delivered orders since launch:",
      int((since["period"] == "Night").sum()))
print("Day delivered orders since launch:",
      int((since["period"] == "Day").sum()))

# =========================================================
# 4. LINK REFUND ROWS TO ORIGINAL ORDERS
# =========================================================

print("\n3. LINKING REFUNDS TO ORIGINAL DELIVERED ORDERS")

refunds = production[
    production["status_clean"].eq("REFUNDED")
].copy()

# Refund IDs have -R suffix. Remove it to recover original order ID.
refunds["parent_order_id"] = (
    refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
)

refunds["refund_gmv"] = pd.to_numeric(
    refunds["gmv"], errors="coerce"
).fillna(0)

# Attach refund amounts to the original delivered order
refund_by_parent = (
    refunds.groupby("parent_order_id")["refund_gmv"]
    .sum()
    .rename("refund_gmv")
)

delivered["order_id"] = delivered["order_id"].astype(str)

delivered = delivered.merge(
    refund_by_parent,
    left_on="order_id",
    right_index=True,
    how="left"
)

delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0)

# Refund GMV is stored as a negative amount.
delivered["refunded_gmv_abs"] = delivered["refund_gmv"].abs()

matched_refund_count = int(
    delivered["refund_gmv"].ne(0).sum()
)

unmatched_refund_count = int(
    len(refunds) - matched_refund_count
)

print("Refund rows:", len(refunds))
print("Delivered orders with linked refunds:", matched_refund_count)
print("Refund rows not linked to delivered orders:", unmatched_refund_count)

# Recreate since-launch population after refund attachment
since = delivered[
    delivered["created_at_ist"] >= LAUNCH
].copy()

# =========================================================
# 5. QUESTION 1 - CLEANED DELIVERED ORDERS
# =========================================================

print("\n4. QUESTION 1 - DELIVERED ORDERS")

q1 = all_week_delivered_count
print("Answer:", f"{q1:,}")

# =========================================================
# 6. QUESTION 2 - NET GMV BY CITY
# =========================================================

print("\n5. QUESTION 2 - CITY-WISE NET GMV")

since["net_gmv"] = since["gmv"] + since["refund_gmv"]

city_net = (
    since.groupby("city")
    .agg(
        delivered_orders=("order_id", "count"),
        delivered_gmv=("gmv", "sum"),
        refunds_gmv=("refund_gmv", "sum"),
        net_gmv=("net_gmv", "sum")
    )
    .reset_index()
    .sort_values("net_gmv", ascending=False)
)

city_net["rank"] = range(1, len(city_net) + 1)

city_net.to_csv(OUT / "city_net_gmv.csv", index=False)

print(city_net.to_string(index=False))

# =========================================================
# 7. QUESTION 3 AND 4 - NIGHT SHARE AND AOV
# =========================================================

print("\n6. QUESTIONS 3 AND 4 - NIGHT SHARE AND AOV")

period_counts = since["period"].value_counts()

night_orders = int(period_counts.get("Night", 0))
day_orders = int(period_counts.get("Day", 0))
total_since = len(since)

night_share = (
    night_orders / total_since * 100 if total_since else 0
)

period_aov = (
    since.groupby("period")["gmv"].mean()
    .to_dict()
)

night_aov = float(period_aov.get("Night", 0))
day_aov = float(period_aov.get("Day", 0))

print("Night orders:", night_orders)
print("Day orders:", day_orders)
print("Night order share:", round(night_share, 2), "%")
print("Night AOV: Rs.", round(night_aov, 2))
print("Day AOV: Rs.", round(day_aov, 2))

# =========================================================
# 8. QUESTION 5 - ON-TIME PERFORMANCE
# =========================================================

print("\n7. QUESTION 5 - ON-TIME PERFORMANCE")

since["on_time"] = (
    since["delivered_minutes"].notna()
    & since["promised_minutes"].notna()
    & (since["delivered_minutes"] <= since["promised_minutes"])
)

delivery_performance = (
    since.groupby("period")
    .agg(
        delivered_orders=("order_id", "count"),
        on_time_orders=("on_time", "sum")
    )
    .reset_index()
)

delivery_performance["on_time_pct"] = (
    delivery_performance["on_time_orders"]
    / delivery_performance["delivered_orders"] * 100
)

print(delivery_performance.to_string(index=False))

# =========================================================
# 9. QUESTION 6 AND 7 - CONTRIBUTION MARGIN
# =========================================================

print("\n8. QUESTIONS 6 AND 7 - CONTRIBUTION MARGIN")

# Net revenue:
# 22% * (delivered GMV + linked negative refunds - discount)
# + delivery fee
since["net_revenue"] = (
    GROSS_MARGIN
    * (since["gmv"] + since["refund_gmv"] - since["discount"])
    + since["delivery_fee"]
)

# Rider cost by order's IST hour
rider_cost_map = rider_costs.set_index(
    "hour"
)["rider_cost_per_order"].to_dict()

since["rider_cost"] = (
    since["hour_ist"].map(rider_cost_map)
)

if since["rider_cost"].isna().any():
    raise ValueError("Missing rider cost for one or more order hours.")

since["packaging_cost"] = PACKAGING_COST

since["variable_contribution"] = (
    since["net_revenue"]
    - since["rider_cost"]
    - since["packaging_cost"]
)

# Count calendar nights from launch through the last observed IST date.
max_ist_date = delivered["created_at_ist"].max().date()
launch_date = LAUNCH.date()

calendar_nights = len(
    pd.date_range(start=launch_date, end=max_ist_date, freq="D")
)

# Include every night-enabled store, even on zero-order nights.
stores["night_enabled_flag"] = parse_bool(stores["night_enabled"])

enabled_stores = stores[
    stores["night_enabled_flag"]
].copy()

total_enabled_store_nights = (
    len(enabled_stores) * calendar_nights
)

total_fixed_night_cost = (
    total_enabled_store_nights * NIGHT_STORE_COST
)

print("Last observed date (IST):", max_ist_date)
print("Calendar nights included:", calendar_nights)
print("Night-enabled stores:", len(enabled_stores))
print("Enabled store-nights:", total_enabled_store_nights)
print("Total night store cost: Rs.",
      round(total_fixed_night_cost, 2))

# Aggregate variable contribution by period
period_economics = (
    since.groupby("period")
    .agg(
        orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
    .reset_index()
)

# Allocate all enabled-store fixed costs to night orders.
period_economics["night_store_cost"] = np.where(
    period_economics["period"].eq("Night"),
    total_fixed_night_cost,
    0.0
)

period_economics["total_contribution"] = (
    period_economics["variable_contribution"]
    - period_economics["night_store_cost"]
)

period_economics["contribution_margin_per_order"] = (
    period_economics["total_contribution"]
    / period_economics["orders"]
)

print("\nNight/day contribution margin:")
print(period_economics.to_string(index=False))

# City-level night economics, including zero-order store-nights.
night_since = since[since["period"].eq("Night")].copy()

city_night_variable = (
    night_since.groupby("city")
    .agg(
        night_orders=("order_id", "count"),
        net_revenue=("net_revenue", "sum"),
        rider_cost=("rider_cost", "sum"),
        packaging_cost=("packaging_cost", "sum"),
        variable_contribution=("variable_contribution", "sum")
    )
    .reset_index()
)

enabled_store_counts = (
    enabled_stores.groupby("city")["store_id"]
    .nunique()
    .rename("enabled_stores")
)

city_night_variable = city_night_variable.merge(
    enabled_store_counts,
    left_on="city",
    right_index=True,
    how="left"
)

city_night_variable["enabled_stores"] = (
    city_night_variable["enabled_stores"].fillna(0)
)

city_night_variable["store_nights"] = (
    city_night_variable["enabled_stores"] * calendar_nights
)

city_night_variable["night_store_cost"] = (
    city_night_variable["store_nights"] * NIGHT_STORE_COST
)

city_night_variable["total_contribution"] = (
    city_night_variable["variable_contribution"]
    - city_night_variable["night_store_cost"]
)

city_night_variable["contribution_margin_per_night_order"] = (
    city_night_variable["total_contribution"]
    / city_night_variable["night_orders"].replace(0, np.nan)
)

city_night_variable = city_night_variable.sort_values(
    "contribution_margin_per_night_order"
)

city_night_variable.to_csv(
    OUT / "city_night_contribution_margin.csv",
    index=False
)

print("\nCity night contribution margin:")
print(city_night_variable.to_string(index=False))

# =========================================================
# 10. QUESTION 8 - NIGHT REPEAT RATE
# =========================================================

print("\n9. QUESTION 8 - NIGHT REPEAT RATE")

night_customer_orders = (
    night_since.groupby("customer_id")["order_id"]
    .nunique()
)

night_customers = len(night_customer_orders)

repeat_night_customers = int(
    (night_customer_orders >= 2).sum()
)

night_repeat_rate = (
    repeat_night_customers / night_customers * 100
    if night_customers else 0
)

print("Customers with night orders:", night_customers)
print("Customers with 2+ night orders:", repeat_night_customers)
print("Night repeat rate:", round(night_repeat_rate, 2), "%")

# =========================================================
# 11. QUESTION 9 - REFUND RATE
# =========================================================

print("\n10. QUESTION 9 - REFUND RATE")

refund_summary = (
    since.groupby("period")
    .agg(
        delivered_gmv=("gmv", "sum"),
        refunded_gmv=("refunded_gmv_abs", "sum")
    )
    .reset_index()
)

refund_summary["refund_rate_pct"] = np.where(
    refund_summary["delivered_gmv"] > 0,
    refund_summary["refunded_gmv"]
    / refund_summary["delivered_gmv"] * 100,
    0
)

print(refund_summary.to_string(index=False))

# =========================================================
# 12. QUESTIONS 10 AND 11 - CLEANING AND UTC
# =========================================================

print("\n11. QUESTIONS 10 AND 11 - DATA CLEANING COUNTS")

cleaning_summary = json.loads(
    (PROCESSED / "cleaning_summary.json").read_text(
        encoding="utf-8"
    )
)

exact_duplicates = int(
    cleaning_summary["exact_duplicate_rows_removed"]
)

duplicate_id_rows = int(
    cleaning_summary["duplicate_order_id_rows_removed"]
)

total_duplicates_removed = (
    exact_duplicates + duplicate_id_rows
)

raw_timestamp_text = (
    raw_orders["created_at"].astype(str).str.strip()
)

utc_pattern = r"(Z|[+-]00:00|[+-]0000)$"

raw_utc_count = int(
    raw_timestamp_text.str.contains(
        utc_pattern,
        case=False,
        regex=True,
        na=False
    ).sum()
)

print("Exact duplicate rows removed:", exact_duplicates)
print("Duplicate order-ID rows removed:", duplicate_id_rows)
print("Total duplicate rows removed:", total_duplicates_removed)
print("Raw rows with explicit UTC timestamp indicator:", raw_utc_count)

# =========================================================
# 13. QUESTION 12 - EXPERIMENT
# =========================================================

print("\n12. QUESTION 12 - NIGHT EXPERIMENT ANALYSIS")

assignments["assigned_at_date"] = pd.to_datetime(
    assignments["assigned_at"],
    errors="coerce"
).dt.date

assignments["experiment_group"] = (
    assignments["experiment_group"].astype(str).str.strip().str.lower()
)

# Use all assigned users as the intent-to-treat denominator.
# Night delivered orders must be after assignment and launch.
experiment_orders = since[
    since["period"].eq("Night")
].merge(
    assignments[["customer_id", "experiment_group", "assigned_at_date"]],
    on="customer_id",
    how="inner"
)

experiment_orders = experiment_orders[
    experiment_orders["order_date_ist"] >= experiment_orders["assigned_at_date"]
].copy()

group_users = (
    assignments.groupby("experiment_group")["customer_id"]
    .nunique()
    .rename("assigned_users")
)

group_night_orders = (
    experiment_orders.groupby("experiment_group")["order_id"]
    .nunique()
    .rename("night_orders")
)

experiment_summary = pd.concat(
    [group_users, group_night_orders],
    axis=1
).fillna(0).reset_index()

experiment_summary["night_orders_per_assigned_user"] = (
    experiment_summary["night_orders"]
    / experiment_summary["assigned_users"]
)

print(experiment_summary.to_string(index=False))

rates = experiment_summary.set_index(
    "experiment_group"
)["night_orders_per_assigned_user"].to_dict()

control_rate = float(rates.get("control", 0))
treatment_rate = float(rates.get("free_delivery", 0))

experiment_lift_pct = (
    (treatment_rate / control_rate - 1) * 100
    if control_rate else np.nan
)

print("Free-delivery night orders per assigned user:",
      round(treatment_rate, 4))
print("Control night orders per assigned user:",
      round(control_rate, 4))
print("Relative lift:", round(experiment_lift_pct, 2), "%")

experiment_summary.to_csv(
    OUT / "experiment_night_orders.csv",
    index=False
)

# =========================================================
# 14. SAVE PERFORMANCE TABLES
# =========================================================

delivery_performance.to_csv(
    OUT / "night_day_performance.csv",
    index=False
)

period_economics.to_csv(
    OUT / "night_day_contribution_margin.csv",
    index=False
)

refund_summary.to_csv(
    OUT / "night_day_refund_rate.csv",
    index=False
)

# =========================================================
# 15. BUILD FINAL 12-QUESTION ANSWER TABLE
# =========================================================

print("\n13. BUILDING FINAL ANSWER TABLE")

def period_value(df, period, column):
    row = df[df["period"].eq(period)]
    return float(row.iloc[0][column]) if len(row) else 0.0

night_cm = period_value(
    period_economics, "Night", "contribution_margin_per_order"
)
day_cm = period_value(
    period_economics, "Day", "contribution_margin_per_order"
)

night_on_time = period_value(
    delivery_performance, "Night", "on_time_pct"
)
day_on_time = period_value(
    delivery_performance, "Day", "on_time_pct"
)

night_refund_rate = period_value(
    refund_summary, "Night", "refund_rate_pct"
)
day_refund_rate = period_value(
    refund_summary, "Day", "refund_rate_pct"
)

worst_city = (
    city_night_variable.dropna(
        subset=["contribution_margin_per_night_order"]
    ).iloc[0]
)

answers = [
    {
        "question": 1,
        "business_question": "How many cleaned delivered orders are there across all 16 weeks?",
        "answer": f"{q1:,}",
        "query": "COUNT(DISTINCT order_id) WHERE status = 'DELIVERED' AND is_test = FALSE"
    },
    {
        "question": 2,
        "business_question": "What is net GMV by city since launch, ranked?",
        "answer": "; ".join(
            f"{r.city}: Rs. {r.net_gmv:,.2f}"
            for r in city_net.itertuples()
        ),
        "query": "GROUP BY city; SUM(delivered.gmv + linked_refund.gmv); ORDER BY net_gmv DESC"
    },
    {
        "question": 3,
        "business_question": "What share of delivered orders since launch are night orders?",
        "answer": f"{night_share:.2f}%",
        "query": "100 * COUNT(Night delivered orders) / COUNT(All delivered orders since launch)"
    },
    {
        "question": 4,
        "business_question": "What is AOV for night and day orders since launch?",
        "answer": f"Night: Rs. {night_aov:.2f}; Day: Rs. {day_aov:.2f}",
        "query": "AVG(gmv) GROUP BY period WHERE delivered and order timestamp >= launch"
    },
    {
        "question": 5,
        "business_question": "What is on-time percentage for night and day orders?",
        "answer": f"Night: {night_on_time:.2f}%; Day: {day_on_time:.2f}%",
        "query": "100 * SUM(delivered_minutes <= promised_minutes) / COUNT(delivered orders), GROUP BY period"
    },
    {
        "question": 6,
        "business_question": "What is contribution margin per order for night and day?",
        "answer": f"Night: Rs. {night_cm:.2f}; Day: Rs. {day_cm:.2f}",
        "query": "SUM(22%*(GMV + refunds - discount) + delivery_fee - rider_cost - packaging_cost - allocated_night_store_cost) / delivered_orders"
    },
    {
        "question": 7,
        "business_question": "Which city has the most negative night contribution margin per order?",
        "answer": f"{worst_city['city']}: Rs. {worst_city['contribution_margin_per_night_order']:.2f} per night order",
        "query": "GROUP BY city; (SUM(night variable contribution) - enabled_store_count * calendar_nights * 2300) / night delivered orders; ORDER BY ASC"
    },
    {
        "question": 8,
        "business_question": "What is the night repeat rate?",
        "answer": f"{night_repeat_rate:.2f}%",
        "query": "100 * COUNT(customers with >= 2 distinct delivered night orders) / COUNT(customers with >= 1 delivered night order)"
    },
    {
        "question": 9,
        "business_question": "What is refund rate for night and day?",
        "answer": f"Night: {night_refund_rate:.2f}%; Day: {day_refund_rate:.2f}%",
        "query": "100 * SUM(ABS(linked refund GMV)) / SUM(delivered GMV), GROUP BY original order period"
    },
    {
        "question": 10,
        "business_question": "How many duplicate order rows were removed?",
        "answer": f"{total_duplicates_removed:,} (exact: {exact_duplicates:,}; duplicate ID: {duplicate_id_rows:,})",
        "query": "cleaning_summary.json: exact_duplicate_rows_removed + duplicate_order_id_rows_removed"
    },
    {
        "question": 11,
        "business_question": "How many raw rows have timestamps explicitly stamped in UTC?",
        "answer": f"{raw_utc_count:,}",
        "query": "COUNT(raw created_at values ending in Z, +00:00, or +0000)"
    },
    {
        "question": 12,
        "business_question": "How many night orders per assigned user in each experiment group, and what is the lift?",
        "answer": f"Free delivery: {treatment_rate:.4f}; Control: {control_rate:.4f}; Lift: {experiment_lift_pct:.2f}%",
        "query": "Post-assignment delivered night orders / all assigned users in each group; lift = (treatment rate / control rate - 1) * 100"
    }
]

answer_df = pd.DataFrame(answers)

answer_df.to_csv(
    OUT / "business_answers.csv",
    index=False
)

# =========================================================
# 16. SAVE SUMMARY JSON
# =========================================================

summary = {
    "launch_date_ist": str(LAUNCH),
    "all_week_production_delivered_orders": int(q1),
    "since_launch_delivered_orders": int(total_since),
    "night_delivered_orders": int(night_orders),
    "day_delivered_orders": int(day_orders),
    "night_share_pct": round(night_share, 4),
    "night_aov": round(night_aov, 2),
    "day_aov": round(day_aov, 2),
    "night_on_time_pct": round(night_on_time, 4),
    "day_on_time_pct": round(day_on_time, 4),
    "night_contribution_margin_per_order": round(night_cm, 2),
    "day_contribution_margin_per_order": round(day_cm, 2),
    "night_repeat_rate_pct": round(night_repeat_rate, 4),
    "night_refund_rate_pct": round(night_refund_rate, 4),
    "day_refund_rate_pct": round(day_refund_rate, 4),
    "duplicate_rows_removed": int(total_duplicates_removed),
    "raw_utc_timestamp_rows": int(raw_utc_count),
    "free_delivery_night_orders_per_user": round(treatment_rate, 6),
    "control_night_orders_per_user": round(control_rate, 6),
    "experiment_relative_lift_pct": round(experiment_lift_pct, 4),
    "refund_rows": int(len(refunds)),
    "refund_rows_linked_to_delivered_orders": int(matched_refund_count),
    "refund_rows_not_linked_to_delivered_orders": int(unmatched_refund_count),
    "calendar_nights_included": int(calendar_nights),
    "night_enabled_stores": int(len(enabled_stores)),
    "total_enabled_store_nights": int(total_enabled_store_nights),
    "total_night_store_cost": round(total_fixed_night_cost, 2)
}

(OUT / "final_analysis_summary.json").write_text(
    json.dumps(summary, indent=4, default=str),
    encoding="utf-8"
)

# =========================================================
# 17. FINAL DISPLAY
# =========================================================

print("\n" + "=" * 80)
print("FINAL 12 BUSINESS QUESTIONS - ANSWERS")
print("=" * 80)

for row in answers:
    print(f"\nQ{row['question']}. {row['business_question']}")
    print("ANSWER:", row["answer"])

print("\n" + "=" * 80)
print("OUTPUT FILES SAVED")
print("=" * 80)

for file in sorted(OUT.glob("*")):
    print(file.name)

print("\nSCRIPT 32 COMPLETED")
print("Review all answers and share the complete terminal output.")
print("=" * 80)
