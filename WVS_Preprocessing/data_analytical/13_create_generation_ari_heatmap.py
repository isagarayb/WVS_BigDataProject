
from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt


# ============================================================
# 1. OUTPUT PATH
# ============================================================

DATA_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = DATA_DIR / "figures"
OUTPUT_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "Figure_Within_Generation_ARI.png"


# ============================================================
# 2. ARI RESULTS
# ============================================================

generations = [
    "Baby Boomers",
    "Generation X",
    "Millennials",
    "Generation Z"
]

# Symmetrical Adjusted Rand Index matrix.
# Diagonal values are set to NaN because self-comparisons
# are not informative.

ari_matrix = np.array([
    [np.nan, 0.3339, 0.4141, 0.3343],
    [0.3339, np.nan, 0.7582, 0.2298],
    [0.4141, 0.7582, np.nan, 0.2299],
    [0.3343, 0.2298, 0.2299, np.nan]
])


# ============================================================
# 3. VALIDATION
# ============================================================

print("=" * 60)
print("ARI HEATMAP VALIDATION")
print("=" * 60)

if ari_matrix.shape != (4, 4):
    raise ValueError("The ARI matrix must have dimensions 4 x 4.")

if not np.allclose(
    ari_matrix,
    ari_matrix.T,
    equal_nan=True
):
    raise ValueError("The ARI matrix must be symmetrical.")

valid_values = ari_matrix[~np.isnan(ari_matrix)]

if np.any(valid_values < -1) or np.any(valid_values > 1):
    raise ValueError("ARI values must be between -1 and 1.")

print("Matrix dimensions: 4 x 4")
print("Symmetry validation passed.")
print("All ARI values are within the valid range.")


# ============================================================
# 4. CREATE HEATMAP
# ============================================================

fig, ax = plt.subplots(figsize=(9, 7))

image = ax.imshow(
    ari_matrix,
    cmap="YlGnBu",
    vmin=0,
    vmax=1
)

ax.set_title(
    "Similarity of Within-Generation Cluster Assignments",
    fontsize=14,
    fontweight="bold",
    pad=18
)

ax.set_xticks(range(len(generations)))
ax.set_xticklabels(
    generations,
    rotation=25,
    ha="right"
)

ax.set_yticks(range(len(generations)))
ax.set_yticklabels(generations)


# ============================================================
# 5. ADD VALUES TO CELLS
# ============================================================

for i in range(len(generations)):
    for j in range(len(generations)):

        value = ari_matrix[i, j]

        if np.isnan(value):
            ax.text(
                j,
                i,
                "—",
                ha="center",
                va="center",
                fontsize=13,
                color="gray"
            )
        else:
            ax.text(
                j,
                i,
                f"{value:.4f}",
                ha="center",
                va="center",
                fontsize=11,
                fontweight="bold",
                color="white" if value >= 0.55 else "black"
            )


# ============================================================
# 6. COLOUR SCALE AND FORMATTING
# ============================================================

colorbar = fig.colorbar(
    image,
    ax=ax,
    fraction=0.046,
    pad=0.04
)

colorbar.set_label(
    "Adjusted Rand Index (ARI)",
    fontsize=10
)

ax.set_xlabel("Generation", fontsize=11)
ax.set_ylabel("Generation", fontsize=11)

ax.set_xticks(
    np.arange(-0.5, len(generations), 1),
    minor=True
)

ax.set_yticks(
    np.arange(-0.5, len(generations), 1),
    minor=True
)

ax.grid(
    which="minor",
    color="white",
    linestyle="-",
    linewidth=2
)

ax.tick_params(which="minor", bottom=False, left=False)

fig.text(
    0.5,
    0.015,
    "Higher ARI values indicate greater similarity between country-profile "
    "cluster assignments. Diagonal cells are omitted because they represent "
    "self-comparisons.",
    ha="center",
    fontsize=9,
    wrap=True
)

plt.tight_layout(rect=[0, 0.06, 1, 1])


# ============================================================
# 7. SAVE FIGURE
# ============================================================

plt.savefig(
    OUTPUT_FILE,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nFigure successfully saved to:")
print(OUTPUT_FILE)

print("\nALL CHECKS PASSED")
