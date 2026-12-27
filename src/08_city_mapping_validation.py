
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

CITY_MAPPING = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

# Normalize city values
orders["city_normalized"] = (
    orders["city"]
    .astype("string")
    .str.strip()
    .str.lower()
)

# Apply mapping
orders["city_standardized"] = (
    orders["city_normalized"].map(CITY_MAPPING)
)

print("=" * 60)
print("CITY MAPPING VALIDATION")
print("=" * 60)

print("\n1. STANDARDIZED CITY DISTRIBUTION")
print(orders["city_standardized"].value_counts(dropna=False))

print("\n2. UNMAPPED CITY VALUES")
print(
    orders.loc[
        orders["city_standardized"].isna(),
        "city"
    ].value_counts(dropna=False)
)

print("\n3. TOTAL UNMAPPED ORDERS")
print(orders["city_standardized"].isna().sum())

print("\n4. TOTAL ORDERS")
print(len(orders))

print("\nCITY MAPPING VALIDATION COMPLETED")
