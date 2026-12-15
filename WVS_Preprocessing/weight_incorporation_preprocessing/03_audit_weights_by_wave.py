import pandas as pd
from pathlib import Path

# Define folder locations
BASE_FOLDER = Path(__file__).resolve().parents[1]
SCRIPT_FOLDER = Path(__file__).resolve().parent

# Locate the original WVS dataset
file_path = (
    BASE_FOLDER
    / "data_original"
    / "WVS_Time_Series_1981-2022_csv_v5_0.csv"
)

results = []

print("Starting country-wave weight audit...", flush=True)

for chunk in pd.read_csv(
    file_path,
    usecols=["COUNTRY_ALPHA", "S020", "S018"],
    dtype=str,
    chunksize=100_000,
    encoding="utf-8-sig"
):

    chunk["S018"] = pd.to_numeric(chunk["S018"], errors="coerce")
    chunk["S020"] = pd.to_numeric(chunk["S020"], errors="coerce")

    summary = (
        chunk.dropna(subset=["COUNTRY_ALPHA", "S020", "S018"])
        .groupby(["COUNTRY_ALPHA", "S020"])
        .agg(
            records=("S018", "count"),
            weight_sum=("S018", "sum"),
            mean_weight=("S018", "mean"),
            min_weight=("S018", "min"),
            max_weight=("S018", "max")
        )
        .reset_index()
    )

    results.append(summary)

    print("Processed another chunk...", flush=True)

# Combine summaries from all chunks correctly
all_results = pd.concat(results)

final = (
    all_results.groupby(["COUNTRY_ALPHA", "S020"])
    .agg(
        records=("records", "sum"),
        weight_sum=("weight_sum", "sum"),
        min_weight=("min_weight", "min"),
        max_weight=("max_weight", "max")
    )
    .reset_index()
)

final["mean_weight"] = final["weight_sum"] / final["records"]

final = final.sort_values(["COUNTRY_ALPHA", "S020"])

# Save results inside the weight incorporation folder
output_path = SCRIPT_FOLDER / "S018_country_wave_audit.csv"
final.to_csv(output_path, index=False)

print("\n--- COUNTRY AND SURVEY YEAR WEIGHT AUDIT ---")
print("Total country-wave combinations:", len(final))
print(final.head(30).round(4).to_string(index=False))

print("\nFull results saved to:", output_path)

