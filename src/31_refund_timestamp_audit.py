
from pathlib import Path
import pandas as pd
import json

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"
PROCESSED = BASE / "data" / "processed"
OUT = BASE / "outputs" / "final_business_analysis"
OUT.mkdir(parents=True, exist_ok=True)

print("=" * 70)
print("SCRIPT 31 - REFUND AND TIMESTAMP AUDIT")
print("=" * 70)

# 1. Inspect refund rows in cleaned data
orders = pd.read_csv(PROCESSED / "orders_cleaned.csv")

print("\n1. REFUND ROW INVESTIGATION")
print("Total cleaned rows:", len(orders))
print("Status counts:")
print(orders["status"].value_counts(dropna=False).to_string())

refunds = orders[
    orders["status"].astype(str).str.upper().str.contains("REFUND", na=False)
].copy()

print("\nRefund rows:", len(refunds))
print("Refund columns:", list(refunds.columns))

inspect_cols = [
    c for c in [
        "order_id", "customer_id", "store_id", "city",
        "created_at", "status", "gmv", "discount",
        "delivery_fee", "promo_code"
    ] if c in refunds.columns
]

print("\nSample refund rows:")
print(refunds[inspect_cols].head(15).to_string(index=False))

# Check whether refund order IDs match delivered order IDs
delivered = orders[
    orders["status"].astype(str).str.upper().eq("DELIVERED")
].copy()

refund_ids = set(refunds["order_id"].dropna().astype(str))
delivered_ids = set(delivered["order_id"].dropna().astype(str))

print("\nRefund order IDs matching delivered order IDs:",
      len(refund_ids.intersection(delivered_ids)))
print("Refund order IDs not matching delivered order IDs:",
      len(refund_ids - delivered_ids))

# 2. Inspect raw timestamps
print("\n\n2. RAW TIMESTAMP INVESTIGATION")

raw_orders = pd.read_csv(RAW / "orders.csv")

raw_ts = raw_orders["created_at"].astype(str).str.strip()

utc_mask = (
    raw_ts.str.endswith("+00:00")
    | raw_ts.str.endswith("Z")
    | raw_ts.str.endswith("+0000")
)

print("Raw order rows:", len(raw_orders))
print("Raw timestamps ending in UTC indicators:", int(utc_mask.sum()))
print("Raw timestamp examples:")
print(raw_ts.head(10).to_string(index=False))

# 3. Inspect cleaning summary
print("\n\n3. CLEANING SUMMARY")

summary_path = PROCESSED / "cleaning_summary.json"

if summary_path.exists():
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    print(json.dumps(summary, indent=2, default=str))
else:
    print("cleaning_summary.json not found.")

# 4. Inspect store-night cost assumptions
print("\n\n4. COST SHEET")

cost_path = RAW / "cost_sheet.json"
cost = json.loads(cost_path.read_text(encoding="utf-8"))

print(json.dumps(cost, indent=2))

# 5. Save refund sample for review
refunds[inspect_cols].head(100).to_csv(
    OUT / "refund_row_sample.csv",
    index=False
)

print("\nSample saved to:", OUT / "refund_row_sample.csv")
print("\n" + "=" * 70)
print("SCRIPT 31 AUDIT COMPLETED")
print("Share the complete terminal output.")
print("=" * 70)
