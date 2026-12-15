
import pandas as pd

# --------------------------------------------------
# 1. Load analytical base
# --------------------------------------------------

INPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Analytical_Base.csv"
)

OUTPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Weighted_Profiles.csv"
)

df = pd.read_csv(INPUT_FILE)

VARIABLES = ["A001", "F135A", "X007", "X011"]
GROUPS = ["COUNTRY_ALPHA", "S002VS", "S021", "Generation"]

# --------------------------------------------------
# 2. Keep Wave 7 and qualifying four-generation samples
# --------------------------------------------------

df = df[df["S002VS"] == 7].copy()

sample_groups = (
    df.groupby(["COUNTRY_ALPHA", "S002VS", "S021", "Generation"])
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
    if generation not in sample_groups.columns:
        sample_groups[generation] = 0

qualifying_samples = sample_groups[
    (sample_groups[generations] >= 30).all(axis=1)
].index

df = df.set_index(GROUPS[:3]).loc[
    df.set_index(GROUPS[:3]).index.isin(qualifying_samples)
].reset_index()

# --------------------------------------------------
# 3. Calculate weighted profiles
# --------------------------------------------------

profiles = []

for keys, group in df.groupby(GROUPS):

    profile = dict(zip(GROUPS, keys))

    profile["respondent_count"] = len(group)
    profile["S018_weight_total"] = group["S018"].sum()

    for variable in VARIABLES:

        valid = group[group[variable].notna()].copy()

        profile[f"{variable}_valid_n"] = len(valid)

        if len(valid) == 0:
            profile[f"{variable}_missing_pct"] = 100.0
            continue

        profile[f"{variable}_missing_pct"] = (
            1 - len(valid) / len(group)
        ) * 100

        weighted_totals = (
            valid.groupby(variable)["S018"].sum()
        )

        weighted_proportions = (
            weighted_totals / weighted_totals.sum()
        )

        for category, proportion in weighted_proportions.items():
            profile[f"{variable}_p{int(category)}"] = proportion

    profiles.append(profile)

# --------------------------------------------------
# 4. Save results
# --------------------------------------------------

result = pd.DataFrame(profiles)

result = result.sort_values(GROUPS).reset_index(drop=True)

result.to_csv(OUTPUT_FILE, index=False)

# --------------------------------------------------
# 5. Basic validation
# --------------------------------------------------

print("WEIGHTED PROFILE SUMMARY")
print("------------------------------")
print(f"Profiles created: {len(result)}")
print(f"Countries: {result['COUNTRY_ALPHA'].nunique()}")
print(f"Survey samples: {result['S021'].nunique()}")
print(f"Generations: {result['Generation'].nunique()}")

print("\nWeighted proportion checks:")

for variable in VARIABLES:

    columns = [
        col for col in result.columns
        if col.startswith(f"{variable}_p")
    ]

    totals = result[columns].sum(axis=1, min_count=1)

    print(f"\n{variable}:")
    print(f"Mean profile proportion sum: {totals.mean():.4f}")
    print(f"Minimum: {totals.min():.4f}")
    print(f"Maximum: {totals.max():.4f}")

print(f"\nSaved to: {OUTPUT_FILE}")
