
import pandas as pd

INPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Within_Generation_Cluster_Assignments.csv"
)

df = pd.read_csv(INPUT_FILE)

VARIABLES = ["A001", "X007"]

for generation in [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z"
]:

    subset = df[df["Generation"] == generation].copy()

    print("\n" + "=" * 55)
    print(f"GENERATION: {generation}")
    print("=" * 55)

    print("\nCluster sizes:")
    print(
        subset["within_generation_cluster"]
        .value_counts()
        .sort_index()
    )

    print("\nCountries per cluster:")
    print(
        subset.groupby("within_generation_cluster")[
            "COUNTRY_ALPHA"
        ].nunique()
    )

    for variable in VARIABLES:

        columns = sorted(
            [
                col for col in subset.columns
                if col.startswith(f"{variable}_p")
            ],
            key=lambda col: int(col.split("_p")[1])
        )

        print(f"\n{variable} — mean proportions:")
        print(
            subset.groupby("within_generation_cluster")[columns]
            .mean()
            .round(3)
            .to_string()
        )

    print("\nCountries in each cluster:")

    for cluster, group in subset.groupby(
        "within_generation_cluster"
    ):
        countries = sorted(group["COUNTRY_ALPHA"].unique())

        print(f"Cluster {cluster}: {', '.join(countries)}")
