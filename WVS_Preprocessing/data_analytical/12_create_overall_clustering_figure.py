
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import numpy as np


# ============================================================
# 1. FILE PATHS AND SETTINGS
# ============================================================

DATA_DIR = Path(__file__).resolve().parent

ASSIGNMENTS_FILE = DATA_DIR / "WVS_Core_Cluster_Assignments.csv"
PROFILES_FILE = DATA_DIR / "WVS_Weighted_Profiles.csv"

OUTPUT_DIR = DATA_DIR / "figures"
OUTPUT_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "Figure_Overall_Clustering_Results.png"

PROFILE_KEYS = [
    "COUNTRY_ALPHA",
    "S002VS",
    "S021",
    "Generation"
]

MARITAL_LABELS = {
    "X007_p1": "Married",
    "X007_p2": "Living together",
    "X007_p3": "Divorced",
    "X007_p4": "Separated",
    "X007_p5": "Widowed",
    "X007_p6": "Single / never married"
}

MARITAL_COLUMNS = list(MARITAL_LABELS.keys())


# ============================================================
# 2. LOAD DATA
# ============================================================

print("=" * 60)
print("DATA LOADING")
print("=" * 60)

assignments = pd.read_csv(ASSIGNMENTS_FILE)
profiles = pd.read_csv(PROFILES_FILE)

print(f"Cluster assignments: {len(assignments)}")
print(f"Weighted profiles: {len(profiles)}")


# ============================================================
# 3. CHECK REQUIRED COLUMNS
# ============================================================

for column in PROFILE_KEYS:
    if column not in assignments.columns:
        raise ValueError(f"{column} is missing from the assignments file.")

    if column not in profiles.columns:
        raise ValueError(f"{column} is missing from the profiles file.")

if "cluster" not in assignments.columns:
    raise ValueError("The assignments file does not contain a 'cluster' column.")

for column in MARITAL_COLUMNS:
    if column not in profiles.columns:
        raise ValueError(f"{column} is missing from the weighted profiles file.")


# ============================================================
# 4. SELECT ONLY THE NECESSARY COLUMNS
# ============================================================

# This avoids duplicate X007 columns during the merge.

assignments_selected = assignments[
    PROFILE_KEYS + ["cluster"]
].copy()

profiles_selected = profiles[
    PROFILE_KEYS + MARITAL_COLUMNS
].copy()

merged = assignments_selected.merge(
    profiles_selected,
    on=PROFILE_KEYS,
    how="left",
    validate="one_to_one",
    indicator=True
)


# ============================================================
# 5. VALIDATE PROFILE MATCHING
# ============================================================

print("\n" + "=" * 60)
print("PROFILE MATCHING VALIDATION")
print("=" * 60)

unmatched = merged[merged["_merge"] != "both"]

if not unmatched.empty:
    print(unmatched[PROFILE_KEYS].to_string(index=False))
    raise ValueError("Some cluster assignments could not be matched.")

merged = merged.drop(columns="_merge")

if len(merged) != len(assignments):
    raise ValueError("The number of merged profiles does not match the assignments.")

print(f"Successfully matched profiles: {len(merged)}")
print("PROFILE MATCHING VALIDATION PASSED")


# ============================================================
# 6. CLUSTER SIZES
# ============================================================

print("\nCLUSTER SIZES")

cluster_sizes = merged["cluster"].value_counts().sort_index()
print(cluster_sizes)



# ============================================================
# 7. CHECK MARITAL-STATUS VALUES
# ============================================================

print("\n" + "=" * 60)
print("MARITAL STATUS VALIDATION")
print("=" * 60)

# NaN values in individual categories represent zero observations.
# Convert these to zero, while preserving the original distributions.

merged[MARITAL_COLUMNS] = merged[MARITAL_COLUMNS].fillna(0)

# Check that every profile has a valid distribution summing to 1.
marital_sums = merged[MARITAL_COLUMNS].sum(axis=1)

invalid_sums = ~np.isclose(
    marital_sums,
    1.0,
    atol=0.01
)

if invalid_sums.any():
    print("\nProfiles with invalid marital-status distributions:")
    print(
        merged.loc[
            invalid_sums,
            PROFILE_KEYS + ["cluster"] + MARITAL_COLUMNS
        ].to_string(index=False)
    )
    raise ValueError(
        "Some marital-status distributions do not sum to 1."
    )

print("Missing category proportions converted to zero.")
print("All 252 marital-status distributions sum to approximately 1.")
print("MARITAL STATUS VALIDATION PASSED")



# ============================================================
# 8. GENERATION COMPOSITION BY CLUSTER
# ============================================================

generation_counts = pd.crosstab(
    merged["cluster"],
    merged["Generation"]
)

generation_percentages = generation_counts.div(
    generation_counts.sum(axis=1),
    axis=0
) * 100

# Use the generation order present in the data.
generation_order = [
    generation
    for generation in [
        "Baby Boomers",
        "Generation X",
        "Millennials",
        "Generation Z",
        "BB",
        "Gen X",
        "Gen Z"
    ]
    if generation in generation_percentages.columns
]

# Include any other labels if present.
generation_order += [
    generation
    for generation in generation_percentages.columns
    if generation not in generation_order
]

generation_percentages = generation_percentages[
    generation_order
]


# ============================================================
# 9. MEAN MARITAL-STATUS DISTRIBUTIONS BY CLUSTER
# ============================================================

# Each country-generation profile contributes equally here.
# These are means of weighted profile-level proportions,
# not pooled respondent-level percentages.

marital_means = merged.groupby("cluster")[
    MARITAL_COLUMNS
].mean() * 100



# ============================================================
# 10. CREATE FIGURE: TWO-PANEL HEATMAP
# ============================================================

print("\n" + "=" * 60)
print("CREATING HEATMAP FIGURE")
print("=" * 60)

fig, axes = plt.subplots(
    1,
    2,
    figsize=(17, 6),
    gridspec_kw={"width_ratios": [1, 1.5]}
)


# ------------------------------------------------------------
# Panel A: Generation composition by cluster
# ------------------------------------------------------------

generation_data = generation_percentages.copy()

image_a = axes[0].imshow(
    generation_data.values,
    cmap="Blues",
    aspect="auto",
    vmin=0,
    vmax=100
)

axes[0].set_title(
    "A. Generation Composition by Cluster",
    fontsize=13,
    fontweight="bold",
    pad=15
)

axes[0].set_xticks(range(len(generation_data.columns)))
axes[0].set_xticklabels(
    generation_data.columns,
    rotation=35,
    ha="right"
)

axes[0].set_yticks(range(len(generation_data.index)))
axes[0].set_yticklabels(
    [f"Cluster {c}" for c in generation_data.index]
)

for i in range(generation_data.shape[0]):
    for j in range(generation_data.shape[1]):
        value = generation_data.iloc[i, j]

        axes[0].text(
            j,
            i,
            f"{value:.1f}%",
            ha="center",
            va="center",
            color="white" if value >= 50 else "black",
            fontsize=10,
            fontweight="bold"
        )

fig.colorbar(
    image_a,
    ax=axes[0],
    fraction=0.046,
    pad=0.04,
    label="Percentage of profiles"
)


# ------------------------------------------------------------
# Panel B: Mean marital-status distribution by cluster
# ------------------------------------------------------------

marital_data = marital_means.copy()

marital_data = marital_data.rename(columns=MARITAL_LABELS)

image_b = axes[1].imshow(
    marital_data.values,
    cmap="YlGnBu",
    aspect="auto",
    vmin=0,
    vmax=100
)

axes[1].set_title(
    "B. Mean Weighted Marital-Status Distribution",
    fontsize=13,
    fontweight="bold",
    pad=15
)

axes[1].set_xticks(range(len(marital_data.columns)))
axes[1].set_xticklabels(
    marital_data.columns,
    rotation=35,
    ha="right"
)

axes[1].set_yticks(range(len(marital_data.index)))
axes[1].set_yticklabels(
    [f"Cluster {c}" for c in marital_data.index]
)

for i in range(marital_data.shape[0]):
    for j in range(marital_data.shape[1]):
        value = marital_data.iloc[i, j]

        axes[1].text(
            j,
            i,
            f"{value:.1f}%",
            ha="center",
            va="center",
            color="white" if value >= 50 else "black",
            fontsize=10,
            fontweight="bold"
        )

fig.colorbar(
    image_b,
    ax=axes[1],
    fraction=0.046,
    pad=0.04,
    label="Mean profile proportion (%)"
)


# ------------------------------------------------------------
# Final formatting and export
# ------------------------------------------------------------

fig.suptitle(
    "Overall Hierarchical Clustering Results (Ward, k=2)",
    fontsize=15,
    fontweight="bold",
    y=1.02
)

fig.text(
    0.5,
    -0.02,
    "Panel A shows the percentage of profiles in each generation. "
    "Panel B shows the mean of weighted marital-status proportions "
    "across profiles within each cluster. Profiles are equally weighted "
    "in Panel B; percentages are not pooled across individual respondents.",
    ha="center",
    fontsize=9,
    wrap=True
)

plt.tight_layout()

plt.savefig(
    OUTPUT_FILE,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print(f"\nHeatmap successfully saved to:\n{OUTPUT_FILE}")
print("\nALL CHECKS PASSED")
