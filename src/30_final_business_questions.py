
from pathlib import Path
import pandas as pd

print("=" * 75)
print("ZIPPTO NIGHT OWL ANALYTICS")
print("SCRIPT 30 - FINAL BUSINESS QUESTIONS DATA AUDIT")
print("=" * 75)

# Project folders
BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
OUTPUT_DIR = BASE_DIR / "outputs" / "final_business_analysis"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------
# 1. FIND ALL CSV FILES
# ---------------------------------------------------------
print("\n1. DISCOVERING DATA FILES")

files = []

for folder in [RAW_DIR, PROCESSED_DIR]:
    if folder.exists():
        for file in sorted(folder.glob("*.csv")):
            files.append(file)

if not files:
    raise FileNotFoundError("No CSV files found in data/raw or data/processed.")

inventory = []

for file in files:
    try:
        df = pd.read_csv(file, nrows=5)
        full_df = pd.read_csv(file)

        inventory.append({
            "file_name": file.name,
            "folder": str(file.parent.relative_to(BASE_DIR)),
            "rows": len(full_df),
            "columns_count": len(full_df.columns),
            "columns": ", ".join(full_df.columns.astype(str))
        })

        print(f"\nFILE: {file.name}")
        print(f"LOCATION: {file.parent.relative_to(BASE_DIR)}")
        print(f"COLUMNS: {list(df.columns)}")
        print(f"ROWS: {len(full_df):,}")

    except Exception as e:
        print(f"\nERROR reading {file.name}: {e}")

inventory_df = pd.DataFrame(inventory)
inventory_df.to_csv(
    OUTPUT_DIR / "data_file_inventory.csv",
    index=False
)

# ---------------------------------------------------------
# 2. IDENTIFY COST-RELATED FILES
# ---------------------------------------------------------
print("\n\n2. COST-RELATED DATA INVESTIGATION")

keywords = [
    "cost", "rider", "packaging", "store",
    "night", "expense", "fee"
]

cost_files = [
    file for file in files
    if any(keyword in file.name.lower() for keyword in keywords)
]

if not cost_files:
    print("No cost-related CSV files identified.")
else:
    for file in cost_files:
        print("\n" + "-" * 65)
        print("COST FILE:", file.name)

        try:
            df = pd.read_csv(file)

            print("Shape:", df.shape)
            print("Columns:", list(df.columns))
            print("\nFirst 10 rows:")
            print(df.head(10).to_string(index=False))

            print("\nData types:")
            print(df.dtypes.to_string())

        except Exception as e:
            print("Could not inspect:", e)

# ---------------------------------------------------------
# 3. INSPECT EXPERIMENT AND ORDER DATA
# ---------------------------------------------------------
print("\n\n3. IMPORTANT PROCESSED DATASET SCHEMAS")

important_files = [
    "orders_cleaned.csv",
    "customers_cleaned.csv",
    "stores_cleaned.csv",
    "riders_cleaned.csv",
    "experiment_assignment_cleaned.csv"
]

for filename in important_files:
    path = PROCESSED_DIR / filename

    if path.exists():
        df = pd.read_csv(path, nrows=5)

        print(f"\n{filename}")
        print("Columns:", list(df.columns))
        print(df.head(3).to_string(index=False))
    else:
        print(f"\nMISSING: {filename}")

# ---------------------------------------------------------
# 4. INSPECT QUESTIONS FILE
# ---------------------------------------------------------
print("\n\n4. BUSINESS QUESTIONS FILE")

question_files = [
    BASE_DIR / "questions.md",
    RAW_DIR / "questions.md",
    BASE_DIR / "data" / "questions.md"
]

found_questions = False

for path in question_files:
    if path.exists():
        print("\nFound:", path.relative_to(BASE_DIR))
        print(path.read_text(encoding="utf-8"))
        found_questions = True
        break

if not found_questions:
    print("questions.md not found in standard locations.")

# ---------------------------------------------------------
# 5. SAVE AUDIT SUMMARY
# ---------------------------------------------------------
print("\n\n5. SAVING DATA AUDIT")

print("Total CSV files discovered:", len(inventory_df))
print("Raw files:", sum(
    item["folder"] == "data/raw" for item in inventory
))
print("Processed files:", sum(
    item["folder"] == "data/processed" for item in inventory
))

print("\nInventory saved to:")
print(OUTPUT_DIR / "data_file_inventory.csv")

print("\n" + "=" * 75)
print("SCRIPT 30 DATA AUDIT COMPLETED")
print("Share the complete terminal output before proceeding.")
print("=" * 75)
