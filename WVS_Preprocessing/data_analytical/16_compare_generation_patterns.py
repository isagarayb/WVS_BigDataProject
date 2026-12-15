
import pandas as pd
from itertools import combinations
from sklearn.metrics import adjusted_rand_score

INPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Within_Generation_Cluster_Assignments.csv"
)

df = pd.read_csv(INPUT_FILE)

generations = [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z"
]

# Each country has one profile per generation.
wide = df.pivot(
    index="COUNTRY_ALPHA",
    columns="Generation",
    values="within_generation_cluster"
)

print("COUNTRIES AVAILABLE IN ALL GENERATIONS")
print("----------------------------------------")
print(f"Countries: {wide.dropna().shape[0]}")

print("\nPAIRWISE GENERATION CLUSTER SIMILARITY")
print("----------------------------------------")

results = []

for gen_a, gen_b in combinations(generations, 2):

    common = wide[[gen_a, gen_b]].dropna()

    ari = adjusted_rand_score(
        common[gen_a],
        common[gen_b]
    )

    results.append({
        "Generation_A": gen_a,
        "Generation_B": gen_b,
        "Common_countries": len(common),
        "Adjusted_Rand_Index": ari
    })

    print(
        f"{gen_a} vs {gen_b}: "
        f"ARI = {ari:.4f}"
    )

results_df = pd.DataFrame(results)

OUTPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "generation_cluster_similarity.csv"
)

results_df.to_csv(OUTPUT_FILE, index=False)

print(f"\nSaved to: {OUTPUT_FILE}")
