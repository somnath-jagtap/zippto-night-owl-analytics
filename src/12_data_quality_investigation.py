
import pandas as pd
import json
from pathlib import Path

# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS - DATA QUALITY INVESTIGATION
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR = BASE_DIR / "outputs" / "data_quality"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - DATA QUALITY INVESTIGATION")
print("=" * 70)

# 1. LOAD DATASETS
print("\n1. LOADING PROCESSED DATASETS")

orders = pd.read_csv(PROCESSED_DIR / "orders_cleaned.csv")
customers = pd.read_csv(PROCESSED_DIR / "customers_cleaned.csv")
stores = pd.read_csv(PROCESSED_DIR / "stores_cleaned.csv")
riders = pd.read_csv(PROCESSED_DIR / "riders_cleaned.csv")
experiment = pd.read_csv(
    PROCESSED_DIR / "experiment_assignment_cleaned.csv"
)
rider_cost = pd.read_csv(
    PROCESSED_DIR / "cost_rider_by_hour_cleaned.csv"
)

print("All datasets loaded successfully.")

# 2. BASIC QUALITY OVERVIEW
print("\n2. BASIC QUALITY OVERVIEW")

print("Total orders:", len(orders))
print("Total customers:", len(customers))
print("Total stores:", len(stores))
print("Total riders:", len(riders))

quality_summary = {}

# 3. NEGATIVE AND ZERO GMV INVESTIGATION
print("\n3. NEGATIVE AND ZERO GMV INVESTIGATION")

negative_gmv = orders[orders["gmv"] < 0].copy()
zero_gmv = orders[orders["gmv"] == 0].copy()

print("Negative GMV records:", len(negative_gmv))
print("Zero GMV records:", len(zero_gmv))

print("\nNegative GMV by status:")
print(negative_gmv["status"].value_counts().to_string())

print("\nNegative GMV by source system:")
print(negative_gmv["source_system"].value_counts().to_string())

print("\nNegative GMV statistics:")
print(negative_gmv["gmv"].describe().round(2).to_string())

negative_gmv.to_csv(
    OUTPUT_DIR / "negative_gmv_records.csv",
    index=False
)

zero_gmv.to_csv(
    OUTPUT_DIR / "zero_gmv_records.csv",
    index=False
)

quality_summary["negative_gmv_records"] = len(negative_gmv)
quality_summary["zero_gmv_records"] = len(zero_gmv)

# 4. TEST ORDER INVESTIGATION
print("\n4. TEST ORDER INVESTIGATION")

test_orders = orders[orders["is_test"] == True].copy()
production_orders = orders[orders["is_test"] == False].copy()

print("Test orders:", len(test_orders))
print("Production orders:", len(production_orders))

print("\nTest orders by status:")
print(test_orders["status"].value_counts().to_string())

print("\nTest orders by city:")
print(test_orders["city"].value_counts().to_string())

print("\nTop customers in test orders:")
print(test_orders["customer_id"].value_counts().head(10).to_string())

test_orders.to_csv(
    OUTPUT_DIR / "test_orders.csv",
    index=False
)

quality_summary["test_orders"] = len(test_orders)
quality_summary["production_orders"] = len(production_orders)

# 5. ORDER STATUS AND GMV INVESTIGATION
print("\n5. ORDER STATUS AND GMV INVESTIGATION")

status_analysis = (
    orders.groupby("status")
    .agg(
        order_count=("order_id", "count"),
        total_gmv=("gmv", "sum"),
        average_gmv=("gmv", "mean"),
        total_discount=("discount", "sum"),
        missing_delivery_times=("delivered_minutes", "count")
    )
)

# Convert count of available delivery times into missing count
status_analysis["missing_delivery_times"] = (
    orders.groupby("status")["delivered_minutes"]
    .apply(lambda x: x.isna().sum())
)

status_analysis = status_analysis.round(2)

print(status_analysis.to_string())

status_analysis.to_csv(
    OUTPUT_DIR / "status_gmv_analysis.csv"
)

# 6. MISSING DELIVERY TIME INVESTIGATION
print("\n6. MISSING DELIVERY TIME INVESTIGATION")

missing_delivery = orders[
    orders["delivered_minutes"].isna()
].copy()

print("Missing delivery records:", len(missing_delivery))

print("\nMissing delivery times by status:")
print(
    missing_delivery["status"]
    .value_counts()
    .to_string()
)

print("\nMissing delivery times by city:")
print(
    missing_delivery["city"]
    .value_counts()
    .to_string()
)

missing_delivery.to_csv(
    OUTPUT_DIR / "missing_delivery_records.csv",
    index=False
)

quality_summary["missing_delivery_times"] = len(missing_delivery)

# 7. DISCOUNT INVESTIGATION
print("\n7. DISCOUNT INVESTIGATION")

negative_discount = orders[orders["discount"] < 0].copy()
high_discount = orders[orders["discount"] > 75].copy()

print("Negative discount records:", len(negative_discount))
print("Discounts above 75:", len(high_discount))

print("\nDiscount statistics:")
print(orders["discount"].describe().round(2).to_string())

print("\nPromo code usage:")
print("With promo:", orders["promo_code"].notna().sum())
print("Without promo:", orders["promo_code"].isna().sum())

negative_discount.to_csv(
    OUTPUT_DIR / "negative_discount_records.csv",
    index=False
)

high_discount.to_csv(
    OUTPUT_DIR / "high_discount_records.csv",
    index=False
)

quality_summary["negative_discount_records"] = len(negative_discount)
quality_summary["discount_above_75_records"] = len(high_discount)

# 8. DELIVERY FEE INVESTIGATION
print("\n8. DELIVERY FEE INVESTIGATION")

negative_fees = orders[orders["delivery_fee"] < 0].copy()
zero_fees = orders[orders["delivery_fee"] == 0].copy()

print("Negative delivery fees:", len(negative_fees))
print("Zero delivery fees:", len(zero_fees))

print("\nDelivery fee statistics:")
print(orders["delivery_fee"].describe().round(2).to_string())

negative_fees.to_csv(
    OUTPUT_DIR / "negative_delivery_fee_records.csv",
    index=False
)

zero_fees.to_csv(
    OUTPUT_DIR / "zero_delivery_fee_records.csv",
    index=False
)

quality_summary["negative_delivery_fees"] = len(negative_fees)
quality_summary["zero_delivery_fees"] = len(zero_fees)

# 9. ENTITY DUPLICATE INVESTIGATION
print("\n9. ENTITY DUPLICATE INVESTIGATION")

entity_checks = {
    "Customers": (customers, "customer_id"),
    "Stores": (stores, "store_id"),
    "Riders": (riders, "rider_id"),
    "Experiment Assignment": (experiment, "customer_id")
}

duplicate_summary = {}

for name, (dataframe, key) in entity_checks.items():

    if key in dataframe.columns:
        duplicate_count = dataframe[key].duplicated().sum()

        print(f"{name} duplicate {key} records: {duplicate_count}")

        duplicate_summary[name] = int(duplicate_count)

        if duplicate_count > 0:
            dataframe[
                dataframe[key].duplicated(keep=False)
            ].to_csv(
                OUTPUT_DIR / f"{name.lower().replace(' ', '_')}_duplicates.csv",
                index=False
            )
    else:
        print(f"{name}: {key} column not found; check skipped.")

quality_summary["entity_duplicate_counts"] = duplicate_summary

# 10. FINAL QUALITY SUMMARY
print("\n10. FINAL DATA QUALITY SUMMARY")

print(json.dumps(quality_summary, indent=4))

with open(
    OUTPUT_DIR / "data_quality_summary.json",
    "w"
) as file:
    json.dump(quality_summary, file, indent=4)

print("\nAll investigation reports saved successfully.")

print("Output folder:", OUTPUT_DIR)

print("\n" + "=" * 70)
print("DATA QUALITY INVESTIGATION COMPLETED SUCCESSFULLY")
print("=" * 70)
