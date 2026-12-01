"""Run ONCE on your computer to shrink the big Zomato CSV.

Usage:  python prepare_data.py path/to/zomato.csv
Creates data/zomato.csv.gz with only the columns the analysis needs.
"""
import sys
import pandas as pd

KEEP = ["name", "online_order", "book_table", "rate", "votes", "location",
        "rest_type", "cuisines", "approx_cost(for two people)",
        "listed_in(type)", "listed_in(city)"]

src = sys.argv[1] if len(sys.argv) > 1 else "zomato.csv"
df = pd.read_csv(src, encoding="utf-8", low_memory=False)
cols = [c for c in KEEP if c in df.columns]
missing = [c for c in KEEP if c not in df.columns]
print("Keeping:", cols)
if missing:
    print("Not found (ignored):", missing)
    print("All columns in your file:", list(df.columns))
import os
os.makedirs("data", exist_ok=True)
df = df[cols].drop_duplicates()
df.to_csv("data/zomato.csv.gz", index=False, compression="gzip")
print("Saved data/zomato.csv.gz with", len(df), "rows")
