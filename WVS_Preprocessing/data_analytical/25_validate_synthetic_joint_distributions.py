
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
SYNTHETIC_FILE = (
    BASE_DIR / "WVS_Synthetic_Respondents_Experimental.csv"
)

OUTPUT_PROFILE = (
    BASE_DIR / "WVS_Synthetic_Joint_Validation_By_Profile.csv"
)
OUTPUT_SUMMARY = (
    BASE_DIR / "WVS_Synthetic_Joint_Validation_Summary.csv"
)

PROFILE_KEYS = [
    "COUNTRY_ALPHA",
    "S002VS",
    "S021",
    "Generation"
]

VARIABLES = ["A001", "F135A", "X007", "X011"]
WEIGHT = "S018"


# ---------------------------------------------------------
# 2. LOAD AND VALIDATE INPUTS
# ---------------------------------------------------------

print("\nEXPERIMENT 25: JOINT DISTRIBUTION VALIDATION")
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

synthetic = pd.read_csv(
    SYNTHETIC_FILE,
    dtype={"S002VS": "string", "S021": "string"},
    low_memory=False
)

for col in VARIABLES + [WEIGHT]:
    base[col] = pd.to_numeric(base[col], errors="coerce")

for col in VARIABLES:
    synthetic[col] = pd.to_numeric(
        synthetic[col], errors="coerce"
    )

base[WEIGHT] = base[WEIGHT].where(
    np.isfinite(base[WEIGHT]) & (base[WEIGHT] > 0)
)

required_base = PROFILE_KEYS + VARIABLES + [WEIGHT]
required_synthetic = PROFILE_KEYS + VARIABLES

for col in required_base:
    if col not in base.columns:
        raise ValueError(f"Missing base column: {col}")

for col in required_synthetic:
    if col not in synthetic.columns:
        raise ValueError(f"Missing synthetic column: {col}")

eligible = coverage.loc[
    coverage["passes_project_screen"].astype(bool),
    PROFILE_KEYS
].drop_duplicates()

if len(eligible) != 236:
    raise ValueError(
        f"Expected 236 eligible profiles, found {len(eligible)}."
    )

if synthetic.duplicated("synthetic_id").any():
    raise ValueError("Synthetic IDs are not unique.")

if synthetic[VARIABLES].isna().any().any():
    raise ValueError("Synthetic dataset contains missing variable values.")

print(f"Eligible profiles: {len(eligible)}")
print(f"Synthetic records: {len(synthetic):,}")


# ---------------------------------------------------------
# 3. MATCH ORIGINAL AND SYNTHETIC PROFILES
# ---------------------------------------------------------

base = base.dropna(subset=PROFILE_KEYS).copy()

original = base.merge(
    eligible,
    on=PROFILE_KEYS,
    how="inner",
    validate="many_to_one"
)

synthetic = synthetic.merge(
    eligible,
    on=PROFILE_KEYS,
    how="inner",
    validate="many_to_one"
)

original_complete = original.dropna(
    subset=VARIABLES + [WEIGHT]
).copy()

print(f"Original complete respondents: {len(original_complete):,}")
print(f"Matched synthetic respondents: {len(synthetic):,}")


# ---------------------------------------------------------
# 4. HELPER: JENSEN-SHANNON DIVERGENCE
# ---------------------------------------------------------

def calculate_jsd(p, q):
    """
    Jensen-Shannon divergence using base-2 logarithms.
    The result ranges from 0 to 1.
    """

    midpoint = (p + q) / 2

    p_mask = p > 0
    q_mask = q > 0

    kl_p = np.sum(
        p[p_mask] * np.log2(p[p_mask] / midpoint[p_mask])
    )

    kl_q = np.sum(
        q[q_mask] * np.log2(q[q_mask] / midpoint[q_mask])
    )

    return float((kl_p + kl_q) / 2)


# ---------------------------------------------------------
# 5. VALIDATE EACH PROFILE'S JOINT DISTRIBUTION
# ---------------------------------------------------------

results = []

original_groups = {
    key: group
    for key, group in original_complete.groupby(
        PROFILE_KEYS, sort=False
    )
}

synthetic_groups = {
    key: group
    for key, group in synthetic.groupby(
        PROFILE_KEYS, sort=False
    )
}

for _, profile in eligible.iterrows():

    key = tuple(profile[col] for col in PROFILE_KEYS)

    original_group = original_groups.get(key)
    synthetic_group = synthetic_groups.get(key)

    if original_group is None or synthetic_group is None:
        raise ValueError(
            f"Missing original or synthetic profile: {key}"
        )

    # Original weighted joint distribution.
    original_joint = (
        original_group.groupby(VARIABLES)[WEIGHT]
        .sum()
        .rename("original_weight")
        .reset_index()
    )

    original_joint["original_probability"] = (
        original_joint["original_weight"]
        / original_joint["original_weight"].sum()
    )

    # Synthetic joint distribution.
    synthetic_joint = (
        synthetic_group.groupby(VARIABLES)
        .size()
        .rename("synthetic_count")
        .reset_index()
    )

    synthetic_joint["synthetic_probability"] = (
        synthetic_joint["synthetic_count"]
        / synthetic_joint["synthetic_count"].sum()
    )

    # Compare the union of observed combinations.
    comparison = original_joint[
        VARIABLES + ["original_probability"]
    ].merge(
        synthetic_joint[
            VARIABLES + ["synthetic_probability"]
        ],
        on=VARIABLES,
        how="outer"
    ).fillna(0)

    p = comparison["original_probability"].to_numpy()
    q = comparison["synthetic_probability"].to_numpy()

    # Total Variation Distance: range 0 to 1.
    tvd = float(0.5 * np.abs(p - q).sum())

    # Jensen-Shannon Divergence: range 0 to 1.
    jsd = calculate_jsd(p, q)

    # Joint support coverage.
    original_support = int((p > 0).sum())
    synthetic_support = int((q > 0).sum())

    shared_support = int(
        ((p > 0) & (q > 0)).sum()
    )

    support_coverage = (
        shared_support / original_support
        if original_support else 0
    )

    original_probability_covered = float(
        p[q > 0].sum()
    )

    results.append({
        **dict(zip(PROFILE_KEYS, key)),
        "original_complete_n": len(original_group),
        "synthetic_n": len(synthetic_group),
        "original_joint_combinations": original_support,
        "synthetic_joint_combinations": synthetic_support,
        "shared_joint_combinations": shared_support,
        "support_coverage": support_coverage,
        "original_probability_covered": (
            original_probability_covered
        ),
        "total_variation_distance": tvd,
        "jensen_shannon_divergence": jsd
    })


# ---------------------------------------------------------
# 6. SAVE PROFILE RESULTS
# ---------------------------------------------------------

profile_results = pd.DataFrame(results)

profile_results.to_csv(
    OUTPUT_PROFILE,
    index=False
)


# ---------------------------------------------------------
# 7. CREATE OVERALL AND GENERATION SUMMARIES
# ---------------------------------------------------------

summary_rows = []

for group_name, group in [
    ("OVERALL", profile_results),
    *list(profile_results.groupby("Generation"))
]:

    summary_rows.append({
        "group": group_name,
        "profiles": len(group),
        "mean_tvd": group["total_variation_distance"].mean(),
        "median_tvd": group["total_variation_distance"].median(),
        "max_tvd": group["total_variation_distance"].max(),
        "mean_jsd": group["jensen_shannon_divergence"].mean(),
        "mean_support_coverage": group["support_coverage"].mean(),
        "mean_probability_covered": (
            group["original_probability_covered"].mean()
        )
    })

summary = pd.DataFrame(summary_rows)

summary.to_csv(
    OUTPUT_SUMMARY,
    index=False
)


# ---------------------------------------------------------
# 8. CONSOLE REPORT
# ---------------------------------------------------------

print("\nOVERALL AND GENERATION RESULTS")
print("-" * 65)

print(
    summary.to_string(
        index=False,
        formatters={
            "mean_tvd": "{:.5f}".format,
            "median_tvd": "{:.5f}".format,
            "max_tvd": "{:.5f}".format,
            "mean_jsd": "{:.5f}".format,
            "mean_support_coverage": "{:.2%}".format,
            "mean_probability_covered": "{:.2%}".format
        }
    )
)

print("\nPROFILE VALIDATION SUMMARY")
print("-" * 65)

print(f"Profiles evaluated: {len(profile_results)}")

print(
    "Profiles with identical joint distributions:",
    int((profile_results["total_variation_distance"] == 0).sum())
)

print(
    "Mean total variation distance:",
    round(profile_results["total_variation_distance"].mean(), 5)
)

print(
    "Maximum total variation distance:",
    round(profile_results["total_variation_distance"].max(), 5)
)

print(
    "Mean joint support coverage:",
    round(profile_results["support_coverage"].mean() * 100, 2),
    "%"
)

print(
    "Mean original probability covered:",
    round(
        profile_results["original_probability_covered"].mean() * 100,
        2
    ),
    "%"
)

print("\nPROFILES WITH LARGEST JOINT DISTRIBUTION DIFFERENCES")
print("-" * 65)

print(
    profile_results.nlargest(
        10, "total_variation_distance"
    )[
        PROFILE_KEYS
        + [
            "original_complete_n",
            "total_variation_distance",
            "jensen_shannon_divergence",
            "support_coverage"
        ]
    ].to_string(index=False)
)

print("\nOUTPUT FILES")
print("-" * 65)
print(OUTPUT_PROFILE.name)
print(OUTPUT_SUMMARY.name)

print("\nExperiment 25 completed successfully.")
