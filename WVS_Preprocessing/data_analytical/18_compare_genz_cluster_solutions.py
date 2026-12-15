
"""
Experiment 18: Compare Gen Z clustering solutions.

Purpose:
Compare the original Ward k=2 solution with the exploratory
Average linkage k=3 solution for Gen Z country profiles.

Outputs:
1. WVS_GenZ_Cluster_Comparison.csv
   Country-level comparison of cluster memberships.

2. WVS_GenZ_Cluster_Crosstab.csv
   Cross-tabulation of Ward and Average assignments.

3. WVS_GenZ_Cluster_Comparison_Summary.csv
   Summary statistics, including the Adjusted Rand Index.
"""

from pathlib import Path

import pandas as pd
from sklearn.metrics import adjusted_rand_score


# --------------------------------------------------
# 1. DEFINE PROJECT PATHS
# --------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

WARD_FILE = (
    SCRIPT_DIR / "WVS_Within_Generation_Cluster_Assignments.csv"
)

AVERAGE_FILE = (
    SCRIPT_DIR / "WVS_GenZ_Average_k3_Exploratory.csv"
)

COMPARISON_OUTPUT = (
    SCRIPT_DIR / "WVS_GenZ_Cluster_Comparison.csv"
)

CROSSTAB_OUTPUT = (
    SCRIPT_DIR / "WVS_GenZ_Cluster_Crosstab.csv"
)

SUMMARY_OUTPUT = (
    SCRIPT_DIR / "WVS_GenZ_Cluster_Comparison_Summary.csv"
)


# --------------------------------------------------
# 2. CHECK INPUT FILES
# --------------------------------------------------

for file in [WARD_FILE, AVERAGE_FILE]:
    if not file.exists():
        raise FileNotFoundError(f"Input file not found: {file}")


# --------------------------------------------------
# 3. LOAD CLUSTER ASSIGNMENTS
# --------------------------------------------------

ward_df = pd.read_csv(WARD_FILE)

average_df = pd.read_csv(AVERAGE_FILE)

ward_df = ward_df[
    ward_df["Generation"] == "Gen Z"
].copy()

required_ward_columns = [
    "COUNTRY_ALPHA",
    "within_generation_cluster"
]

required_average_columns = [
    "COUNTRY_ALPHA",
    "GenZ_Average_k3_Cluster"
]

for column in required_ward_columns:
    if column not in ward_df.columns:
        raise ValueError(f"Missing Ward column: {column}")

for column in required_average_columns:
    if column not in average_df.columns:
        raise ValueError(f"Missing Average column: {column}")


# --------------------------------------------------
# 4. VALIDATE COUNTRY IDENTIFIERS
# --------------------------------------------------

if ward_df["COUNTRY_ALPHA"].duplicated().any():
    raise ValueError("Duplicate countries in Ward assignments.")

if average_df["COUNTRY_ALPHA"].duplicated().any():
    raise ValueError("Duplicate countries in Average assignments.")

if len(ward_df) != len(average_df):
    raise ValueError("The two solutions contain different numbers of profiles.")

if set(ward_df["COUNTRY_ALPHA"]) != set(average_df["COUNTRY_ALPHA"]):
    raise ValueError("The two solutions do not contain the same countries.")


# --------------------------------------------------
# 5. MERGE THE TWO SOLUTIONS
# --------------------------------------------------

comparison = ward_df[
    ["COUNTRY_ALPHA", "within_generation_cluster"]
].merge(
    average_df[
        ["COUNTRY_ALPHA", "GenZ_Average_k3_Cluster"]
    ],
    on="COUNTRY_ALPHA",
    how="inner",
    validate="one_to_one"
)

comparison.rename(
    columns={
        "within_generation_cluster": "Ward_k2_Cluster"
    },
    inplace=True
)


# --------------------------------------------------
# 6. CALCULATE ADJUSTED RAND INDEX
# --------------------------------------------------

ari = adjusted_rand_score(
    comparison["Ward_k2_Cluster"],
    comparison["GenZ_Average_k3_Cluster"]
)


# --------------------------------------------------
# 7. GENERATE CROSS-TABULATION
# --------------------------------------------------

crosstab = pd.crosstab(
    comparison["Ward_k2_Cluster"],
    comparison["GenZ_Average_k3_Cluster"]
)

crosstab.index.name = "Ward_k2_Cluster"
crosstab.columns.name = "Average_k3_Cluster"


# --------------------------------------------------
# 8. CALCULATE CLUSTER SIZES
# --------------------------------------------------

ward_sizes = comparison[
    "Ward_k2_Cluster"
].value_counts().sort_index()

average_sizes = comparison[
    "GenZ_Average_k3_Cluster"
].value_counts().sort_index()


# --------------------------------------------------
# 9. SAVE OUTPUTS
# --------------------------------------------------

comparison.to_csv(COMPARISON_OUTPUT, index=False)

crosstab.to_csv(CROSSTAB_OUTPUT)

summary = pd.DataFrame([
    {
        "Comparison": "Gen Z Ward k=2 vs Average k=3",
        "Profiles": len(comparison),
        "Ward_clusters": len(ward_sizes),
        "Average_clusters": len(average_sizes),
        "Adjusted_Rand_Index": ari
    }
])

summary.to_csv(SUMMARY_OUTPUT, index=False)


# --------------------------------------------------
# 10. DISPLAY RESULTS
# --------------------------------------------------

print("\nGEN Z CLUSTER COMPARISON")
print("=" * 50)

print("Country profiles:", len(comparison))
print("Adjusted Rand Index:", round(ari, 4))

print("\nWard k=2 cluster sizes:")
print(ward_sizes.to_string())

print("\nAverage k=3 cluster sizes:")
print(average_sizes.to_string())

print("\nCross-tabulation:")
print(crosstab.to_string())

print("\nCOUNTRY MEMBERSHIP COMPARISON")
print("=" * 50)

print(comparison.sort_values(
    ["Ward_k2_Cluster", "GenZ_Average_k3_Cluster", "COUNTRY_ALPHA"]
).to_string(index=False))

print("\nSUCCESS: Comparison files saved.")
print(COMPARISON_OUTPUT)
print(CROSSTAB_OUTPUT)
print(SUMMARY_OUTPUT)
