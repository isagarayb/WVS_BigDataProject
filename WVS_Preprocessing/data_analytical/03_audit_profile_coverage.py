
from pathlib import Path
import pandas as pd

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

INPUT_FILE = SCRIPT_DIR / "WVS_Analytical_Base.csv"

OUTPUT_FILE = SCRIPT_DIR / "profile_variable_coverage.csv"

# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

df = pd.read_csv(INPUT_FILE, low_memory=False)

variables = ["A001", "F135A", "X007", "X011"]

# --------------------------------------------------
# 3. FILTER WAVE 7
# --------------------------------------------------

df["S002VS"] = pd.to_numeric(df["S002VS"], errors="coerce")

wave7 = df[df["S002VS"] == 7].copy()

print(f"Wave 7 respondents: {len(wave7):,}")

# --------------------------------------------------
# 4. GROUP BY COUNTRY, SAMPLE AND GENERATION
# --------------------------------------------------

group_columns = [
    "COUNTRY_ALPHA",
    "S002VS",
    "S021",
    "Generation"
]

results = []

for keys, group in wave7.groupby(group_columns, dropna=False):

    country, wave, sample, generation = keys

    row = {
        "COUNTRY_ALPHA": country,
        "S002VS": wave,
        "S021": sample,
        "Generation": generation,
        "respondent_count": len(group)
    }

    for variable in variables:

        valid_count = group[variable].notna().sum()

        row[f"{variable}_valid"] = valid_count

        row[f"{variable}_missing_pct"] = round(
            (1 - valid_count / len(group)) * 100, 2
        )

    results.append(row)

coverage = pd.DataFrame(results)

# --------------------------------------------------
# 5. IDENTIFY COUNTRY-WAVE SAMPLES WITH ALL GENERATIONS
# --------------------------------------------------

generation_counts = (
    wave7.groupby(["COUNTRY_ALPHA", "S002VS", "S021", "Generation"])
    .size()
    .reset_index(name="respondent_count")
)

qualifying_samples = (
    generation_counts[
        generation_counts["respondent_count"] >= 30
    ]
    .groupby(["COUNTRY_ALPHA", "S002VS", "S021"])
    ["Generation"]
    .nunique()
)

qualifying_samples = qualifying_samples[
    qualifying_samples == 4
]

qualifying_keys = qualifying_samples.index.to_frame(
    index=False
)

coverage["qualifying_four_generation_sample"] = coverage.apply(
    lambda row: (
        row["COUNTRY_ALPHA"],
        row["S002VS"],
        row["S021"]
    ) in set(map(tuple, qualifying_keys.values)),
    axis=1
)

# --------------------------------------------------
# 6. SAVE RESULTS
# --------------------------------------------------

coverage.to_csv(OUTPUT_FILE, index=False)

print("\nPROFILE COVERAGE SUMMARY")
print("------------------------------")

print(
    coverage[
        coverage["qualifying_four_generation_sample"]
    ][
        ["A001_valid", "F135A_valid", "X007_valid", "X011_valid"]
    ].sum()
)

print("\nQualifying country-wave samples:")
print(len(qualifying_keys))

print("\nQualifying country-generation profiles:")
print(
    coverage["qualifying_four_generation_sample"].sum()
)

print("\nF135A coverage in qualifying profiles:")
print(
    coverage.loc[
        coverage["qualifying_four_generation_sample"],
        "F135A_missing_pct"
    ].describe()
)

print(f"\nSaved to: {OUTPUT_FILE}")


# --------------------------------------------------
# 7. IDENTIFY PROFILES WITH LOW F135A COVERAGE
# --------------------------------------------------

qualifying_profiles = coverage[
    coverage["qualifying_four_generation_sample"]
].copy()

print("\nPROFILES WITH ZERO VALID F135A RESPONSES")
print("----------------------------------------")

zero_f135a = qualifying_profiles[
    qualifying_profiles["F135A_valid"] == 0
]

print(zero_f135a[
    ["COUNTRY_ALPHA", "S021", "Generation",
     "respondent_count", "F135A_valid"]
].to_string(index=False))

print(f"\nProfiles with zero F135A responses: {len(zero_f135a)}")

print("\nPROFILES WITH MORE THAN 20% F135A MISSING")
print("----------------------------------------")

poor_f135a = qualifying_profiles[
    qualifying_profiles["F135A_missing_pct"] > 20
].sort_values("F135A_missing_pct", ascending=False)

print(poor_f135a[
    ["COUNTRY_ALPHA", "S021", "Generation",
     "respondent_count", "F135A_valid", "F135A_missing_pct"]
].to_string(index=False))

print(f"\nProfiles above 20% missing: {len(poor_f135a)}")
