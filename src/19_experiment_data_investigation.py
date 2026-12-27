
import pandas as pd
from pathlib import Path


# ============================================================
# ZIPPTO NIGHT OWL ANALYTICS
# EXPERIMENT DATA INVESTIGATION
# ============================================================

print("=" * 70)
print("ZIPPTO NIGHT OWL ANALYTICS - EXPERIMENT DATA INVESTIGATION")
print("=" * 70)


# 1. PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

EXPERIMENT_FILE = (
    BASE_DIR / "data" / "processed"
    / "experiment_assignment_cleaned.csv"
)

ORDERS_FILE = (
    BASE_DIR / "data" / "processed"
    / "orders_cleaned.csv"
)


# 2. LOAD DATA

print("\n1. LOADING EXPERIMENT DATA")

if not EXPERIMENT_FILE.exists():
    raise FileNotFoundError(EXPERIMENT_FILE)

experiment = pd.read_csv(EXPERIMENT_FILE)

print("Experiment rows:", len(experiment))
print("Experiment columns:", len(experiment.columns))


# 3. COLUMN INFORMATION

print("\n2. EXPERIMENT COLUMN INFORMATION")

for column in experiment.columns:
    print(
        f"{column}: "
        f"dtype={experiment[column].dtype}, "
        f"missing={experiment[column].isna().sum()}, "
        f"unique={experiment[column].nunique()}"
    )


# 4. SAMPLE RECORDS

print("\n3. FIRST 10 EXPERIMENT RECORDS")

print(
    experiment.head(10).to_string(index=False)
)


# 5. CUSTOMER ID VALIDATION

print("\n4. CUSTOMER ID VALIDATION")

if "customer_id" in experiment.columns:

    print(
        "Missing customer IDs:",
        experiment["customer_id"].isna().sum()
    )

    print(
        "Unique customer IDs:",
        experiment["customer_id"].nunique()
    )

    print(
        "Duplicate customer IDs:",
        experiment["customer_id"].duplicated().sum()
    )

else:
    print("customer_id column not found.")


# 6. CATEGORICAL COLUMN DISTRIBUTIONS

print("\n5. CATEGORICAL COLUMN DISTRIBUTIONS")

for column in experiment.columns:

    if (
        experiment[column].dtype == "object"
        or experiment[column].nunique(dropna=True) <= 20
    ):

        print(f"\nColumn: {column}")

        print(
            experiment[column]
            .value_counts(dropna=False)
            .head(20)
            .to_string()
        )


# 7. ORDER DATA OVERLAP

print("\n6. CHECKING EXPERIMENT CUSTOMER OVERLAP WITH ORDERS")

if not ORDERS_FILE.exists():
    raise FileNotFoundError(ORDERS_FILE)

orders = pd.read_csv(ORDERS_FILE)

if "customer_id" in experiment.columns:

    experiment_ids = set(
        experiment["customer_id"].dropna()
    )

    order_ids = set(
        orders["customer_id"].dropna()
    )

    matched_ids = experiment_ids.intersection(order_ids)

    print("Assigned experiment customers:", len(experiment_ids))
    print("Customers found in orders:", len(matched_ids))

    print(
        "Assigned customers without orders:",
        len(experiment_ids - order_ids)
    )

    print(
        "Production orders from assigned customers:"
    )

    if "is_test" in orders.columns:
        test_flag = (
            orders["is_test"]
            .astype(str)
            .str.strip()
            .str.lower()
            .isin(["true", "1", "yes"])
        )

        production_orders = orders[~test_flag]

        matched_production = production_orders[
            production_orders["customer_id"].isin(
                experiment_ids
            )
        ]

        print("Matched production orders:", len(matched_production))

        print(
            "Unique assigned customers with production orders:",
            matched_production["customer_id"].nunique()
        )

else:
    print("Cannot check overlap without customer_id.")


# 8. FINAL SUMMARY

print("\n7. INVESTIGATION SUMMARY")

print("Experiment dataset shape:", experiment.shape)
print("Available columns:", list(experiment.columns))

print("\n" + "=" * 70)
print("EXPERIMENT DATA INVESTIGATION COMPLETED")
print("=" * 70)
