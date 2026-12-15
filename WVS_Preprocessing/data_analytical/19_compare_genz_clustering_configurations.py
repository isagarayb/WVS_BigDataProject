
"""
Experiment 19: Controlled comparison of Gen Z clustering configurations.

Purpose:
Compare Ward and Average linkage using k=2 and k=3,
keeping the same 63 Gen Z country-generation profiles
and the same Hellinger-transformed core features.

Configurations:
1. Ward k=2
2. Ward k=3
3. Average k=2
4. Average k=3

Outputs:
1. WVS_GenZ_Clustering_Configuration_Results.csv
2. WVS_GenZ_Clustering_Configuration_ARI.csv
3. WVS_GenZ_Clustering_Configuration_Assignments.csv
"""

from pathlib import Path
from itertools import combinations

import numpy as np
import pandas as pd

from scipy.cluster.hierarchy import linkage, fcluster
from sklearn.metrics import silhouette_score, adjusted_rand_score


# --------------------------------------------------
# 1. DEFINE PROJECT PATHS
# --------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

INPUT_FILE = SCRIPT_DIR / "WVS_Clustering_Core.csv"

RESULTS_FILE = (
    SCRIPT_DIR / "WVS_GenZ_Clustering_Configuration_Results.csv"
)

ARI_FILE = (
    SCRIPT_DIR / "WVS_GenZ_Clustering_Configuration_ARI.csv"
)

ASSIGNMENTS_FILE = (
    SCRIPT_DIR / "WVS_GenZ_Clustering_Configuration_Assignments.csv"
)


# --------------------------------------------------
# 2. LOAD AND FILTER DATA
# --------------------------------------------------

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"Input dataset not found: {INPUT_FILE}")

df = pd.read_csv(INPUT_FILE)

subset = (
    df[df["Generation"] == "Gen Z"]
    .copy()
    .reset_index(drop=True)
)

if len(subset) != 63:
    raise ValueError(
        f"Expected 63 Gen Z profiles, found {len(subset)}."
    )

if subset["COUNTRY_ALPHA"].duplicated().any():
    raise ValueError("Duplicate country profiles detected.")

print("Gen Z profiles loaded:", len(subset))


# --------------------------------------------------
# 3. PREPARE FEATURES
# --------------------------------------------------

def prepare_features(data):

    blocks = []

    for variable in ["A001", "X007"]:

        columns = sorted(
            [
                col for col in data.columns
                if col.startswith(f"{variable}_p")
            ],
            key=lambda col: int(col.split("_p")[1])
        )

        proportions = data[columns].to_numpy(dtype=float)

        if not np.isfinite(proportions).all():
            raise ValueError(
                f"Invalid feature values found in {variable}."
            )

        if (proportions < 0).any():
            raise ValueError(
                f"Negative proportions found in {variable}."
            )

        if not np.allclose(proportions.sum(axis=1), 1.0):
            raise ValueError(
                f"Proportions do not sum to 1 for {variable}."
            )

        transformed = np.sqrt(proportions) / np.sqrt(2)

        blocks.append(transformed)

    return np.concatenate(blocks, axis=1)


X = prepare_features(subset)


# --------------------------------------------------
# 4. RUN FOUR CONFIGURATIONS
# --------------------------------------------------

configurations = [
    ("ward", 2),
    ("ward", 3),
    ("average", 2),
    ("average", 3)
]

results = []
assignments = {}

for method, k in configurations:

    Z = linkage(
        X,
        method=method,
        metric="euclidean"
    )

    labels = fcluster(
        Z,
        t=k,
        criterion="maxclust"
    )

    actual_clusters = len(np.unique(labels))

    if actual_clusters != k:
        raise ValueError(
            f"{method} k={k} produced {actual_clusters} clusters."
        )

    score = silhouette_score(X, labels)

    sizes = (
        pd.Series(labels)
        .value_counts()
        .sort_index()
    )

    config_name = f"{method}_k{k}"

    assignments[config_name] = labels

    results.append({
        "Configuration": config_name,
        "Method": method,
        "Requested_k": k,
        "Actual_clusters": actual_clusters,
        "Silhouette": score,
        "Smallest_cluster": sizes.min(),
        "Largest_cluster": sizes.max()
    })

    print(
        f"{config_name:12} | "
        f"Silhouette: {score:.4f} | "
        f"Sizes: {sizes.tolist()}"
    )


# --------------------------------------------------
# 5. BUILD ASSIGNMENT DATASET
# --------------------------------------------------

assignment_df = subset[
    ["COUNTRY_ALPHA", "S002VS", "S021", "Generation",
     "respondent_count"]
].copy()

for config_name, labels in assignments.items():

    assignment_df[f"{config_name}_Cluster"] = labels

assignment_df.to_csv(
    ASSIGNMENTS_FILE,
    index=False
)


# --------------------------------------------------
# 6. COMPARE ALL CONFIGURATIONS USING ARI
# --------------------------------------------------

ari_results = []

for config_a, config_b in combinations(assignments.keys(), 2):

    ari = adjusted_rand_score(
        assignments[config_a],
        assignments[config_b]
    )

    ari_results.append({
        "Configuration_A": config_a,
        "Configuration_B": config_b,
        "Adjusted_Rand_Index": ari
    })

ari_df = pd.DataFrame(ari_results)

ari_df.to_csv(ARI_FILE, index=False)


# --------------------------------------------------
# 7. SAVE EXPERIMENT RESULTS
# --------------------------------------------------

results_df = pd.DataFrame(results)

results_df = results_df.sort_values(
    "Silhouette",
    ascending=False
)

results_df.to_csv(RESULTS_FILE, index=False)


# --------------------------------------------------
# 8. DISPLAY RESULTS
# --------------------------------------------------

print("\n" + "=" * 60)
print("GEN Z CLUSTERING CONFIGURATION COMPARISON")
print("=" * 60)

print("\nSilhouette scores and cluster sizes:")
print(results_df.to_string(index=False))

print("\nPairwise Adjusted Rand Index:")
print(ari_df.to_string(index=False))

print("\nSUCCESS: All experiment outputs saved.")

print(RESULTS_FILE)
print(ARI_FILE)
print(ASSIGNMENTS_FILE)
