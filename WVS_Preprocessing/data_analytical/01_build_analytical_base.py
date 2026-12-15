
"""
Build the analytical base dataset for the WVS Big Data project.

Sources:
1. WVS_Main_Four_Generations_with_Weights.csv
2. WVS_Time_Series_1981-2022_csv_v5_0.csv

The script recovers S021 and S002VS from the original WVS dataset,
preserves S018 and the existing generation assignments, and creates
a separate analytical dataset without modifying the source files.
"""

from pathlib import Path
import pandas as pd


# --------------------------------------------------
# 1. DEFINE PROJECT PATHS
# --------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent

PROCESSED_DIR = PROJECT_DIR / "data_processed"
ORIGINAL_DIR = PROJECT_DIR / "data_original"

WEIGHTED_FILE = (
    PROCESSED_DIR / "WVS_Main_Four_Generations_with_Weights.csv"
)

ORIGINAL_FILE = (
    ORIGINAL_DIR / "WVS_Time_Series_1981-2022_csv_v5_0.csv"
)

OUTPUT_FILE = SCRIPT_DIR / "WVS_Analytical_Base.csv"


# --------------------------------------------------
# 2. DEFINE REQUIRED VARIABLES
# --------------------------------------------------

weighted_columns = [
    "COUNTRY_ALPHA",
    "S007",
    "S020",
    "A001",
    "F135A",
    "X002",
    "X003",
    "X007",
    "X011",
    "Generation",
    "S018"
]

original_columns = [
    "S007",
    "S002VS",
    "S021"
]


# --------------------------------------------------
# 3. CHECK THAT SOURCE FILES EXIST
# --------------------------------------------------

if not WEIGHTED_FILE.exists():
    raise FileNotFoundError(f"Weighted dataset not found: {WEIGHTED_FILE}")

if not ORIGINAL_FILE.exists():
    raise FileNotFoundError(f"Original WVS dataset not found: {ORIGINAL_FILE}")


# --------------------------------------------------
# 4. LOAD THE WEIGHTED DATASET
# --------------------------------------------------

print("Loading weighted main dataset...")

weighted_df = pd.read_csv(
    WEIGHTED_FILE,
    dtype={"S007": "string", "S020": "string"},
    low_memory=False
)

missing_columns = [
    col for col in weighted_columns
    if col not in weighted_df.columns
]

if missing_columns:
    raise ValueError(
        f"Missing columns in weighted dataset: {missing_columns}"
    )

weighted_df = weighted_df[weighted_columns].copy()

print(f"Weighted dataset loaded: {len(weighted_df):,} rows")


# --------------------------------------------------
# 5. LOAD IDENTIFIERS FROM ORIGINAL WVS DATA
# --------------------------------------------------

print("Loading survey identifiers from original WVS dataset...")

original_df = pd.read_csv(
    ORIGINAL_FILE,
    usecols=original_columns,
    dtype={"S007": "string"},
    low_memory=False
)

print(f"Original identifiers loaded: {len(original_df):,} rows")


# --------------------------------------------------
# 6. VALIDATE RESPONDENT IDENTIFIERS
# --------------------------------------------------

if weighted_df["S007"].isna().any():
    raise ValueError("Weighted dataset contains missing S007 identifiers.")

if original_df["S007"].isna().any():
    raise ValueError("Original dataset contains missing S007 identifiers.")

if weighted_df["S007"].duplicated().any():
    raise ValueError("Duplicate S007 identifiers in weighted dataset.")

if original_df["S007"].duplicated().any():
    raise ValueError(
        "Duplicate S007 identifiers in original WVS dataset. "
        "The merge cannot safely continue."
    )


# --------------------------------------------------
# 7. MERGE THE SURVEY IDENTIFIERS
# --------------------------------------------------

print("Matching respondents using S007...")

analytical_df = weighted_df.merge(
    original_df,
    on="S007",
    how="left",
    validate="one_to_one",
    indicator=True
)

unmatched = analytical_df["_merge"] != "both"

if unmatched.any():
    unmatched_count = unmatched.sum()
    raise ValueError(
        f"{unmatched_count:,} respondents could not be matched "
        "to the original WVS dataset."
    )

analytical_df.drop(columns=["_merge"], inplace=True)

print("All respondents matched successfully.")


# --------------------------------------------------
# 8. CHECK COUNTRY AND YEAR CONSISTENCY
# --------------------------------------------------

# S020 is already present in the weighted dataset.
# Check that the original identifiers have not changed
# the country/year information.

original_check = original_df.merge(
    weighted_df[["S007", "COUNTRY_ALPHA", "S020"]],
    on="S007",
    how="inner",
    validate="one_to_one"
)

# The original dataset contains COUNTRY_ALPHA and S020.
# Load these two fields separately for consistency checks.

original_country_year = pd.read_csv(
    ORIGINAL_FILE,
    usecols=["S007", "COUNTRY_ALPHA", "S020"],
    dtype={"S007": "string", "S020": "string"},
    low_memory=False
)

comparison = weighted_df[
    ["S007", "COUNTRY_ALPHA", "S020"]
].merge(
    original_country_year,
    on="S007",
    how="left",
    suffixes=("_weighted", "_original"),
    validate="one_to_one"
)

country_mismatch = (
    comparison["COUNTRY_ALPHA_weighted"]
    != comparison["COUNTRY_ALPHA_original"]
)

year_mismatch = (
    comparison["S020_weighted"]
    != comparison["S020_original"]
)

if country_mismatch.any() or year_mismatch.any():
    raise ValueError(
        "Country or survey-year inconsistencies found between datasets."
    )

print("Country and survey-year consistency confirmed.")


# --------------------------------------------------
# 9. ORGANIZE FINAL COLUMNS
# --------------------------------------------------

final_columns = [
    "S007",
    "COUNTRY_ALPHA",
    "S002VS",
    "S020",
    "S021",
    "Generation",
    "X002",
    "X003",
    "S018",
    "A001",
    "F135A",
    "X007",
    "X011"
]

analytical_df = analytical_df[final_columns].copy()


# --------------------------------------------------
# 10. FINAL VALIDATION
# --------------------------------------------------

print("\nFINAL VALIDATION")
print("------------------------------")

print(f"Rows: {len(analytical_df):,}")
print(f"Columns: {len(analytical_df.columns)}")
print(f"Unique respondents: {analytical_df['S007'].nunique():,}")

print("\nMissing values:")
print(analytical_df.isna().sum())

print("\nDistinct survey waves:")
print(analytical_df["S002VS"].nunique())

print("\nDistinct survey samples:")
print(analytical_df["S021"].nunique())

print("\nWeight summary:")
print(analytical_df["S018"].describe())

# Preserve all respondents, even if an analytical variable
# has a missing or special response code.

if len(analytical_df) != len(weighted_df):
    raise ValueError("Final row count differs from weighted source.")

if analytical_df["S007"].nunique() != len(weighted_df):
    raise ValueError("Final respondent IDs are not unique.")

if analytical_df["S018"].isna().any():
    raise ValueError("Missing S018 values detected.")

if analytical_df["S021"].isna().any():
    raise ValueError("Missing S021 values detected.")

if analytical_df["S002VS"].isna().any():
    raise ValueError("Missing S002VS values detected.")


# --------------------------------------------------
# 11. SAVE THE NEW DATASET
# --------------------------------------------------

analytical_df.to_csv(OUTPUT_FILE, index=False)

print("\nSUCCESS!")
print(f"Analytical dataset saved to:\n{OUTPUT_FILE}")
