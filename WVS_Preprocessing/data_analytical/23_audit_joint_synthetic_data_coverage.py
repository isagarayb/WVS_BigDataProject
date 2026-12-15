
from pathlib import Path
import numpy as np
import pandas as pd

# ---------------------------------------------------------
# 1. PATHS AND CONFIGURATION
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

BASE_FILE = BASE_DIR / "WVS_Analytical_Base.csv"
PROFILES_FILE = BASE_DIR / "WVS_Weighted_Profiles.csv"

OUTPUT_PROFILE = (
    BASE_DIR / "WVS_Joint_Synthetic_Coverage_By_Profile.csv"
)
OUTPUT_SUMMARY = (
    BASE_DIR / "WVS_Joint_Synthetic_Coverage_Summary.csv"
)

PROFILE_KEYS = [
    "COUNTRY_ALPHA",
    "S002VS",
    "S021",
    "Generation"
]

VARIABLES = ["A001", "F135A", "X007", "X011"]
WEIGHT = "S018"

MIN_COMPLETE_CASES = 30
MIN_KISH_ESS = 30


# ---------------------------------------------------------
# 2. LOAD DATA
# ---------------------------------------------------------

print("\nEXPERIMENT 23: JOINT SYNTHETIC DATA COVERAGE")
print("=" * 65)

base = pd.read_csv(
    BASE_FILE,
    dtype={"S002VS": "string", "S021": "string"},
    low_memory=False
)

profiles = pd.read_csv(
    PROFILES_FILE,
    dtype={"S002VS": "string", "S021": "string"},
    low_memory=False
)

required_base = PROFILE_KEYS + ["S007", WEIGHT] + VARIABLES

missing_base = [
    col for col in required_base if col not in base.columns
]

missing_profiles = [
    col for col in PROFILE_KEYS + ["respondent_count"]
    if col not in profiles.columns
]

if missing_base:
    raise ValueError(f"Missing analytical base columns: {missing_base}")

if missing_profiles:
    raise ValueError(f"Missing weighted profile columns: {missing_profiles}")

for col in VARIABLES + [WEIGHT]:
    base[col] = pd.to_numeric(base[col], errors="coerce")

base[WEIGHT] = base[WEIGHT].where(
    np.isfinite(base[WEIGHT]) & (base[WEIGHT] > 0)
)

# Remove incomplete profile identifiers.
base = base.dropna(subset=PROFILE_KEYS).copy()
profiles = profiles.dropna(subset=PROFILE_KEYS).copy()

# Ensure the weighted profile table has unique profile keys.
if profiles.duplicated(PROFILE_KEYS).any():
    raise ValueError(
        "Weighted profile table contains duplicate profile identifiers."
    )

print(f"Analytical base respondents: {len(base):,}")
print(f"Weighted profiles to audit: {len(profiles)}")


# ---------------------------------------------------------
# 3. MATCH ONLY THE ESTABLISHED 252 PROFILES
# ---------------------------------------------------------

profile_keys = profiles[PROFILE_KEYS].copy()

matched = base.merge(
    profile_keys,
    on=PROFILE_KEYS,
    how="inner",
    validate="many_to_one"
)

matched_profiles = matched[PROFILE_KEYS].drop_duplicates()

unmatched_profiles = profiles.merge(
    matched_profiles,
    on=PROFILE_KEYS,
    how="left",
    indicator=True
)

unmatched_profiles = unmatched_profiles[
    unmatched_profiles["_merge"] == "left_only"
]

if len(unmatched_profiles) > 0:
    raise ValueError(
        f"{len(unmatched_profiles)} weighted profiles "
        "could not be matched to the analytical base. "
        "Check the profile identifiers before proceeding."
    )

print(f"Matched respondents: {len(matched):,}")
print(f"Matched profiles: {len(matched_profiles)}")


# ---------------------------------------------------------
# 4. AUDIT EACH PROFILE
# ---------------------------------------------------------

results = []

for _, profile in profiles.iterrows():

    key_values = {
        key: profile[key] for key in PROFILE_KEYS
    }

    group = matched.copy()

    for key, value in key_values.items():
        group = group[group[key] == value]

    n_profile = len(group)

    valid_counts = {
        f"n_valid_{var}": int(group[var].notna().sum())
        for var in VARIABLES
    }

    complete_mask = group[VARIABLES].notna().all(axis=1)
    complete = group.loc[complete_mask]

    n_complete = len(complete)

    valid_weights = complete[WEIGHT].dropna()

    if len(valid_weights) > 0:
        sum_weights = valid_weights.sum()
        sum_squared_weights = (valid_weights ** 2).sum()

        kish_ess = (
            sum_weights ** 2 / sum_squared_weights
            if sum_squared_weights > 0 else 0
        )
    else:
        sum_weights = 0
        kish_ess = 0

    complete_share = (
        n_complete / n_profile if n_profile else 0
    )

    passes_screen = (
        n_complete >= MIN_COMPLETE_CASES
        and kish_ess >= MIN_KISH_ESS
    )

    results.append({
        **key_values,
        "n_profile": n_profile,
        "original_profile_count": profile["respondent_count"],
        "respondent_count_matches": (
            n_profile == profile["respondent_count"]
        ),
        **valid_counts,
        "n_complete_4vars": n_complete,
        "complete_case_share": complete_share,
        "weight_sum_complete": sum_weights,
        "kish_ess_complete": kish_ess,
        "passes_project_screen": passes_screen
    })


profile_results = pd.DataFrame(results)

profile_results = profile_results.sort_values(
    ["COUNTRY_ALPHA", "S002VS", "S021", "Generation"]
).reset_index(drop=True)

profile_results.to_csv(OUTPUT_PROFILE, index=False)


# ---------------------------------------------------------
# 5. SUMMARY BY GENERATION AND OVERALL
# ---------------------------------------------------------

summary_rows = []

groups = [("OVERALL", matched)]

groups.extend(
    list(matched.groupby("Generation"))
)

for group_name, group in groups:

    complete = group.loc[
        group[VARIABLES].notna().all(axis=1)
    ]

    weights = complete[WEIGHT].dropna()

    if len(weights) > 0 and (weights ** 2).sum() > 0:
        kish_ess = weights.sum() ** 2 / (weights ** 2).sum()
    else:
        kish_ess = 0

    summary_rows.append({
        "group": group_name,
        "respondents": len(group),
        "complete_cases": len(complete),
        "complete_case_share": (
            len(complete) / len(group) if len(group) else 0
        ),
        "kish_ess_complete": kish_ess
    })

summary_results = pd.DataFrame(summary_rows)
summary_results.to_csv(OUTPUT_SUMMARY, index=False)


# ---------------------------------------------------------
# 6. VALIDATION AND CONSOLE REPORT
# ---------------------------------------------------------

print("\nPROFILE MATCH VALIDATION")
print("-" * 65)

print(
    "Profiles matching original respondent counts:",
    int(profile_results["respondent_count_matches"].sum()),
    "/",
    len(profile_results)
)

print(
    "Profiles with respondent-count mismatches:",
    int((~profile_results["respondent_count_matches"]).sum())
)

print("\nOVERALL AND GENERATION COVERAGE")
print("-" * 65)

print(
    summary_results.to_string(
        index=False,
        formatters={
            "complete_case_share": "{:.2%}".format,
            "kish_ess_complete": "{:.1f}".format
        }
    )
)

print("\nPROFILE COVERAGE")
print("-" * 65)

print(f"Profiles assessed: {len(profile_results)}")

print(
    "Profiles passing project screening:",
    int(profile_results["passes_project_screen"].sum())
)

print(
    "Profiles with zero complete cases:",
    int((profile_results["n_complete_4vars"] == 0).sum())
)

print(
    "Profiles with fewer than 30 complete cases:",
    int((profile_results["n_complete_4vars"] < MIN_COMPLETE_CASES).sum())
)

print(
    "Minimum complete cases:",
    int(profile_results["n_complete_4vars"].min())
)

print(
    "Median complete cases:",
    float(profile_results["n_complete_4vars"].median())
)

print(
    "Maximum complete cases:",
    int(profile_results["n_complete_4vars"].max())
)

print("\nLOWEST-COVERAGE PROFILES")
print("-" * 65)

print(
    profile_results[
        [
            "COUNTRY_ALPHA",
            "Generation",
            "n_profile",
            "n_complete_4vars",
            "complete_case_share",
            "kish_ess_complete",
            "passes_project_screen"
        ]
    ]
    .sort_values("n_complete_4vars")
    .head(15)
    .to_string(index=False)
)

print("\nOUTPUT FILES")
print("-" * 65)
print(OUTPUT_PROFILE.name)
print(OUTPUT_SUMMARY.name)

print("\nExperiment 23 completed successfully.")
