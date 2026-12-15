
import pandas as pd
import numpy as np

from scipy.cluster.hierarchy import linkage, fcluster
from sklearn.metrics import silhouette_score

FILES = {
    "Core": (
        "WVS_Preprocessing/data_analytical/"
        "WVS_Clustering_Core.csv"
    ),
    "Extended": (
        "WVS_Preprocessing/data_analytical/"
        "WVS_Clustering_Extended.csv"
    )
}

VARIABLES = ["A001", "F135A", "X007", "X011"]

results = []

def prepare_features(df, variables):

    blocks = []

    for variable in variables:

        columns = sorted(
            [
                col for col in df.columns
                if col.startswith(f"{variable}_p")
            ],
            key=lambda col: int(col.split("_p")[1])
        )

        proportions = df[columns].to_numpy(dtype=float)

        # Hellinger transformation
        transformed = np.sqrt(proportions)

        # Equal contribution from each survey variable
        transformed = transformed / np.sqrt(len(variables))

        blocks.append(transformed)

    return np.concatenate(blocks, axis=1)


for dataset_name, path in FILES.items():

    df = pd.read_csv(path)

    variables = (
        ["A001", "X007"]
        if dataset_name == "Core"
        else VARIABLES
    )

    X = prepare_features(df, variables)

    print(f"\n{'=' * 50}")
    print(f"{dataset_name.upper()} CLUSTERING")
    print("=" * 50)

    for method in ["ward", "average"]:

        Z = linkage(X, method=method, metric="euclidean")

        for k in range(2, 7):

            labels = fcluster(Z, t=k, criterion="maxclust")

            actual_clusters = len(np.unique(labels))

            if actual_clusters < 2:
                continue

            score = silhouette_score(X, labels)

            sizes = pd.Series(labels).value_counts().sort_index()

            results.append({
                "dataset": dataset_name,
                "method": method,
                "requested_k": k,
                "actual_clusters": actual_clusters,
                "silhouette": score,
                "smallest_cluster": sizes.min(),
                "largest_cluster": sizes.max()
            })

            print(
                f"{method:8} | k={k} | "
                f"clusters={actual_clusters} | "
                f"silhouette={score:.4f} | "
                f"sizes={sizes.tolist()}"
            )


results_df = pd.DataFrame(results)

OUTPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "clustering_experiment_results.csv"
)

results_df.to_csv(OUTPUT_FILE, index=False)

print("\nEXPERIMENT SUMMARY")
print("------------------------------")

print(
    results_df.sort_values(
        ["dataset", "silhouette"],
        ascending=[True, False]
    ).to_string(index=False)
)

print(f"\nSaved results to: {OUTPUT_FILE}")
