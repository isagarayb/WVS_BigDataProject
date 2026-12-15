from pathlib import Path
import pandas as pd

# Folder paths
base_folder = Path(__file__).resolve().parents[1]
script_folder = Path(__file__).resolve().parent

# Main dataset
main_file = (
    base_folder
    / "data_processed"
    / "WVS_Main_Four_Generations.csv"
)

# Audited weights file
weights_file = script_folder / "S018_selected_weights_audit.csv"

# Output dataset with S018 weights
output_file = (
    base_folder
    / "data_processed"
    / "WVS_Main_Four_Generations_with_Weights.csv"
)

# Check input files
if not main_file.exists():
    raise FileNotFoundError(f"Main dataset not found: {main_file}")

if not weights_file.exists():
    raise FileNotFoundError(f"Weight audit file not found: {weights_file}")

print("Reading main dataset...")
main = pd.read_csv(main_file, dtype={"S007": "string"})

print("Reading audited S018 weights...")
weights = pd.read_csv(
    weights_file,
    usecols=["S007", "S018"],
    dtype={"S007": "string"}
)

# Ensure respondent IDs are unique in both files
if main["S007"].duplicated().any():
    raise ValueError("Duplicate S007 IDs found in the main dataset.")

if weights["S007"].duplicated().any():
    raise ValueError("Duplicate S007 IDs found in the weight audit file.")

# Ensure every main respondent has a weight
if len(main) != len(weights):
    raise ValueError(
        f"Row count mismatch: main={len(main):,}, weights={len(weights):,}"
    )

# Match weights using respondent ID
updated = main.merge(
    weights,
    on="S007",
    how="left",
    validate="one_to_one"
)

# Validate the merge
if updated["S018"].isna().any():
    missing = updated["S018"].isna().sum()
    raise ValueError(f"{missing:,} respondents have no S018 weight.")

if len(updated) != len(main):
    raise ValueError("The merge changed the number of rows.")

# Save as a new CSV
updated.to_csv(output_file, index=False)

print("\n--- S018 INTEGRATION RESULTS ---")
print(f"Original rows: {len(main):,}")
print(f"Updated rows: {len(updated):,}")
print(f"Original columns: {len(main.columns)}")
print(f"Updated columns: {len(updated.columns)}")
print(f"Missing S018 weights: {updated['S018'].isna().sum():,}")
print(f"Unique respondent IDs: {updated['S007'].nunique():,}")
print(f"New file saved to:\n{output_file}")
print("\nS018 has been successfully added.")
