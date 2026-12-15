
import pandas as pd
from scipy.stats import chi2_contingency

FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Core_Cluster_Assignments.csv"
)

df = pd.read_csv(FILE)

# --------------------------------------------------
# 1. Cluster versus generation
# --------------------------------------------------

table = pd.crosstab(
    df["cluster"],
    df["Generation"]
)

print("CLUSTER VS GENERATION")
print("------------------------------")
print(table)

print("\nRow percentages:")
print(
    pd.crosstab(
        df["cluster"],
        df["Generation"],
        normalize="index"
    ).round(3)
)

print("\nColumn percentages:")
print(
    pd.crosstab(
        df["cluster"],
        df["Generation"],
        normalize="columns"
    ).round(3)
)

# --------------------------------------------------
# 2. Chi-square association test
# --------------------------------------------------

chi2, p_value, dof, expected = chi2_contingency(table)

n = table.to_numpy().sum()
cramers_v = (chi2 / (n * min(table.shape[0] - 1,
                             table.shape[1] - 1))) ** 0.5

print("\nASSOCIATION TEST")
print("------------------------------")
print(f"Chi-square: {chi2:.3f}")
print(f"Degrees of freedom: {dof}")
print(f"P-value: {p_value:.6g}")
print(f"Cramer's V: {cramers_v:.4f}")

# --------------------------------------------------
# 3. Cluster distribution within each generation
# --------------------------------------------------

print("\nCLUSTER DISTRIBUTION WITHIN GENERATIONS")
print("------------------------------")

print(
    pd.crosstab(
        df["Generation"],
        df["cluster"],
        normalize="index"
    ).round(3)
)
