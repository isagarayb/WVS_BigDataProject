
import pandas as pd
import numpy as np

from scipy.cluster.hierarchy import linkage, fcluster
from sklearn.metrics import silhouette_score

INPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Clustering_Core.csv"
)

OUTPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Within_Generation_Results.csv"
)

df = pd.read_csv(INPUT_FILE)

GENERATIONS = [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z"
]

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

        transformed = np.sqrt(proportions)
        transformed = transformed / np.sqrt(2)

        blocks.append(transformed)

    return np.concatenate(blocks, axis=1)


results = []
assignments = []

for generation in GENERATIONS:

    subset = (
        df[df["Generation"] == generation]
        .copy()
        .reset_index(drop=True)
    )

    X = prepare_features(subset)

    print(f"\n{'=' * 50}")
    print(f"GENERATION: {generation}")
    print("=" * 50)

    print(f"Country profiles: {len(subset)}")

    for method in ["ward", "average"]:

        Z = linkage(X, method=method, metric="euclidean")

        for k in range(2, 6):

            labels = fcluster(
                Z,
                t=k,
                criterion="maxclust"
            )

            actual_clusters = len(np.unique(labels))

            if actual_clusters < 2:
                continue

            score = silhouette_score(X, labels)

            sizes = (
                pd.Series(labels)
                .value_counts()
                .sort_index()
            )

            results.append({
                "Generation": generation,
                "Method": method,
                "Requested_k": k,
                "Actual_clusters": actual_clusters,
                "Silhouette": score,
                "Smallest_cluster": sizes.min(),
                "Largest_cluster": sizes.max()
            })

            print(
                f"{method:8} | k={k} | "
                f"silhouette={score:.4f} | "
                f"sizes={sizes.tolist()}"
            )

    # Save Ward assignments for k=2 as an initial comparison
    Z = linkage(X, method="ward", metric="euclidean")

    subset["within_generation_cluster"] = fcluster(
        Z,
        t=2,
        criterion="maxclust"
    )

    assignments.append(subset)

# --------------------------------------------------
# Save results
# --------------------------------------------------

results_df = pd.DataFrame(results)

results_df.to_csv(OUTPUT_FILE, index=False)

assignment_df = pd.concat(
    assignments,
    ignore_index=True
)

assignment_df.to_csv(
    "WVS_Preprocessing/data_analytical/"
    "WVS_Within_Generation_Cluster_Assignments.csv",
    index=False
)

print("\n" + "=" * 50)
print("EXPERIMENT SUMMARY")
print("=" * 50)

print(
    results_df.sort_values(
        ["Generation", "Silhouette"],
        ascending=[True, False]
    ).to_string(index=False)
)

print("\nSaved experiment results:", OUTPUT_FILE)
print("Saved initial assignments: WVS_Within_Generation_Cluster_Assignments.csv")
