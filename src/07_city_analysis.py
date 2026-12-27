
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

print("=" * 60)
print("CITY DATA QUALITY ANALYSIS")
print("=" * 60)

print("\n1. UNIQUE CITY VALUES")
print(orders["city"].nunique())

print("\n2. CITY FREQUENCY")
print(
    orders["city"]
    .value_counts(dropna=False)
    .to_string()
)

print("\n3. CITY VALUES AFTER LOWERCASE AND STRIP")

normalized = (
    orders["city"]
    .astype("string")
    .str.strip()
    .str.lower()
)

print(normalized.value_counts(dropna=False).to_string())

print("\n4. CITY VALUES IN REFERENCE TABLES")

customers = pd.read_csv(DATA_DIR / "customers.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
riders = pd.read_csv(DATA_DIR / "riders.csv")

print("\nCustomers:")
print(customers["city"].value_counts().to_string())

print("\nStores:")
print(stores["city"].value_counts().to_string())

print("\nRiders:")
print(riders["city"].value_counts().to_string())

print("\nCITY ANALYSIS COMPLETED")
