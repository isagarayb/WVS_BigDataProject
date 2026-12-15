import pandas as pd
from pathlib import Path

# Locate project folders
BASE_FOLDER = Path(__file__).resolve().parents[1]
SCRIPT_FOLDER = Path(__file__).resolve().parent

# Locate the original WVS dataset
file_path = (
    BASE_FOLDER
    / "data_original"
    / "WVS_Time_Series_1981-2022_csv_v5_0.csv"
)

# Store country-level totals across all chunks
country_results = {}

print("Starting country-level S018 audit...", flush=True)

# Read only the required columns
for chunk in pd.read_csv(
    file_path,
    usecols=["COUNTRY_ALPHA", "S018"],
    dtype=str,
    chunksize=100_000,
    encoding="utf-8-sig"
):

    chunk["S018"] = pd.to_numeric(
        chunk["S018"], errors="coerce"
    )

    summary = chunk.groupby("COUNTRY_ALPHA")["S018"].agg(
        records="count",
        weight_sum="sum",
        min_weight="min",
        max_weight="max"
    )

    for country, row in summary.iterrows():

        if country not in country_results:
            country_results[country] = {
                "records": 0,
                "weight_sum": 0,
                "min_weight": float("inf"),
                "max_weight": float("-inf")
            }

        country_results[country]["records"] += int(row["records"])
        country_results[country]["weight_sum"] += row["weight_sum"]

        country_results[country]["min_weight"] = min(
            country_results[country]["min_weight"],
            row["min_weight"]
        )

        country_results[country]["max_weight"] = max(
            country_results[country]["max_weight"],
            row["max_weight"]
        )

    print("Processed another 100,000-row chunk...", flush=True)

# Create final results
final = pd.DataFrame.from_dict(
    country_results, orient="index"
)

final.index.name = "COUNTRY_ALPHA"

final["mean_weight"] = (
    final["weight_sum"] / final["records"]
)

final = final.sort_values("records", ascending=False)

print("\n--- S018 BY COUNTRY ---")
print(final.round(4).to_string())

# Save results inside the dedicated folder
output_path = SCRIPT_FOLDER / "S018_country_audit.csv"
final.to_csv(output_path)

print(f"\nResults saved to: {output_path}")

