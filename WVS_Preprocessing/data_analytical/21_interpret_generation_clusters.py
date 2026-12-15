
from pathlib import Path
import re

import numpy as np
import pandas as pd


# ------------------------------------------------------------
# PATHS
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = BASE_DIR / "WVS_Within_Generation_Cluster_Assignments.csv"

OVERVIEW_OUTPUT = BASE_DIR / "WVS_Generation_Cluster_Overview.csv"
DISTRIBUTIONS_OUTPUT = BASE_DIR / "WVS_Generation_Cluster_Distributions.csv"
MEMBERSHIP_OUTPUT = BASE_DIR / "WVS_Generation_Cluster_Memberships.csv"


# ------------------------------------------------------------
# LOAD AND VALIDATE
# ------------------------------------------------------------

data = pd.read_csv(INPUT_FILE)

expected_generations = [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z"
]

print("Dataset loaded:", data.shape)

if len(data) != 252:
    raise ValueError(f"Expected 252 profiles, found {len(data)}.")

if data.duplicated(["COUNTRY_ALPHA", "Generation"]).any():
    raise ValueError("Duplicate country-generation profiles found.")

generation_counts = data.groupby("Generation").size()

for generation in expected_generations:
    if generation not in generation_counts.index:
        raise ValueError(f"Missing generation: {generation}")

    if generation_counts[generation] != 63:
        raise ValueError(
            f"{generation} has {generation_counts[generation]} profiles, not 63."
        )

if data["respondent_count"].isna().any() or (data["respondent_count"] <= 0).any():
    raise ValueError("Invalid respondent counts found.")

cluster_column = "within_generation_cluster"

if data[cluster_column].isna().any():
    raise ValueError("Missing cluster assignments found.")


# ------------------------------------------------------------
# IDENTIFY VARIABLE DISTRIBUTIONS
# ------------------------------------------------------------

def category_sort(column):
    match = re.search(r"_p(\d+)$", column)
    return int(match.group(1)) if match else 999


variable_columns = {
    "A001": sorted(
        [c for c in data.columns if c.startswith("A001_p")],
        key=category_sort
    ),
    "X007": sorted(
        [c for c in data.columns if c.startswith("X007_p")],
        key=category_sort
    )
}

for variable, columns in variable_columns.items():

    if not columns:
        raise ValueError(f"No columns found for {variable}.")

    row_sums = data[columns].sum(axis=1)

    if not np.allclose(row_sums, 1.0, atol=1e-5):
        raise ValueError(
            f"Some {variable} distributions do not sum to 1."
        )

print("A001 categories:", variable_columns["A001"])
print("X007 categories:", variable_columns["X007"])


# ------------------------------------------------------------
# BUILD CLUSTER OVERVIEW, DISTRIBUTIONS AND MEMBERSHIPS
# ------------------------------------------------------------

overview_rows = []
distribution_rows = []
membership_rows = []

for generation in expected_generations:

    generation_data = data[data["Generation"] == generation]

    for cluster_id, group in generation_data.groupby(cluster_column):

        countries = sorted(group["COUNTRY_ALPHA"].tolist())

        profile_count = len(group)
        respondent_total = int(group["respondent_count"].sum())

        overview_rows.append({
            "Generation": generation,
            "Cluster": int(cluster_id),
            "Profile_Count": profile_count,
            "Respondent_Count": respondent_total,
            "Mean_Respondents_Per_Profile": group["respondent_count"].mean(),
            "Countries": ", ".join(countries)
        })

        for _, row in group.iterrows():
            membership_rows.append({
                "Generation": generation,
                "Cluster": int(cluster_id),
                "COUNTRY_ALPHA": row["COUNTRY_ALPHA"],
                "respondent_count": int(row["respondent_count"])
            })

        for variable, columns in variable_columns.items():

            equal_country_means = group[columns].mean()

            respondent_weighted_means = np.average(
                group[columns].to_numpy(),
                axis=0,
                weights=group["respondent_count"].to_numpy()
            )

            for i, column in enumerate(columns):

                distribution_rows.append({
                    "Generation": generation,
                    "Cluster": int(cluster_id),
                    "Variable": variable,
                    "Category": category_sort(column),
                    "Profile_Count": profile_count,
                    "Equal_Country_Mean": equal_country_means[column],
                    "Respondent_Weighted_Mean": respondent_weighted_means[i]
                })


# ------------------------------------------------------------
# SAVE OUTPUTS
# ------------------------------------------------------------

overview = pd.DataFrame(overview_rows)
distributions = pd.DataFrame(distribution_rows)
memberships = pd.DataFrame(membership_rows)

overview.to_csv(OVERVIEW_OUTPUT, index=False)
distributions.to_csv(DISTRIBUTIONS_OUTPUT, index=False)
memberships.to_csv(MEMBERSHIP_OUTPUT, index=False)


# ------------------------------------------------------------
# DISPLAY RESULTS
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("CROSS-GENERATION CLUSTER INTERPRETATION")
print("=" * 70)

print("\nCLUSTER OVERVIEW")

print(
    overview[
        [
            "Generation",
            "Cluster",
            "Profile_Count",
            "Respondent_Count",
            "Mean_Respondents_Per_Profile"
        ]
    ].round(2).to_string(index=False)
)

print("\nCATEGORY DISTRIBUTIONS")

print(
    distributions.round(4).to_string(index=False)
)

print("\nSUCCESS: All outputs saved.")

print(OVERVIEW_OUTPUT)
print(DISTRIBUTIONS_OUTPUT)
print(MEMBERSHIP_OUTPUT)
