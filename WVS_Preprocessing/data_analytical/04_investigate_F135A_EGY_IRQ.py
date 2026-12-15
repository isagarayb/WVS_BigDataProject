import pandas as pd

RAW_FILE = (
    "WVS_Preprocessing/data_original/"
    "WVS_Time_Series_1981-2022_csv_v5_0.csv"
)

target_samples = ["81807212018", "36807212018"]

df = pd.read_csv(
    RAW_FILE,
    usecols=["S021", "F135A"],
    dtype={"S021": "string"}
)

df = df[df["S021"].isin(target_samples)]

for sample in target_samples:
    sample_data = df[df["S021"] == sample]

    print(f"\nSample: {sample}")
    print(f"Total respondents: {len(sample_data)}")
    print("Original F135A values:")
    print(sample_data["F135A"].value_counts(dropna=False).sort_index())