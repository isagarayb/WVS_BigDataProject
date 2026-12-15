from pathlib import Path
import pandas as pd

# Locate the folders
base_folder = Path(__file__).resolve().parents[1]
script_folder = Path(__file__).resolve().parent

# Locate the original WVS dataset
raw_file = (
    base_folder
    / "data_original"
    / "WVS_Time_Series_1981-2022_csv_v5_0.csv"
)

# Locate the prepared dataset
prepared_file = (
    base_folder
    / "data_processed"
    / "WVS_Main_Four_Generations.csv"
)

# Save the audit inside the weight incorporation folder
output_file = script_folder / "S018_selected_weights_audit.csv"

# Check that both input files exist
if not raw_file.exists():
    raise FileNotFoundError(f"Raw WVS file not found: {raw_file}")

if not prepared_file.exists():
    raise FileNotFoundError(f"Prepared dataset not found: {prepared_file}")

print("Reading respondent IDs from the prepared dataset...")

prepared = pd.read_csv(
    prepared_file,
    usecols=["S007"],
    dtype={"S007": "string"}
)

selected_ids = set(prepared["S007"].dropna())

print(f"Prepared respondents: {len(selected_ids):,}")
print("Searching for these respondents in the original WVS dataset...")

# Read only the columns needed from the original file
matched_chunks = []

for chunk in pd.read_csv(
    raw_file,
    usecols=["S007", "COUNTRY_ALPHA", "S020", "S018"],
    dtype={"S007": "string", "COUNTRY_ALPHA": "string"},
    chunksize=50000,
    low_memory=False
):
    matched = chunk[chunk["S007"].isin(selected_ids)]

    if not matched.empty:
        matched_chunks.append(matched)

# Combine matching records
if not matched_chunks:
    raise ValueError("No matching respondent IDs were found.")

result = pd.concat(matched_chunks, ignore_index=True)

# Convert S018 to numeric for analysis
result["S018"] = pd.to_numeric(result["S018"], errors="coerce")

# Save the matched weights
result.to_csv(output_file, index=False)

# Print audit results
matched_ids = set(result["S007"].dropna())
unmatched_ids = selected_ids - matched_ids

print("\n--- S018 SELECTED DATASET AUDIT ---")
print(f"Prepared respondent IDs: {len(selected_ids):,}")
print(f"Matched respondent IDs: {len(matched_ids):,}")
print(f"Unmatched respondent IDs: {len(unmatched_ids):,}")
print(f"Matched records: {len(result):,}")

print("\nS018 values:")
print(f"Valid numeric weights: {result['S018'].notna().sum():,}")
print(f"Missing or non-numeric weights: {result['S018'].isna().sum():,}")

print("\nS018 descriptive statistics:")
print(result["S018"].describe())

print(f"\nAudit file saved to:\n{output_file}")
