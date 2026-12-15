
import pandas as pd
import matplotlib.pyplot as plt
import time

start_time = time.time()

input_file = "data_processed/WVS_Partner_Expectations.csv"
output_folder = "reports"

print("Loading partner common interests data...")

df = pd.read_csv(
    input_file,
    usecols=["Generation", "COUNTRY_ALPHA", "D043"]
)

df = df.dropna(subset=["D043"])

print("Dataset loaded successfully!")
print(f"Total respondents: {len(df):,}")

# Overall response counts by generation
counts = pd.crosstab(df["Generation"], df["D043"])

print("\nOVERALL RESPONSE COUNTS:")
print(counts)

# Overall percentages by generation
percentages = pd.crosstab(
    df["Generation"],
    df["D043"],
    normalize="index"
) * 100

print("\nOVERALL PERCENTAGES BY GENERATION:")
print(percentages.round(2))

# Country-level response counts
country_counts = pd.crosstab(
    [df["COUNTRY_ALPHA"], df["Generation"]],
    df["D043"]
)

# Country-level percentages
country_percentages = pd.crosstab(
    [df["COUNTRY_ALPHA"], df["Generation"]],
    df["D043"],
    normalize="index"
) * 100

print("\nCOUNTRY-LEVEL PERCENTAGES:")
print(country_percentages.round(2))

# Save results
counts.to_csv(f"{output_folder}/D043_common_interests_counts.csv")
percentages.to_csv(f"{output_folder}/D043_common_interests_percentages.csv")
country_counts.to_csv(
    f"{output_folder}/D043_common_interests_country_counts.csv"
)
country_percentages.to_csv(
    f"{output_folder}/D043_common_interests_country_percentages.csv"
)

# Create chart
percentages.plot(
    kind="bar",
    figsize=(10, 6),
    colormap="Set2"
)

plt.title("Importance of Common Tastes and Interests in a Partner by Generation")
plt.xlabel("Generation")
plt.ylabel("Percentage (%)")
plt.xticks(rotation=0)
plt.legend(title="Response category")
plt.tight_layout()

plt.savefig(
    f"{output_folder}/D043_common_interests.png",
    dpi=300
)
plt.close()

print("\nResults and graph saved in reports/")
print(f"Execution time: {time.time() - start_time:.2f} seconds")
