"""
06_analyse_integrated_dataset.py

Descriptive analysis of César's integrated WVS + World Bank dataset.

Input:
    External_Data/integration_results/01_WVS_Main_With_WorldBank.csv

Outputs:
    External_Data/analysis_results/
        01_integrated_dataset_overview.txt
        02_generation_counts.csv
        03_partner_expectations_by_generation.csv
        04_partner_expectations_by_country_year_generation.csv
        05_world_bank_indicator_country_year.csv
        06_indicator_coverage.csv
        07_partner_expectations_indicator_context.csv
        08_generation_counts.png
        09_partner_expectations_by_generation.png
        10_world_bank_indicator_trends.png

Important:
- This is descriptive analysis, not causal analysis.
- Partner expectation responses are treated as valid only when coded 1, 2, or 3.
- The World Bank indicators are country-year values repeated across respondent rows.
  They are therefore deduplicated to one record per country-year before summarising.
- The analysis uses the Generation labels already present in the integrated file.
"""

from pathlib import Path
import argparse
import sys

import pandas as pd
import matplotlib.pyplot as plt


INPUT_RELATIVE_PATH = Path(
    "External_Data"
) / "integration_results" / "01_WVS_Main_With_WorldBank.csv"

OUTPUT_FOLDER_NAME = "analysis_results"

GENERATION_ORDER = [
    "Baby Boomers",
    "Gen X",
    "Millennials",
    "Gen Z",
]

PARTNER_ITEMS = {
    "D027": "Faithfulness",
    "D028": "Adequate income",
    "D029": "Same social background",
    "D030": "Respect and appreciation",
    "D031": "Religious beliefs",
    "D043": "Common tastes and interests",
}

WORLD_BANK_INDICATORS = {
    "gdp_per_capita_current_usd": "GDP per capita (current US$)",
    "youth_unemployment_percent": "Youth unemployment (%)",
    "fertility_rate_births_per_woman": "Fertility rate (births per woman)",
}

REQUIRED_COLUMNS = [
    "COUNTRY_ALPHA",
    "S020",
    "X003",
    "Generation",
    *PARTNER_ITEMS.keys(),
    *WORLD_BANK_INDICATORS.keys(),
]


def find_project_root(start: Path) -> Path:
    """Find the project folder from the script location or current directory."""
    candidates = [start.resolve(), Path.cwd().resolve()]
    for candidate in candidates:
        for folder in [candidate, *candidate.parents]:
            if (folder / "External_Data").exists():
                return folder
    return Path.cwd().resolve()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Analyse the integrated WVS and World Bank CSV."
    )
    parser.add_argument(
        "input_csv",
        nargs="?",
        help="Optional full path to 01_WVS_Main_With_WorldBank.csv",
    )
    return parser.parse_args()


def save_text(path: Path, lines):
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    args = parse_args()
    project_root = find_project_root(Path(__file__).parent)

    if args.input_csv:
        input_path = Path(args.input_csv).expanduser().resolve()
        # If the supplied CSV is in the expected project structure, infer
        # the project root from .../External_Data/integration_results/file.csv.
        if (
            input_path.parent.name == "integration_results"
            and input_path.parent.parent.name == "External_Data"
        ):
            project_root = input_path.parent.parent.parent.parent
    else:
        input_path = project_root / INPUT_RELATIVE_PATH

    if not input_path.exists():
        print("\nERROR: Could not find the integrated CSV.")
        print(f"Looked for: {input_path}")
        print(
            "\nRun the script with the full path to the CSV, for example:\n"
            'python3 Python_Scripts/06_analyse_integrated_dataset.py '
            '"$HOME/Downloads/01_WVS_Main_With_WorldBank.csv"'
        )
        sys.exit(1)

    # Save results beside the supplied integrated dataset when possible.
    if input_path.parent.name == "integration_results":
        output_dir = input_path.parent.parent / OUTPUT_FOLDER_NAME
    else:
        output_dir = project_root / "External_Data" / OUTPUT_FOLDER_NAME
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Reading integrated WVS + World Bank dataset...")
    df = pd.read_csv(input_path, low_memory=False)

    missing_columns = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing_columns:
        print("\nERROR: The input file is missing expected columns:")
        for column in missing_columns:
            print(f" - {column}")
        print("\nPlease check that you selected César's latest integrated CSV.")
        sys.exit(1)

    # Convert relevant fields to numeric without changing the original file.
    numeric_columns = [
        "S020",
        "X003",
        *PARTNER_ITEMS.keys(),
        *WORLD_BANK_INDICATORS.keys(),
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    # Keep adults with one of the four recognised generation labels.
    adults = df.loc[
        (df["X003"] >= 18)
        & df["Generation"].isin(GENERATION_ORDER)
    ].copy()

    # 1. Dataset overview.
    country_years = (
        df[["COUNTRY_ALPHA", "S020"]]
        .dropna()
        .drop_duplicates()
    )
    generation_counts = (
        adults["Generation"]
        .value_counts()
        .reindex(GENERATION_ORDER, fill_value=0)
        .rename_axis("Generation")
        .reset_index(name="adult_respondent_records")
    )
    generation_counts["percentage"] = (
        generation_counts["adult_respondent_records"]
        / max(generation_counts["adult_respondent_records"].sum(), 1)
        * 100
    )
    generation_counts.to_csv(
        output_dir / "02_generation_counts.csv", index=False
    )

    overview_lines = [
        "INTEGRATED WVS + WORLD BANK DATASET OVERVIEW",
        "=" * 46,
        f"Input file: {input_path}",
        f"Rows in integrated dataset: {len(df):,}",
        f"Columns: {len(df.columns):,}",
        f"Countries/economies represented: {df['COUNTRY_ALPHA'].nunique(dropna=True):,}",
        f"Distinct country-year combinations: {len(country_years):,}",
        f"Adult respondent records (X003 >= 18): {len(adults):,}",
        "",
        "Adult respondent records by generation:",
    ]
    for row in generation_counts.itertuples(index=False):
        overview_lines.append(
            f"  {row.Generation}: {row.adult_respondent_records:,} "
            f"({row.percentage:.2f}%)"
        )
    overview_lines += [
        "",
        "Partner-expectation items:",
        "  Valid substantive response codes: 1, 2, and 3.",
        "  Code 1 means 'Very important'.",
        "  Codes 2 and 3 are retained in the valid-response denominator.",
        "",
        "World Bank indicators:",
        "  GDP per capita (current US$)",
        "  Youth unemployment (%)",
        "  Fertility rate (births per woman)",
        "",
        "Methodological note:",
        "  World Bank values are country-year measures repeated across",
        "  respondent rows. They are deduplicated by country and survey",
        "  year for indicator summaries to avoid counting them once per",
        "  respondent. All findings are descriptive, not causal.",
    ]
    save_text(output_dir / "01_integrated_dataset_overview.txt", overview_lines)

    # 2. Partner-expectation summaries by generation.
    partner_rows = []
    for variable, label in PARTNER_ITEMS.items():
        valid = adults.loc[adults[variable].isin([1, 2, 3])].copy()
        for generation in GENERATION_ORDER:
            group = valid.loc[valid["Generation"] == generation, variable]
            n_valid = int(group.notna().sum())
            n_very_important = int((group == 1).sum())
            partner_rows.append(
                {
                    "variable": variable,
                    "partner_expectation": label,
                    "Generation": generation,
                    "valid_responses": n_valid,
                    "very_important_responses": n_very_important,
                    "very_important_percent": (
                        n_very_important / n_valid * 100 if n_valid else pd.NA
                    ),
                }
            )

    partner_by_generation = pd.DataFrame(partner_rows)
    partner_by_generation.to_csv(
        output_dir / "03_partner_expectations_by_generation.csv",
        index=False,
    )

    # 3. Country-year-generation summaries. This retains geography and time
    #    rather than relying only on pooled totals.
    country_year_generation_rows = []
    group_columns = ["COUNTRY_ALPHA", "S020", "Generation"]
    for (country, year, generation), group in adults.groupby(
        group_columns, dropna=False
    ):
        for variable, label in PARTNER_ITEMS.items():
            valid = group[variable].isin([1, 2, 3])
            n_valid = int(valid.sum())
            n_very_important = int((group[variable] == 1).sum())
            country_year_generation_rows.append(
                {
                    "COUNTRY_ALPHA": country,
                    "survey_year": year,
                    "Generation": generation,
                    "variable": variable,
                    "partner_expectation": label,
                    "valid_responses": n_valid,
                    "very_important_responses": n_very_important,
                    "very_important_percent": (
                        n_very_important / n_valid * 100 if n_valid else pd.NA
                    ),
                }
            )

    country_year_generation = pd.DataFrame(country_year_generation_rows)
    country_year_generation.to_csv(
        output_dir / "04_partner_expectations_by_country_year_generation.csv",
        index=False,
    )

    # 4. Deduplicate World Bank indicators to one row per country-year.
    wb_columns = [
        "COUNTRY_ALPHA",
        "S020",
        *WORLD_BANK_INDICATORS.keys(),
    ]
    wb = df[wb_columns].drop_duplicates(
        subset=["COUNTRY_ALPHA", "S020"]
    ).copy()
    wb = wb.rename(columns={"S020": "survey_year"})
    wb.to_csv(
        output_dir / "05_world_bank_indicator_country_year.csv",
        index=False,
    )

    coverage_rows = []
    for variable, label in WORLD_BANK_INDICATORS.items():
        values = pd.to_numeric(wb[variable], errors="coerce")
        coverage_rows.append(
            {
                "indicator": variable,
                "indicator_label": label,
                "country_year_records": len(wb),
                "available_records": int(values.notna().sum()),
                "missing_records": int(values.isna().sum()),
                "available_percent": (
                    values.notna().mean() * 100 if len(values) else 0
                ),
            }
        )
    indicator_coverage = pd.DataFrame(coverage_rows)
    indicator_coverage.to_csv(
        output_dir / "06_indicator_coverage.csv", index=False
    )

    # 5. Add country-year indicator context to the country-year-generation
    #    partner results. These rows are descriptive observations, not
    #    independent country-level samples.
    contextual = country_year_generation.merge(
        wb,
        on=["COUNTRY_ALPHA", "survey_year"],
        how="left",
        validate="many_to_one",
    )
    contextual.to_csv(
        output_dir / "07_partner_expectations_indicator_context.csv",
        index=False,
    )

    # 6. Figure: adult respondent records by generation.
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.bar(
        generation_counts["Generation"],
        generation_counts["adult_respondent_records"],
    )
    ax.set_title("Adult Respondent Records by Generation")
    ax.set_xlabel("Generation")
    ax.set_ylabel("Respondent records")
    ax.tick_params(axis="x", rotation=15)
    for i, value in enumerate(generation_counts["adult_respondent_records"]):
        ax.text(i, value, f"{value:,}", ha="center", va="bottom", fontsize=9)
    fig.tight_layout()
    fig.savefig(output_dir / "08_generation_counts.png", dpi=200)
    plt.close(fig)

    # 7. Figure: percentage saying each factor is very important.
    plot_data = partner_by_generation.pivot(
        index="partner_expectation",
        columns="Generation",
        values="very_important_percent",
    ).reindex(columns=GENERATION_ORDER)
    fig, ax = plt.subplots(figsize=(12, 6.5))
    plot_data.plot(kind="bar", ax=ax)
    ax.set_title(
        "Partner Expectations by Generation: "
        "Percentage Selecting 'Very Important'"
    )
    ax.set_xlabel("Partner expectation")
    ax.set_ylabel("Valid responses selecting 'Very important' (%)")
    ax.set_ylim(0, 100)
    ax.legend(title="Generation")
    ax.tick_params(axis="x", rotation=25)
    fig.tight_layout()
    fig.savefig(
        output_dir / "09_partner_expectations_by_generation.png", dpi=200
    )
    plt.close(fig)

    # 8. Figure: World Bank indicator trends using country-year rows.
    #    For each survey year, take the unweighted mean across available
    #    country/economy records. This is not a population-weighted world mean.
    wb_trends = wb.groupby("survey_year", as_index=False)[
        list(WORLD_BANK_INDICATORS.keys())
    ].mean(numeric_only=True)
    fig, axes = plt.subplots(3, 1, figsize=(10, 10), sharex=True)
    for ax, (variable, label) in zip(
        axes, WORLD_BANK_INDICATORS.items()
    ):
        ax.plot(
            wb_trends["survey_year"],
            wb_trends[variable],
            marker="o",
            markersize=3,
        )
        ax.set_title(label)
        ax.set_ylabel(label)
        ax.grid(True, alpha=0.25)
    axes[-1].set_xlabel("WVS survey year")
    fig.suptitle(
        "World Bank Indicator Context Across WVS Survey Years\n"
        "(unweighted mean across available country-year records)",
        y=1.01,
    )
    fig.tight_layout()
    fig.savefig(
        output_dir / "10_world_bank_indicator_trends.png",
        dpi=200,
        bbox_inches="tight",
    )
    plt.close(fig)

    print("\nAnalysis completed successfully.")
    print(f"Input rows: {len(df):,}")
    print(f"Adult respondent records analysed: {len(adults):,}")
    print(f"Distinct country-year combinations: {len(country_years):,}")
    print(f"Results saved in: {output_dir}")
    print("\nMain output files:")
    for filename in [
        "01_integrated_dataset_overview.txt",
        "02_generation_counts.csv",
        "03_partner_expectations_by_generation.csv",
        "04_partner_expectations_by_country_year_generation.csv",
        "05_world_bank_indicator_country_year.csv",
        "06_indicator_coverage.csv",
        "07_partner_expectations_indicator_context.csv",
        "08_generation_counts.png",
        "09_partner_expectations_by_generation.png",
        "10_world_bank_indicator_trends.png",
    ]:
        print(f" - {filename}")


if __name__ == "__main__":
    main()
