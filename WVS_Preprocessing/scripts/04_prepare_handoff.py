from pathlib import Path
import pandas as pd

processed_folder = Path("data_processed")
processed_folder.mkdir(parents=True, exist_ok=True)

main_file = processed_folder / "WVS_Main_Four_Generations.csv"
partner_file = processed_folder / "WVS_Partner_Expectations.csv"

# Check that both datasets exist and extract their actual headers
datasets = {
    "WVS_Main_Four_Generations.csv": main_file,
    "WVS_Partner_Expectations.csv": partner_file
}

for name, path in datasets.items():
    if not path.exists():
        raise FileNotFoundError(f"Missing file: {path}")

    headers = pd.read_csv(path, nrows=0).columns.tolist()
    print(f"\n{name}")
    print(f"Columns ({len(headers)}):")
    print(", ".join(headers))

# Variable descriptions and notes for the data dictionary
descriptions = {
    "S007": ("Respondent ID", "Unique respondent identifier within the WVS dataset."),
    "S020": ("Year of survey", "Survey year (YYYY)."),
    "S024": ("Country-wave", "WVS country-wave identifier."),
    "S025": ("Country-year", "WVS country-year identifier."),
    "COUNTRY_ALPHA": ("Country code", "ISO 3166-1 alpha-3 country code."),
    "A001": ("Importance of family", "Importance assigned to family."),
    "F135A": ("Sex before marriage", "Attitude towards sex before marriage."),
    "X001": ("Respondent sex", "Respondent's reported sex."),
    "X002": ("Year of birth", "Respondent's reported year of birth."),
    "X003": ("Age", "Respondent's reported age."),
    "X007": ("Marital status", "Respondent's reported marital status."),
    "X011": ("Number of children", "Respondent's reported number of children."),
    "D027": ("Faithfulness", "Importance of faithfulness for a successful marriage."),
    "D028": ("Adequate income", "Importance of adequate income for a successful marriage."),
    "D029": ("Same social background", "Importance of having the same social background for a successful marriage."),
    "D030": ("Respect and appreciation", "Importance of respect and appreciation for a successful marriage."),
    "D031": ("Religious beliefs", "Importance of shared religious beliefs for a successful marriage."),
    "D043": ("Common tastes and interests", "Importance of common tastes and interests for a successful marriage."),
    "Generation": ("Generation group", "Derived from year of birth: Baby Boomers (1946–1964), Gen X (1965–1980), Millennials (1981–1996), Gen Z (1997–2012).")
}

dictionary_rows = []

for dataset_name, path in datasets.items():
    headers = pd.read_csv(path, nrows=0).columns.tolist()

    for variable in headers:
        description, notes = descriptions.get(
            variable,
            ("Description to confirm", "Check the WVS codebook.")
        )

        dictionary_rows.append({
            "dataset": dataset_name,
            "variable": variable,
            "description": description,
            "coding_notes": notes
        })

dictionary = pd.DataFrame(dictionary_rows)

# Check whether any variables still need descriptions
unconfirmed = dictionary[dictionary["description"] == "Description to confirm"]

if not unconfirmed.empty:
    print("\nWARNING: Variables still need descriptions:")
    print(unconfirmed[["dataset", "variable"]].to_string(index=False))
else:
    print("\nAll variables have descriptions.")

# Save the data dictionary
dictionary_file = processed_folder / "data_dictionary.csv"
dictionary.to_csv(dictionary_file, index=False)

print("\nDATA DICTIONARY CREATED")
print(dictionary_file)
print(f"Dictionary entries: {len(dictionary)}")
