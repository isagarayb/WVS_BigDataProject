
from pathlib import Path
import pandas as pd

# Locate the original dataset
data_folder = Path("data_original")
csv_files = list(data_folder.glob("*.csv"))

if len(csv_files) != 1:
    raise FileNotFoundError(
        f"Expected exactly one CSV in {data_folder}, "
        f"but found {len(csv_files)}."
    )

csv_path = csv_files[0]

print("WVS DATASET INSPECTION")
print("-" * 40)
print(f"File: {csv_path.name}")
print(f"Size: {csv_path.stat().st_size / (1024 ** 3):.2f} GB")

# Read only five rows — this does not load the full dataset
sample = pd.read_csv(
    csv_path,
    encoding="utf-8-sig",
    nrows=5
)

print(f"\nNumber of columns: {len(sample.columns)}")
print(f"Sample dimensions: {sample.shape}")

required_variables = [
    "S020", "S024", "S025",
    "A001", "F135A",
    "X001", "X002", "X003", "X007", "X011",
    "D027", "D028", "D029", "D030", "D031", "D043"
]

available = [v for v in required_variables if v in sample.columns]
missing = [v for v in required_variables if v not in sample.columns]

print("\nVARIABLE CHECK")
print("-" * 40)
print(f"Found: {len(available)} of {len(required_variables)}")

print("\nAvailable variables:")
print(available)

if missing:
    print("\nMissing variables:")
    print(missing)

print("\nFirst 15 column names:")
print(list(sample.columns[:15]))

print("\nInspection completed.")
