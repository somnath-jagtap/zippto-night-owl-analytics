
from pathlib import Path
import pandas as pd
import json

# Project data location
DATA_DIR = Path(__file__).resolve().parent.parent / "data" / "raw"

expected_files = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
    "cost_sheet.json",
    "questions.md",
    "README.md"
]

print("=" * 60)
print("ZIPPTO NIGHT OWL ANALYTICS - DATA VALIDATION")
print("=" * 60)

# Check whether expected files exist
print("\n1. FILE AVAILABILITY")

for filename in expected_files:
    file_path = DATA_DIR / filename
    status = "FOUND" if file_path.exists() else "MISSING"
    print(f"{filename}: {status}")

# Validate CSV files
print("\n2. CSV DATA QUALITY")

csv_files = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv"
]

for filename in csv_files:
    file_path = DATA_DIR / filename

    if not file_path.exists():
        continue

    try:
        df = pd.read_csv(file_path, low_memory=False)

        print(f"\n--- {filename} ---")
        print("Rows:", len(df))
        print("Columns:", len(df.columns))
        print("Exact duplicate rows:", df.duplicated().sum())
        print("Missing values:", df.isnull().sum().sum())

        print("\nColumn-wise missing values:")
        print(df.isnull().sum().to_string())

        print("\nColumn names:")
        print(df.columns.tolist())

    except Exception as error:
        print(f"Error reading {filename}: {error}")

# Validate JSON file
print("\n3. JSON VALIDATION")

json_path = DATA_DIR / "cost_sheet.json"

if json_path.exists():
    try:
        with open(json_path, "r", encoding="utf-8") as file:
            json.load(file)
        print("cost_sheet.json: Valid JSON")
    except Exception as error:
        print("JSON validation error:", error)

print("\n" + "=" * 60)
print("VALIDATION COMPLETED")
print("=" * 60)
