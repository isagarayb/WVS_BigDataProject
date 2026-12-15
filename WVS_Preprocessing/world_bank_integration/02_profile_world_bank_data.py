"""
Profile and validate the World Bank country-year indicator dataset.

Input:
    External_Data/world_bank_country_year_indicators_1981_2022.csv

Outputs (saved in External_Data/profile_results/):
    01_dataset_overview.txt
    02_column_profile.csv
    03_missing_values.csv
    04_country_year_coverage.csv
    05_duplicate_country_year_records.csv
    06_indicator_summary.csv
    07_potential_value_issues.csv

Run from the Assessment 2 project root:
    python3 Python_Scripts/02_profile_world_bank_data.py
"""

from pathlib import Path
import pandas as pd

INPUT_FILE_NAME = "world_bank_country_year_indicators_1981_2022.csv"
KEY_COLUMNS = ["country_iso3", "year"]
INDICATOR_COLUMNS = [
    "gdp_per_capita_current_usd",
    "youth_unemployment_percent",
    "fertility_rate_births_per_woman",
]


def find_input_file():
    script_dir = Path(__file__).resolve().parent
    candidates = [
        script_dir / "External_Data" / INPUT_FILE_NAME,
        script_dir.parent / "Python_Scripts" / "External_Data" / INPUT_FILE_NAME,
        Path.cwd() / "Python_Scripts" / "External_Data" / INPUT_FILE_NAME,
        Path.cwd() / "External_Data" / INPUT_FILE_NAME,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"Could not find {INPUT_FILE_NAME}. Checked:\n" +
        "\n".join(str(path) for path in candidates)
    )


def main():
    input_file = find_input_file()
    output_dir = input_file.parent / "profile_results"
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"Reading: {input_file}")
    df = pd.read_csv(input_file)

    required = KEY_COLUMNS + ["country_name"] + INDICATOR_COLUMNS
    missing_columns = [col for col in required if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing expected columns: {missing_columns}")

    duplicate_count = int(df.duplicated(KEY_COLUMNS).sum())
    overview = [
        "WORLD BANK COUNTRY-YEAR DATASET PROFILE",
        "=" * 42,
        f"Input file: {input_file.name}",
        f"Rows: {len(df):,}",
        f"Columns: {len(df.columns):,}",
        f"Unique ISO-3 codes: {df['country_iso3'].nunique(dropna=True):,}",
        f"Unique country names: {df['country_name'].nunique(dropna=True):,}",
        f"Minimum year: {df['year'].min()}",
        f"Maximum year: {df['year'].max()}",
        f"Duplicate country-year key rows: {duplicate_count:,}",
        "",
        "NOTE: The API can include economies and territories as well as",
        "sovereign countries. ISO-3 count is not automatically a count of",
        "independent countries.",
        "",
        "This is profiling only. No rows are deleted and no values are imputed.",
    ]
    (output_dir / "01_dataset_overview.txt").write_text(
        "\n".join(overview), encoding="utf-8"
    )

    column_profile = pd.DataFrame({
        "column": df.columns,
        "data_type": [str(df[col].dtype) for col in df.columns],
        "non_null_count": [int(df[col].notna().sum()) for col in df.columns],
        "missing_count": [int(df[col].isna().sum()) for col in df.columns],
        "missing_percent": [round(df[col].isna().mean() * 100, 2) for col in df.columns],
        "unique_values": [int(df[col].nunique(dropna=True)) for col in df.columns],
    })
    column_profile.to_csv(output_dir / "02_column_profile.csv", index=False)
    column_profile[["column", "missing_count", "missing_percent"]].to_csv(
        output_dir / "03_missing_values.csv", index=False
    )

    coverage = (
        df.groupby(["country_iso3", "country_name"], dropna=False)
        .agg(
            first_year=("year", "min"),
            last_year=("year", "max"),
            years_available=("year", "nunique"),
            records=("year", "size"),
        )
        .reset_index()
        .sort_values("country_iso3")
    )
    coverage.to_csv(output_dir / "04_country_year_coverage.csv", index=False)

    duplicates = df[df.duplicated(KEY_COLUMNS, keep=False)].sort_values(KEY_COLUMNS)
    duplicates.to_csv(output_dir / "05_duplicate_country_year_records.csv", index=False)

    summary_rows = []
    for column in INDICATOR_COLUMNS:
        values = pd.to_numeric(df[column], errors="coerce")
        summary_rows.append({
            "indicator": column,
            "non_missing": int(values.notna().sum()),
            "missing": int(values.isna().sum()),
            "missing_percent": round(values.isna().mean() * 100, 2),
            "minimum": values.min(),
            "p25": values.quantile(0.25),
            "median": values.median(),
            "mean": values.mean(),
            "p75": values.quantile(0.75),
            "maximum": values.max(),
        })
    pd.DataFrame(summary_rows).to_csv(
        output_dir / "06_indicator_summary.csv", index=False
    )

    issue_frames = []
    checks = {
        "gdp_per_capita_current_usd": lambda s: s < 0,
        "youth_unemployment_percent": lambda s: (s < 0) | (s > 100),
        "fertility_rate_births_per_woman": lambda s: s < 0,
    }
    for column, condition in checks.items():
        values = pd.to_numeric(df[column], errors="coerce")
        mask = condition(values) & values.notna()
        if mask.any():
            flagged = df.loc[mask, KEY_COLUMNS + ["country_name", column]].copy()
            flagged.insert(0, "indicator", column)
            flagged.insert(1, "potential_issue", "Outside basic plausibility check")
            flagged = flagged.rename(columns={column: "value"})
            issue_frames.append(flagged)

    if issue_frames:
        issues = pd.concat(issue_frames, ignore_index=True)
    else:
        issues = pd.DataFrame(columns=[
            "indicator", "potential_issue", "country_iso3", "year",
            "country_name", "value"
        ])
    issues.to_csv(output_dir / "07_potential_value_issues.csv", index=False)

    print("\nPROFILE COMPLETE")
    print(f"Rows: {len(df):,}")
    print(f"Columns: {len(df.columns):,}")
    print(f"Unique ISO-3 codes: {df['country_iso3'].nunique(dropna=True):,}")
    print(f"Duplicate country-year records: {duplicate_count:,}")
    print(f"Potential value issues flagged: {len(issues):,}")
    print(f"Results saved to: {output_dir}")
    print("\nMissing values:")
    print(column_profile[["column", "missing_count", "missing_percent"]].to_string(index=False))


if __name__ == "__main__":
    main()
