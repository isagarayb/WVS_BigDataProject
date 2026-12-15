
from pathlib import Path
import re

import numpy as np
import pandas as pd


# ------------------------------------------------------------
# PATHS
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

ASSIGNMENTS_FILE = BASE_DIR / "WVS_GenZ_Clustering_Configuration_Assignments.csv"
CORE_FILE = BASE_DIR / "WVS_Clustering_Core.csv"

OVERVIEW_OUTPUT = BASE_DIR / "WVS_GenZ_Cluster_Interpretation_Overview.csv"
DISTRIBUTIONS_OUTPUT = BASE_DIR / "WVS_GenZ_Cluster_Interpretation_Distributions.csv"
MEMBERSHIP_OUTPUT = BASE_DIR / "WVS_GenZ_Cluster_Interpretation_Memberships.csv"


# ------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------

assignments = pd.read_csv(ASSIGNMENTS_FILE)
profiles = pd.read_csv(CORE_FILE)

print("Assignments loaded:", assignments.shape)
print("Core profiles loaded:", profiles.shape)


# ------------------------------------------------------------
# VALIDATE AND MERGE
# ------------------------------------------------------------

if assignments["COUNTRY_ALPHA"].duplicated().any():
    raise ValueError("Duplicate countries found in the assignments file.")

if profiles.duplicated(["COUNTRY_ALPHA", "Generation"]).any():
    raise ValueError("Duplicate country-generation profiles found in core data.")

genz_profiles = profiles[profiles["Generation"] == "Gen Z"].copy()

data = assignments.merge(
    genz_profiles,
    on=["COUNTRY_ALPHA", "Generation"],
    how="left",
    suffixes=("", "_profile"),
    validate="one_to_one"
)

if len(data) != len(assignments):
    raise ValueError("The merge changed the number of assignment rows.")

if data["A001_p1"].isna().any():
    raise ValueError("Some Gen Z profiles could not be matched to the core dataset.")

print("Merged Gen Z profiles:", len(data))


# ------------------------------------------------------------
# IDENTIFY DISTRIBUTION FEATURES
# ------------------------------------------------------------

def category_sort(column):
    match = re.search(r"_p(\d+)$", column)
    return int(match.group(1)) if match else 999


variable_columns = {
    "A001": sorted(
        [c for c in profiles.columns if c.startswith("A001_p")],
        key=category_sort
    ),
    "X007": sorted(
        [c for c in profiles.columns if c.startswith("X007_p")],
        key=category_sort
    )
}

for variable, columns in variable_columns.items():
    if not columns:
        raise ValueError(f"No feature columns found for {variable}.")

    if not np.allclose(data[columns].sum(axis=1), 1.0, atol=1e-5):
        raise ValueError(f"{variable} distributions do not sum to 1.")

print("A001 features:", variable_columns["A001"])
print("X007 features:", variable_columns["X007"])


# ------------------------------------------------------------
# CONFIGURATIONS
# ------------------------------------------------------------

configurations = {
    "ward_k2": "ward_k2_Cluster",
    "ward_k3": "ward_k3_Cluster",
    "average_k2": "average_k2_Cluster",
    "average_k3": "average_k3_Cluster"
}


# ------------------------------------------------------------
# CLUSTER OVERVIEW AND DISTRIBUTIONS
# ------------------------------------------------------------

overview_rows = []
distribution_rows = []
membership_rows = []

for configuration, cluster_column in configurations.items():

    if cluster_column not in data.columns:
        raise ValueError(f"Missing assignment column: {cluster_column}")

    for cluster_id, group in data.groupby(cluster_column):

        countries = sorted(group["COUNTRY_ALPHA"].tolist())
        profile_count = len(group)
        respondent_total = group["respondent_count"].sum()

        overview_rows.append({
            "Configuration": configuration,
            "Cluster": int(cluster_id),
            "Profile_Count": profile_count,
            "Respondent_Count": int(respondent_total),
            "Mean_Respondents_Per_Profile": group["respondent_count"].mean(),
            "Countries": ", ".join(countries)
        })

        for _, row in group.iterrows():
            membership_rows.append({
                "Configuration": configuration,
                "Cluster": int(cluster_id),
                "COUNTRY_ALPHA": row["COUNTRY_ALPHA"],
                "respondent_count": int(row["respondent_count"])
            })

        # Calculate category distributions for each variable.
        for variable, columns in variable_columns.items():

            equal_country_means = group[columns].mean()

            respondent_weighted_means = np.average(
                group[columns].to_numpy(),
                axis=0,
                weights=group["respondent_count"].to_numpy()
            )

            for i, column in enumerate(columns):

                category = int(category_sort(column))

                distribution_rows.append({
                    "Configuration": configuration,
                    "Cluster": int(cluster_id),
                    "Variable": variable,
                    "Category": category,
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
print("GEN Z CLUSTER INTERPRETATION")
print("=" * 70)

print("\nCLUSTER OVERVIEW")
print(
    overview[
        [
            "Configuration",
            "Cluster",
            "Profile_Count",
            "Respondent_Count",
            "Mean_Respondents_Per_Profile"
        ]
    ].to_string(index=False)
)

print("\nCATEGORY DISTRIBUTIONS")
print(
    distributions.round(4).to_string(index=False)
)

print("\nSUCCESS: All interpretation outputs saved.")

print(OVERVIEW_OUTPUT)
print(DISTRIBUTIONS_OUTPUT)
print(MEMBERSHIP_OUTPUT)
