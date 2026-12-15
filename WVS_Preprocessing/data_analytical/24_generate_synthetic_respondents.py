
from pathlib import Path
import numpy as np
import pandas as pd

# ---------------------------------------------------------
# 1. CONFIGURATION
# ---------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

BASE_FILE = BASE_DIR / "WVS_Analytical_Base.csv"
COVERAGE_FILE = (
    BASE_DIR / "WVS_Joint_Synthetic_Coverage_By_Profile.csv"
)

OUTPUT_SYNTHETIC = (
    BASE_DIR / "WVS_Synthetic_Respondents_Experimental.csv"
)

OUTPUT_DIAGNOSTICS = (
    BASE_DIR / "WVS_Synthetic_Validation_Diagnostics.csv"
)

PROFILE_KEYS = [
    "COUNTRY_ALPHA",
    "S002VS",
    "S021",
    "Generation"
]

VARIABLES = ["A001", "F135A", "X007", "X011"]
WEIGHT = "S018"

SYNTHETIC_PER_PROFILE = 1000
RANDOM_SEED = 42

rng = np.random.default_rng(RANDOM_SEED)


# ---------------------------------------------------------
# 2. LOAD DATA
# ---------------------------------------------------------

print("\nEXPERIMENT 24: SYNTHETIC RESPONDENT GENERATION")
print("=" * 65)

base = pd.read_csv(
    BASE_FILE,
    dtype={"S002VS": "string", "S021": "string"},
    low_memory=False
)

coverage = pd.read_csv(
    COVERAGE_FILE,
    dtype={"S002VS": "string", "S021": "string"},
    low_memory=False
)

for col in VARIABLES + [WEIGHT]:
    base[col] = pd.to_numeric(base[col], errors="coerce")

base[WEIGHT] = base[WEIGHT].where(
    np.isfinite(base[WEIGHT]) & (base[WEIGHT] > 0)
)

eligible = coverage[
    coverage["passes_project_screen"].astype(bool)
].copy()

if len(eligible) != 236:
    raise ValueError(
        f"Expected 236 eligible profiles, found {len(eligible)}. "
        "Check the Experiment 23 output before proceeding."
    )

print(f"Eligible profiles: {len(eligible)}")
print(f"Target synthetic records per profile: {SYNTHETIC_PER_PROFILE}")
print(
    "Target total synthetic records:",
    len(eligible) * SYNTHETIC_PER_PROFILE
)


# ---------------------------------------------------------
# 3. MATCH RESPONDENTS TO ELIGIBLE PROFILES
# ---------------------------------------------------------

base = base.dropna(subset=PROFILE_KEYS).copy()

eligible_keys = eligible[PROFILE_KEYS].drop_duplicates()

matched = base.merge(
    eligible_keys,
    on=PROFILE_KEYS,
    how="inner",
    validate="many_to_one"
)

print(f"Matched original respondents: {len(matched):,}")


# ---------------------------------------------------------
# 4. GENERATE SYNTHETIC RESPONDENTS
# ---------------------------------------------------------

synthetic_records = []
diagnostic_records = []

for profile_number, (_, profile) in enumerate(
    eligible.iterrows(), start=1
):

    key = {col: profile[col] for col in PROFILE_KEYS}

    group = matched.copy()

    for col, value in key.items():
        group = group[group[col] == value]

    # Only complete observations with valid positive weights.
    complete = group.dropna(
        subset=VARIABLES + [WEIGHT]
    ).copy()

    if len(complete) < 30:
        raise ValueError(
            f"Profile {key} has insufficient complete observations."
        )

    # Aggregate observed joint combinations.
    joint = (
        complete.groupby(VARIABLES, dropna=False)[WEIGHT]
        .sum()
        .reset_index(name="weight_total")
    )

    joint = joint[
        np.isfinite(joint["weight_total"])
        & (joint["weight_total"] > 0)
    ].copy()

    if joint.empty:
        raise ValueError(
            f"No valid weighted combinations for profile {key}."
        )

    probabilities = (
        joint["weight_total"].to_numpy(dtype=float)
        / joint["weight_total"].sum()
    )

    # Sample observed combinations with replacement.
    selected_indices = rng.choice(
        len(joint),
        size=SYNTHETIC_PER_PROFILE,
        replace=True,
        p=probabilities
    )

    generated = joint.iloc[selected_indices][VARIABLES].reset_index(
        drop=True
    )

    # Create synthetic records with no original respondent IDs.
    generated.insert(
        0,
        "synthetic_id",
        [
            f"SYN_{profile_number:03d}_{i:04d}"
            for i in range(1, SYNTHETIC_PER_PROFILE + 1)
        ]
    )

    for col, value in key.items():
        generated[col] = value

    generated["generation_method"] = (
        "Weighted empirical joint resampling"
    )

    generated["source_complete_n"] = len(complete)

    synthetic_records.append(generated)

    # -----------------------------------------------------
    # 5. VALIDATE MARGINAL DISTRIBUTIONS
    # -----------------------------------------------------

    for variable in VARIABLES:

        # Weighted observed proportions.
        observed_distribution = (
            complete.groupby(variable)[WEIGHT]
            .sum()
            / complete[WEIGHT].sum()
        )

        # Generated proportions.
        synthetic_distribution = (
            generated[variable].value_counts(normalize=True)
        )

        categories = sorted(
            set(observed_distribution.index)
            | set(synthetic_distribution.index)
        )

        for category in categories:

            observed_p = float(
                observed_distribution.get(category, 0)
            )

            synthetic_p = float(
                synthetic_distribution.get(category, 0)
            )

            diagnostic_records.append({
                **key,
                "variable": variable,
                "category": category,
                "observed_weighted_proportion": observed_p,
                "synthetic_proportion": synthetic_p,
                "absolute_difference": abs(
                    observed_p - synthetic_p
                ),
                "source_complete_n": len(complete),
                "synthetic_n": SYNTHETIC_PER_PROFILE
            })

    if profile_number % 25 == 0:
        print(
            f"Processed {profile_number}/{len(eligible)} profiles"
        )


# ---------------------------------------------------------
# 6. SAVE SYNTHETIC DATA AND DIAGNOSTICS
# ---------------------------------------------------------

synthetic_df = pd.concat(
    synthetic_records,
    ignore_index=True
)

diagnostics_df = pd.DataFrame(diagnostic_records)

synthetic_df.to_csv(
    OUTPUT_SYNTHETIC,
    index=False
)

diagnostics_df.to_csv(
    OUTPUT_DIAGNOSTICS,
    index=False
)


# ---------------------------------------------------------
# 7. FINAL VALIDATION
# ---------------------------------------------------------

print("\nGENERATION SUMMARY")
print("-" * 65)

print(f"Synthetic records generated: {len(synthetic_df):,}")
print(
    "Unique synthetic IDs:",
    synthetic_df["synthetic_id"].nunique()
)

print(
    "Profiles represented:",
    synthetic_df[PROFILE_KEYS].drop_duplicates().shape[0]
)

print(
    "Records per profile (minimum):",
    synthetic_df.groupby(PROFILE_KEYS).size().min()
)

print(
    "Records per profile (maximum):",
    synthetic_df.groupby(PROFILE_KEYS).size().max()
)

print("\nMARGINAL DISTRIBUTION VALIDATION")
print("-" * 65)

print(
    "Mean absolute difference:",
    round(diagnostics_df["absolute_difference"].mean(), 5)
)

print(
    "Maximum absolute difference:",
    round(diagnostics_df["absolute_difference"].max(), 5)
)

print(
    "90th percentile absolute difference:",
    round(
        diagnostics_df["absolute_difference"].quantile(0.90),
        5
    )
)

print("\nOUTPUT FILES")
print("-" * 65)
print(OUTPUT_SYNTHETIC.name)
print(OUTPUT_DIAGNOSTICS.name)

print("\nExperiment 24 completed successfully.")
