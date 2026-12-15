
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.cluster.hierarchy import linkage, fcluster
from sklearn.metrics import adjusted_rand_score, silhouette_score
from scipy.spatial.distance import pdist


# ------------------------------------------------------------
# PATHS AND SETTINGS
# ------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

INPUT_FILE = BASE_DIR / "WVS_Clustering_Core.csv"
EXISTING_FILE = BASE_DIR / "WVS_Within_Generation_Cluster_Assignments.csv"

RESULTS_OUTPUT = BASE_DIR / "WVS_Variable_Contribution_Results.csv"
ARI_OUTPUT = BASE_DIR / "WVS_Variable_Contribution_ARI.csv"
ASSIGNMENTS_OUTPUT = BASE_DIR / "WVS_Variable_Contribution_Assignments.csv"

GENERATIONS = ["Baby Boomers", "Gen X", "Millennials", "Gen Z"]

VARIABLES = {
    "A001": [f"A001_p{i}" for i in range(1, 5)],
    "X007": [f"X007_p{i}" for i in range(1, 7)]
}

# Existing combined solution uses two equally scaled variable blocks.
CONFIGURATIONS = ["A001_only", "X007_only", "Both_variables"]


# ------------------------------------------------------------
# LOAD DATA
# ------------------------------------------------------------

data = pd.read_csv(INPUT_FILE)
existing = pd.read_csv(EXISTING_FILE)

print("Core dataset:", data.shape)
print("Existing assignments:", existing.shape)


# ------------------------------------------------------------
# VALIDATE DATA
# ------------------------------------------------------------

if data.duplicated(["COUNTRY_ALPHA", "Generation"]).any():
    raise ValueError("Duplicate country-generation profiles found.")

if len(data) != 252:
    raise ValueError(f"Expected 252 profiles, found {len(data)}.")

for generation in GENERATIONS:
    count = (data["Generation"] == generation).sum()
    if count != 63:
        raise ValueError(f"{generation}: expected 63 profiles, found {count}.")

for variable, columns in VARIABLES.items():
    missing = [c for c in columns if c not in data.columns]
    if missing:
        raise ValueError(f"Missing {variable} columns: {missing}")

    if (data[columns] < 0).any().any():
        raise ValueError(f"Negative proportions found in {variable}.")

    if not np.allclose(data[columns].sum(axis=1), 1.0, atol=1e-5):
        raise ValueError(f"{variable} proportions do not sum to 1.")


# ------------------------------------------------------------
# PREPARE FEATURES
# ------------------------------------------------------------

def prepare_features(group, configuration):

    a001 = group[VARIABLES["A001"]].to_numpy(dtype=float)
    x007 = group[VARIABLES["X007"]].to_numpy(dtype=float)

    if configuration == "A001_only":
        return np.sqrt(a001)

    if configuration == "X007_only":
        return np.sqrt(x007)

    if configuration == "Both_variables":
        return np.hstack([
            np.sqrt(a001) / np.sqrt(2),
            np.sqrt(x007) / np.sqrt(2)
        ])

    raise ValueError(f"Unknown configuration: {configuration}")


# ------------------------------------------------------------
# RUN CLUSTERING FOR EACH GENERATION
# ------------------------------------------------------------

result_rows = []
assignment_rows = []

for generation in GENERATIONS:

    group = (
        data[data["Generation"] == generation]
        .sort_values("COUNTRY_ALPHA")
        .reset_index(drop=True)
    )

    if len(group) != 63:
        raise ValueError(f"Unexpected profile count for {generation}.")

    for configuration in CONFIGURATIONS:

        features = prepare_features(group, configuration)

        # Ward hierarchical clustering, Euclidean distance, k=2.
        tree = linkage(features, method="ward", metric="euclidean")
        labels = fcluster(tree, t=2, criterion="maxclust")

        actual_clusters = len(np.unique(labels))

        if actual_clusters != 2:
            raise ValueError(
                f"{generation} {configuration}: expected 2 clusters, "
                f"found {actual_clusters}."
            )

        silhouette = silhouette_score(
            features,
            labels,
            metric="euclidean"
        )

        sizes = sorted(pd.Series(labels).value_counts().tolist())

        result_rows.append({
            "Generation": generation,
            "Configuration": configuration,
            "Silhouette": silhouette,
            "Cluster_Count": actual_clusters,
            "Smallest_Cluster": sizes[0],
            "Largest_Cluster": sizes[-1]
        })

        for i, row in group.iterrows():
            assignment_rows.append({
                "COUNTRY_ALPHA": row["COUNTRY_ALPHA"],
                "Generation": generation,
                "Configuration": configuration,
                "Cluster": int(labels[i])
            })


# ------------------------------------------------------------
# COMPARE PARTITIONS USING ARI
# ------------------------------------------------------------

assignments = pd.DataFrame(assignment_rows)
ari_rows = []

for generation in GENERATIONS:

    generation_assignments = assignments[
        assignments["Generation"] == generation
    ]

    pivot = generation_assignments.pivot(
        index="COUNTRY_ALPHA",
        columns="Configuration",
        values="Cluster"
    )

    for i, config_a in enumerate(CONFIGURATIONS):
        for config_b in CONFIGURATIONS[i + 1:]:

            ari = adjusted_rand_score(
                pivot[config_a],
                pivot[config_b]
            )

            ari_rows.append({
                "Generation": generation,
                "Configuration_A": config_a,
                "Configuration_B": config_b,
                "Adjusted_Rand_Index": ari
            })


# ------------------------------------------------------------
# VALIDATE COMBINED RESULT AGAINST EXISTING ASSIGNMENTS
# ------------------------------------------------------------

combined = assignments[
    assignments["Configuration"] == "Both_variables"
].merge(
    existing[
        ["COUNTRY_ALPHA", "Generation", "within_generation_cluster"]
    ],
    on=["COUNTRY_ALPHA", "Generation"],
    how="inner",
    validate="one_to_one"
)

if len(combined) != 252:
    raise ValueError("Could not match all 252 existing assignments.")

validation_rows = []

for generation in GENERATIONS:

    subset = combined[combined["Generation"] == generation]

    ari = adjusted_rand_score(
        subset["Cluster"],
        subset["within_generation_cluster"]
    )

    validation_rows.append({
        "Generation": generation,
        "Comparison": "Recreated combined vs existing",
        "Adjusted_Rand_Index": ari
    })

ari_results = pd.DataFrame(ari_rows)
validation = pd.DataFrame(validation_rows)


# ------------------------------------------------------------
# SAVE RESULTS
# ------------------------------------------------------------

results = pd.DataFrame(result_rows)

results.to_csv(RESULTS_OUTPUT, index=False)
ari_results.to_csv(ARI_OUTPUT, index=False)
assignments.to_csv(ASSIGNMENTS_OUTPUT, index=False)

# Include validation results in the ARI output.
validation.to_csv(
    BASE_DIR / "WVS_Variable_Contribution_Validation.csv",
    index=False
)


# ------------------------------------------------------------
# DISPLAY RESULTS
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("VARIABLE CONTRIBUTION SENSITIVITY ANALYSIS")
print("=" * 70)

print("\nCLUSTERING RESULTS")
print(results.round(4).to_string(index=False))

print("\nPAIRWISE ARI COMPARISONS")
print(ari_results.round(4).to_string(index=False))

print("\nVALIDATION AGAINST EXISTING COMBINED CLUSTERS")
print(validation.round(4).to_string(index=False))

print("\nSUCCESS: All outputs saved.")
print(RESULTS_OUTPUT)
print(ARI_OUTPUT)
print(ASSIGNMENTS_OUTPUT)
