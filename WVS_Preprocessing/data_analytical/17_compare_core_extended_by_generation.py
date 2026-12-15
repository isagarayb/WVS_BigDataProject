
import pandas as pd

from scipy.cluster.hierarchy import linkage, fcluster
from sklearn.metrics import adjusted_rand_score, silhouette_score

CORE_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Clustering_Core.csv"
)

EXTENDED_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Clustering_Extended.csv"
)

GENERATIONS = [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z"
]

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

        transformed = (
            proportions ** 0.5
        ) / (len(variables) ** 0.5)

        blocks.append(transformed)

    import numpy as np
    return np.concatenate(blocks, axis=1)


core = pd.read_csv(CORE_FILE)
extended = pd.read_csv(EXTENDED_FILE)

results = []

for generation in GENERATIONS:

    core_gen = core[
        core["Generation"] == generation
    ].copy()

    extended_gen = extended[
        extended["Generation"] == generation
    ].copy()

    # Restrict both datasets to identical country samples
    common_countries = sorted(
        set(core_gen["COUNTRY_ALPHA"])
        & set(extended_gen["COUNTRY_ALPHA"])
    )

    core_gen = (
        core_gen[
            core_gen["COUNTRY_ALPHA"].isin(common_countries)
        ]
        .sort_values("COUNTRY_ALPHA")
        .reset_index(drop=True)
    )

    extended_gen = (
        extended_gen[
            extended_gen["COUNTRY_ALPHA"].isin(common_countries)
        ]
        .sort_values("COUNTRY_ALPHA")
        .reset_index(drop=True)
    )

    core_X = prepare_features(
        core_gen, ["A001", "X007"]
    )

    extended_X = prepare_features(
        extended_gen, ["A001", "F135A", "X007", "X011"]
    )

    core_Z = linkage(
        core_X, method="ward", metric="euclidean"
    )

    extended_Z = linkage(
        extended_X, method="ward", metric="euclidean"
    )

    core_labels = fcluster(
        core_Z, t=2, criterion="maxclust"
    )

    extended_labels = fcluster(
        extended_Z, t=2, criterion="maxclust"
    )

    ari = adjusted_rand_score(
        core_labels, extended_labels
    )

    core_silhouette = silhouette_score(
        core_X, core_labels
    )

    extended_silhouette = silhouette_score(
        extended_X, extended_labels
    )

    results.append({
        "Generation": generation,
        "Common_countries": len(common_countries),
        "Core_silhouette": core_silhouette,
        "Extended_silhouette": extended_silhouette,
        "Core_Extended_ARI": ari
    })

    print(f"\n{generation}")
    print(f"Common countries: {len(common_countries)}")
    print(f"Core silhouette: {core_silhouette:.4f}")
    print(f"Extended silhouette: {extended_silhouette:.4f}")
    print(f"Core vs Extended ARI: {ari:.4f}")

results_df = pd.DataFrame(results)

OUTPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "core_extended_generation_comparison.csv"
)

results_df.to_csv(OUTPUT_FILE, index=False)

print("\n" + "=" * 50)
print("FINAL COMPARISON")
print("=" * 50)
print(results_df.to_string(index=False))

print(f"\nSaved to: {OUTPUT_FILE}")
