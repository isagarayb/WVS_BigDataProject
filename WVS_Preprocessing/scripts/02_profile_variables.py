
from pathlib import Path
import pandas as pd

# Find the original dataset
data_folder = Path("data_original")
csv_files = list(data_folder.glob("*.csv"))

if len(csv_files) != 1:
    raise FileNotFoundError("Expected exactly one original CSV file.")

csv_path = csv_files[0]

# Variables selected for our project
variables = [
    "S020", "S024", "S025",
    "A001", "F135A",
    "X001", "X002", "X003", "X007", "X011",
    "D027", "D028", "D029", "D030", "D031", "D043"
]

print("READING SELECTED VARIABLES...")
df = pd.read_csv(
    csv_path,
    usecols=variables,
    encoding="utf-8-sig",
    low_memory=False
)

print(f"\nRows loaded: {len(df):,}")
print(f"Columns loaded: {len(df.columns)}")

print("\nDATA TYPES")
print(df.dtypes)

print("\nMISSING VALUES")
print(df.isna().sum().sort_values(ascending=False))

# Inspect the response codes before deciding how to clean them
for variable in variables:
    print(f"\n{'=' * 45}")
    print(f"VARIABLE: {variable}")
    print(df[variable].value_counts(dropna=False).head(20))

print("\nPROFILE COMPLETED.")
