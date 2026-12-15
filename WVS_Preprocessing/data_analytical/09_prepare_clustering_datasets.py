
import pandas as pd

INPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Weighted_Profiles.csv"
)

profiles = pd.read_csv(INPUT_FILE)

GROUPS = [
    "COUNTRY_ALPHA",
    "S002VS",
    "S021",
    "Generation"
]

VARIABLES = ["A001", "F135A", "X007", "X011"]

# Identify all weighted response proportion columns
feature_columns = {
    variable: [
        col for col in profiles.columns
        if col.startswith(f"{variable}_p")
    ]
    for variable in VARIABLES
}

# Missing categories = 0, but unavailable questions stay missing
for variable in VARIABLES:
    available = profiles[f"{variable}_valid_n"] > 0

    profiles.loc[available, feature_columns[variable]] = (
        profiles.loc[available, feature_columns[variable]]
        .fillna(0)
    )

# --------------------------------------------------
# 1. Primary dataset: A001 + X007
# --------------------------------------------------

core_features = (
    feature_columns["A001"] +
    feature_columns["X007"]
)

core_dataset = profiles[
    GROUPS + ["respondent_count"] + core_features
].copy()

# --------------------------------------------------
# 2. Extended dataset: all four variables
# --------------------------------------------------

extended_features = [
    col
    for variable in VARIABLES
    for col in feature_columns[variable]
]

extended_dataset = profiles[
    GROUPS + ["respondent_count"] +
    extended_features
].copy()

# Keep profiles with all four variables available
extended_dataset = extended_dataset.dropna(
    subset=extended_features
)

# --------------------------------------------------
# 3. Save datasets
# --------------------------------------------------

core_dataset.to_csv(
    "WVS_Preprocessing/data_analytical/"
    "WVS_Clustering_Core.csv",
    index=False
)

extended_dataset.to_csv(
    "WVS_Preprocessing/data_analytical/"
    "WVS_Clustering_Extended.csv",
    index=False
)

# --------------------------------------------------
# 4. Validation
# --------------------------------------------------

print("CLUSTERING DATASET SUMMARY")
print("------------------------------")

print(
    f"Core dataset: {len(core_dataset)} profiles, "
    f"{len(core_features)} features"
)

print(
    f"Extended dataset: {len(extended_dataset)} profiles, "
    f"{len(extended_features)} features"
)

print(
    "\nCountries in core dataset:",
    core_dataset["COUNTRY_ALPHA"].nunique()
)

print(
    "Countries in extended dataset:",
    extended_dataset["COUNTRY_ALPHA"].nunique()
)

print("\nMissing feature values:")

print(
    "Core:",
    core_dataset[core_features].isna().sum().sum()
)

print(
    "Extended:",
    extended_dataset[extended_features].isna().sum().sum()
)

print("\nSaved both clustering datasets successfully.")
