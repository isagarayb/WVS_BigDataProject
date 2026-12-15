
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import time

start = time.time()

data_file = Path("data_processed/WVS_Partner_Expectations.csv")
output_folder = Path("reports")
output_folder.mkdir(exist_ok=True)

print("Loading partner income data...")

df = pd.read_csv(
    data_file,
    usecols=["Generation", "COUNTRY_ALPHA", "D028"]
)

print("Dataset loaded successfully!")
print(f"Total respondents: {len(df):,}")

# Keep valid responses
valid_df = df.dropna(subset=["D028"]).copy()

generation_order = ["Baby Boomers", "Gen X"]

# Overall response counts
counts = pd.crosstab(
    valid_df["Generation"],
    valid_df["D028"]
).reindex(generation_order)

# Overall percentages
percentages = counts.div(counts.sum(axis=1), axis=0) * 100

print("\nOVERALL RESPONSE COUNTS:")
print(counts.to_string())

print("\nOVERALL PERCENTAGES BY GENERATION:")
print(percentages.round(2).to_string())

# Country-level response counts and percentages
country_counts = pd.crosstab(
    [valid_df["COUNTRY_ALPHA"], valid_df["Generation"]],
    valid_df["D028"]
)

country_percentages = country_counts.div(
    country_counts.sum(axis=1), axis=0
) * 100

print("\nCOUNTRY-LEVEL PERCENTAGES:")
print(country_percentages.round(2).to_string())

# Save results
counts.to_csv(output_folder / "D028_income_counts.csv")
percentages.to_csv(output_folder / "D028_income_percentages.csv")

country_counts.to_csv(
    output_folder / "D028_income_country_counts.csv"
)

country_percentages.to_csv(
    output_folder / "D028_income_country_percentages.csv"
)

# Create chart
ax = percentages.plot(
    kind="bar",
    stacked=True,
    figsize=(10, 6),
    colormap="viridis"
)

ax.set_title("Importance of Adequate Income in a Partner by Generation")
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
    output_folder / "D028_income.png",
    dpi=300,
    bbox_inches="tight"
)

plt.close()

print("\nResults and graph saved in reports/")
print(f"Execution time: {time.time() - start:.2f} seconds")
