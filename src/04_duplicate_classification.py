
import pandas as pd
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

orders = pd.read_csv(DATA_DIR / "orders.csv")

# Keep records having repeated order IDs
dup = orders[
    orders.duplicated("order_id", keep=False)
].copy()

# Count records per order ID
counts = dup.groupby("order_id").size()

print("=" * 60)
print("DUPLICATE CLASSIFICATION")
print("=" * 60)

print("\n1. NUMBER OF RECORDS PER DUPLICATE ORDER ID")
print(counts.value_counts().sort_index())

# Analyze source systems
print("\n2. SOURCE SYSTEM COMBINATIONS")

source_patterns = (
    dup.groupby("order_id")["source_system"]
    .agg(lambda x: " + ".join(sorted(x.astype(str))))
)

print(source_patterns.value_counts())

# Check whether records are exact duplicates
print("\n3. EXACT DUPLICATE ROWS")
print(dup.duplicated().sum())

# Check duplicated IDs with different customer IDs
print("\n4. DUPLICATE IDs WITH DIFFERENT CUSTOMERS")

customer_counts = dup.groupby("order_id")["customer_id"].nunique()

print((customer_counts > 1).sum())

# Check duplicated IDs with different financial values
print("\n5. DUPLICATE IDs WITH DIFFERENT GMV")

gmv_counts = dup.groupby("order_id")["gmv"].nunique()

print((gmv_counts > 1).sum())

print("\nCLASSIFICATION COMPLETED")
