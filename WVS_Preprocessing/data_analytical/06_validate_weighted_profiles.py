
import pandas as pd
import numpy as np

INPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Analytical_Base.csv"
)

PROFILE_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Weighted_Profiles.csv"
)

df = pd.read_csv(INPUT_FILE)
profiles = pd.read_csv(PROFILE_FILE)

VARIABLES = ["A001", "F135A", "X007", "X011"]
GROUPS = ["COUNTRY_ALPHA", "S002VS", "S021", "Generation"]

# Only the Wave 7 respondents belonging to the 63 qualifying samples
df = df[df["S002VS"] == 7].copy()

sample_counts = (
    df.groupby(GROUPS[:3] + ["Generation"])
    .size()
    .unstack(fill_value=0)
)

generations = [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z"
]

for generation in generations:
    if generation not in sample_counts.columns:
        sample_counts[generation] = 0

qualifying_samples = sample_counts[
    (sample_counts[generations] >= 30).all(axis=1)
].index

df = df.set_index(GROUPS[:3]).loc[
    df.set_index(GROUPS[:3]).index.isin(qualifying_samples)
].reset_index()

# --------------------------------------------------
# 1. Profile size and weight diagnostics
# --------------------------------------------------

diagnostics = []

for keys, group in df.groupby(GROUPS):

    row = dict(zip(GROUPS, keys))
    row["respondent_count"] = len(group)

    for variable in VARIABLES:

        valid = group[group[variable].notna()].copy()
        weights = valid["S018"]

        row[f"{variable}_valid_n"] = len(valid)

        if len(valid) == 0:
            row[f"{variable}_effective_n"] = np.nan
        else:
            effective_n = (
                weights.sum() ** 2 / (weights.pow(2).sum())
            )
            row[f"{variable}_effective_n"] = effective_n

    diagnostics.append(row)

diagnostics = pd.DataFrame(diagnostics)

# --------------------------------------------------
# 2. Compare profile counts
# --------------------------------------------------

print("PROFILE VALIDATION")
print("------------------------------")
print(f"Profiles in output: {len(profiles)}")
print(f"Profiles in diagnostics: {len(diagnostics)}")
print(f"Minimum respondents per profile: {diagnostics['respondent_count'].min()}")
print(f"Maximum respondents per profile: {diagnostics['respondent_count'].max()}")

# --------------------------------------------------
# 3. Effective sample size summary
# --------------------------------------------------

print("\nEFFECTIVE SAMPLE SIZE (KISH)")
print("------------------------------")

for variable in VARIABLES:

    values = diagnostics[f"{variable}_effective_n"].dropna()

    print(f"\n{variable}:")
    print(f"Profiles with valid responses: {len(values)}")
    print(f"Mean effective sample size: {values.mean():.2f}")
    print(f"Minimum effective sample size: {values.min():.2f}")
    print(f"Median effective sample size: {values.median():.2f}")

# --------------------------------------------------
# 4. Identify profiles with low effective sample size
# --------------------------------------------------

print("\nPROFILES WITH EFFECTIVE SAMPLE SIZE BELOW 20")
print("------------------------------")

for variable in VARIABLES:

    low = diagnostics[
        diagnostics[f"{variable}_effective_n"] < 20
    ]

    print(f"\n{variable}: {len(low)} profiles")

    if not low.empty:
        print(
            low[
                GROUPS + [
                    "respondent_count",
                    f"{variable}_valid_n",
                    f"{variable}_effective_n"
                ]
            ].to_string(index=False)
        )

# --------------------------------------------------
# 5. Save diagnostics
# --------------------------------------------------

OUTPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "profile_reliability_diagnostics.csv"
)

diagnostics.to_csv(OUTPUT_FILE, index=False)

print(f"\nSaved diagnostics to: {OUTPUT_FILE}")
