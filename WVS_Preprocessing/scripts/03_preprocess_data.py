
from pathlib import Path
import pandas as pd

# --------------------------------------------------
# 1. LOCATE AND LOAD THE DATA
# --------------------------------------------------

data_folder = Path("data_original")
output_folder = Path("data_processed")
output_folder.mkdir(exist_ok=True)

csv_files = list(data_folder.glob("*.csv"))

if len(csv_files) != 1:
    raise FileNotFoundError("Expected exactly one original CSV.")

variables = [
    "S007",
    "S020", "S024", "S025", "COUNTRY_ALPHA",
    "A001", "F135A",
    "X001", "X002", "X003", "X007", "X011",
    "D027", "D028", "D029", "D030", "D031", "D043"
]

print("Loading selected WVS variables...")

df = pd.read_csv(
    csv_files[0],
    usecols=variables,
    encoding="utf-8-sig",
    low_memory=False
)

print(f"Original respondents: {len(df):,}")

# --------------------------------------------------
# 2. FILTER ADULTS AND CLASSIFY GENERATIONS
# --------------------------------------------------

df = df[df["X003"] >= 18].copy()

df["Generation"] = pd.NA

df.loc[df["X002"].between(1946, 1964), "Generation"] = "Baby Boomers"
df.loc[df["X002"].between(1965, 1980), "Generation"] = "Gen X"
df.loc[df["X002"].between(1981, 1996), "Generation"] = "Millennials"
df.loc[df["X002"].between(1997, 2012), "Generation"] = "Gen Z"

# Keep respondents belonging to one of our four generations
df = df[df["Generation"].notna()].copy()

print(f"Adults in four generations: {len(df):,}")

# --------------------------------------------------
# 3. CLEAN SPECIAL MISSING CODES
# --------------------------------------------------

response_variables = [
    "A001", "F135A", "X001", "X007", "X011",
    "D027", "D028", "D029", "D030", "D031", "D043"
]

for variable in response_variables:
    df[variable] = df[variable].where(df[variable] >= 0, pd.NA)

# --------------------------------------------------
# 4. CREATE MAIN FOUR-GENERATION DATASET
# --------------------------------------------------

main_file = output_folder / "WVS_Main_Four_Generations.csv"

df.to_csv(main_file, index=False)

print("\nMAIN DATASET")
print(f"Rows: {len(df):,}")
print(f"Saved: {main_file}")

print("\nRespondents by generation:")
print(df["Generation"].value_counts())

# --------------------------------------------------
# 5. CREATE PARTNER-EXPECTATIONS DATASET
# --------------------------------------------------

# Create partner expectations dataset
partner_years = {
    "ARG": 1991,
    "CHE": 1989,
    "CHL": 1990,
    "CHN": 1990,
    "ESP": 1990,
    "IND": 1990,
    "JPN": 1990,
    "KOR": 1990,
    "MEX": 1990,
    "NGA": 1990,
    "RUS": 1990
}

partner_generations = ["Baby Boomers", "Gen X"]

partner_df = df[
    (df["COUNTRY_ALPHA"].isin(partner_years.keys())) &
    (df["Generation"].isin(partner_generations)) &
    (df["S020"] == df["COUNTRY_ALPHA"].map(partner_years))
].copy()

# Keep respondents with at least one valid partner-expectation response
partner_vars = ["D027", "D028", "D029", "D030", "D031", "D043"]

partner_df = partner_df.dropna(subset=partner_vars, how="all")

partner_output = output_folder / "WVS_Partner_Expectations.csv"

partner_df.to_csv(partner_output, index=False)

print("\nPARTNER EXPECTATIONS DATASET")
print("Rows:", len(partner_df))
print("Countries found:", sorted(partner_df["COUNTRY_ALPHA"].unique()))
print("Survey years:")
print(partner_df.groupby("COUNTRY_ALPHA")["S020"].unique())
print("\nRespondents by generation:")
print(partner_df["Generation"].value_counts())
print("Saved:", partner_output)
