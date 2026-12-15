
import pandas as pd
import numpy as np

from scipy.cluster.hierarchy import linkage, fcluster
from sklearn.metrics import adjusted_rand_score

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

GROUPS = [
    "COUNTRY_ALPHA",
    "S002VS",
    "S021",
    "Generation"
]

VARIABLES = {
    "Core": ["A001", "X007"],
    "Extended": ["A001", "F135A", "X007", "X011"]
}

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
        transformed = np.sqrt(proportions)
        transformed = transformed / np.sqrt(len(variables))
        blocks.append(transformed)

    return np.concatenate(blocks, axis=1)


clustered = {}

for name, path in FILES.items():

    df = pd.read_csv(path)
    X = prepare_features(df, VARIABLES[name])

    Z = linkage(X, method="ward", metric="euclidean")
    df["cluster"] = fcluster(
        Z, t=2, criterion="maxclust"
    )

    clustered[name] = df

    print(f"\n{'=' * 50}")
    print(f"{name.upper()} — TWO-CLUSTER SOLUTION")
    print("=" * 50)

    print("\nCluster sizes:")
    print(df["cluster"].value_counts().sort_index())

    print("\nCountries represented per cluster:")
    print(
        df.groupby("cluster")["COUNTRY_ALPHA"]
        .nunique()
    )

    print("\nGeneration composition:")
    print(
        pd.crosstab(
            df["cluster"],
            df["Generation"],
            normalize="index"
        ).round(3)
    )

    # Average weighted response distributions
    for variable in VARIABLES[name]:

        columns = sorted(
            [
                col for col in df.columns
                if col.startswith(f"{variable}_p")
            ],
            key=lambda col: int(col.split("_p")[1])
        )

        print(f"\n{variable} — mean proportions by cluster:")
        print(
            df.groupby("cluster")[columns]
            .mean()
            .round(3)
            .to_string()
        )

    output = (
        "WVS_Preprocessing/data_analytical/"
        f"WVS_{name}_Cluster_Assignments.csv"
    )

    df.to_csv(output, index=False)
    print(f"\nSaved: {output}")


# Compare core and extended cluster assignments
core = clustered["Core"]
extended = clustered["Extended"]

common = core.merge(
    extended,
    on=GROUPS,
    suffixes=("_core", "_extended")
)

ari = adjusted_rand_score(
    common["cluster_core"],
    common["cluster_extended"]
)

print("\n" + "=" * 50)
print("CORE VS EXTENDED CLUSTER COMPARISON")
print("=" * 50)

print(f"Common profiles: {len(common)}")
print(f"Adjusted Rand Index: {ari:.4f}")

print("\nCross-tabulation:")
print(
    pd.crosstab(
        common["cluster_core"],
        common["cluster_extended"]
    )
)

print("\nInterpretation note:")
print(
    "Cluster numbers are arbitrary labels. "
    "Compare their response distributions, not their numbers."
)
