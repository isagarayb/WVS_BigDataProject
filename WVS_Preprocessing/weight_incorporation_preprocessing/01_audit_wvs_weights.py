import pandas as pd
from pathlib import Path

BASE_FOLDER = Path(__file__).resolve().parents[1]

file_path = BASE_FOLDER / "data_original" / "WVS_Time_Series_1981-2022_csv_v5_0.csv"

# Read only the survey weight column, in chunks
chunks = pd.read_csv(
    file_path,
    usecols=["S018"],
    dtype=str,
    chunksize=100_000,
    encoding="utf-8-sig"
)

weights = pd.concat(
    [chunk["S018"] for chunk in chunks],
    ignore_index=True
)

# Convert values to numbers
weights = pd.to_numeric(weights, errors="coerce")

print("\n--- S018 WEIGHT AUDIT ---")
print("Total records:", len(weights))
print("Missing or invalid:", weights.isna().sum())
print("Usable numeric values:", weights.notna().sum())

print("\nSpecial missing codes:")
for code in [-1, -2, -3, -4, -5]:
    print(f"{code}: {(weights == code).sum()}")

valid_weights = weights[~weights.isin([-1, -2, -3, -4, -5])].dropna()

print("\nWeight summary:")
print(valid_weights.describe())