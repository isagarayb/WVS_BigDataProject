
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import time

start = time.time()

# --------------------------------------------------
# 1. LOAD DATA
# --------------------------------------------------

data_file = Path("data_processed/WVS_Main_Four_Generations.csv")
output_folder = Path("reports")
output_folder.mkdir(parents=True, exist_ok=True)

print("Loading family importance data...")

df = pd.read_csv(
    data_file,
    usecols=["Generation", "A001"]
)

print(f"Total respondents loaded: {len(df):,}")

# --------------------------------------------------
# 2. REMOVE MISSING RESPONSES
# --------------------------------------------------

valid_df = df.dropna(subset=["A001"]).copy()

print(f"Valid responses: {len(valid_df):,}")

# --------------------------------------------------
# 3. DEFINE GENERATION AND RESPONSE ORDER
# --------------------------------------------------

generation_order = [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z"
]

labels = {
    1: "Very important",
    2: "Rather important",
    3: "Not very important",
    4: "Not at all important"
}

# --------------------------------------------------
# 4. CALCULATE RESPONSE COUNTS
# --------------------------------------------------

counts = pd.crosstab(
    valid_df["Generation"],
    valid_df["A001"]
)

counts = counts.reindex(
    index=generation_order,
    columns=[1, 2, 3, 4],
    fill_value=0
)

# --------------------------------------------------
# 5. CALCULATE PERCENTAGES
# --------------------------------------------------

percentages = counts.div(
    counts.sum(axis=1),
    axis=0
) * 100

valid_n = counts.sum(axis=1).rename("Valid responses")

counts = counts.rename(columns=labels)
percentages = percentages.rename(columns=labels)

print("\nVALID SAMPLE SIZES:")
print(valid_n)

print("\nRESPONSE COUNTS:")
print(counts)

print("\nPERCENTAGES BY GENERATION:")
print(percentages.round(2))

# --------------------------------------------------
# 6. SAVE RESULTS
# --------------------------------------------------

counts.to_csv(
    output_folder / "A001_family_importance_counts.csv"
)

percentages.to_csv(
    output_folder / "A001_family_importance_percentages.csv"
)

valid_n.to_csv(
    output_folder / "A001_family_importance_valid_n.csv"
)

# --------------------------------------------------
# 7. CREATE GRAPH
# --------------------------------------------------

ax = percentages.plot(
    kind="bar",
    stacked=True,
    figsize=(10, 6)
)

ax.set_title("Importance of Family Across Generations")
ax.set_xlabel("Generation")
ax.set_ylabel("Percentage of respondents")
ax.legend(
    title="Response",
    bbox_to_anchor=(1.02, 1),
    loc="upper left"
)
ax.set_ylim(0, 100)

plt.xticks(rotation=0)
plt.tight_layout()

plt.savefig(
    output_folder / "A001_family_importance.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()

# --------------------------------------------------
# 8. COMPLETION
# --------------------------------------------------

print("\nANALYSIS 1 - FAMILY IMPORTANCE COMPLETED")
print("Results and graph saved in reports/")
print(f"Execution time: {time.time() - start:.2f} seconds")
