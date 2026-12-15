
import pandas as pd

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

for name, path in FILES.items():

    df = pd.read_csv(path)

    print(f"\n{'=' * 45}")
    print(f"{name.upper()} DATASET")
    print("=" * 45)

    print(f"Rows: {len(df)}")

    for variable in VARIABLES:

        columns = [
            col for col in df.columns
            if col.startswith(f"{variable}_p")
        ]

        if not columns:
            continue

        print(f"\n{variable}: {len(columns)} response categories")
        print("Features:", columns)

        row_sums = df[columns].sum(axis=1)

        print(
            "Distribution sums:",
            f"min={row_sums.min():.4f},",
            f"max={row_sums.max():.4f}"
        )

        print(
            "Mean category proportions:",
            df[columns].mean().round(3).to_dict()
        )
