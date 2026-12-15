
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import time

start = time.time()

data_file = Path("data_processed/WVS_Main_Four_Generations.csv")
output_folder = Path("reports")
output_folder.mkdir(exist_ok=True)

print("Loading marital status data...")

df = pd.read_csv(
    data_file,
    usecols=["Generation", "X007"]
)

print("Dataset loaded successfully!")
print(f"Total respondents: {len(df):,}")

# Keep valid responses
valid_df = df.dropna(subset=["X007"]).copy()

# Count responses by generation
counts = pd.crosstab(
    valid_df["Generation"],
    valid_df["X007"]
)

# Calculate percentages within each generation
percentages = counts.div(counts.sum(axis=1), axis=0) * 100

generation_order = [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z"
]

counts = counts.reindex(generation_order)
percentages = percentages.reindex(generation_order)

print("\nRESPONSE COUNTS:")
print(counts.to_string())

print("\nPERCENTAGES BY GENERATION:")
print(percentages.round(2).to_string())

# Save results
counts.to_csv(
    output_folder / "X007_marital_status_counts.csv"
)

percentages.to_csv(
    output_folder / "X007_marital_status_percentages.csv"
)

# Create chart
ax = percentages.plot(
    kind="bar",
    stacked=True,
    figsize=(12, 7),
    colormap="viridis"
)

ax.set_title("Marital Status by Generation")
ax.set_xlabel("Generation")
ax.set_ylabel("Percentage of respondents (%)")
ax.legend(
    title="Response code",
    bbox_to_anchor=(1.02, 1),
    loc="upper left"
)

plt.xticks(rotation=0)
plt.tight_layout()

plt.savefig(
    output_folder / "X007_marital_status.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nResults and graph saved in reports/")
print(f"Execution time: {time.time() - start:.2f} seconds")
