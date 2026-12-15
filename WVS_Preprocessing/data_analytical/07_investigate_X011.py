import pandas as pd

INPUT_FILE = (
    "WVS_Preprocessing/data_analytical/"
    "WVS_Analytical_Base.csv"
)

df = pd.read_csv(INPUT_FILE)

df = df[df["S002VS"] == 7].copy()

groups = ["COUNTRY_ALPHA", "S021", "Generation"]

coverage = (
    df.groupby(groups)["X011"]
    .agg(
        respondent_count="size",
        valid_responses="count"
    )
    .reset_index()
)

zero_profiles = coverage[coverage["valid_responses"] == 0]

print("PROFILES WITH ZERO VALID X011 RESPONSES")
print("----------------------------------------")
print(zero_profiles.to_string(index=False))

print(f"\nTotal profiles: {len(zero_profiles)}")