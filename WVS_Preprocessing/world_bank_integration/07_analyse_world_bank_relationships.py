"""
07_analyse_world_bank_relationships.py

Analyse associations between World Bank country-year indicators and WVS
relationship/family attitudes in the integrated dataset. The main focus is
on family importance (A001) and attitudes to premarital sex (F135A), which
have broader country-year coverage. Marriage-expectation items are retained
but explicitly flagged as exploratory where sample sizes are small.

WVS attitude variables included (all are present in the integrated CSV):
- A001: importance of family in the respondent's life (1 very important
  to 4 not at all important).
- D027-D031 and D043: factors considered important for a successful
  marriage/partnership (1 very important, 2 rather important,
  3 not very important).
- F135A: justifiability of sex before marriage (1 never justifiable
  to 10 always justifiable).

World Bank indicators:
- GDP per capita (current US$)
- Youth unemployment (%)
- Fertility rate (births per woman)

Method:
- Restrict WVS respondents to adults (X003 >= 18).
- Use S018 (equilibrated weight-1000) where it is positive and valid.
- Calculate country-year and country-year-generation weighted attitude
  summaries. Keep unweighted valid respondent counts for transparency.
- Join one World Bank record per country-year.
- Calculate exploratory Spearman correlations across country-year summaries.

Important:
These are ecological, descriptive associations. Country-level indicators
do not measure an individual respondent's economic circumstances. The
analysis cannot establish causation. Several marriage-expectation items
were asked only in a small number of historical country-years, so their
correlations must be interpreted especially cautiously.
"""

from pathlib import Path
import argparse
import sys

import pandas as pd
import matplotlib.pyplot as plt


GENERATIONS = ["Baby Boomers", "Gen X", "Millennials", "Gen Z"]

ATTITUDES = {
    "A001": {
        "label": "Importance of family",
        "valid_codes": [1, 2, 3, 4],
        "code1_label": "Very important",
        "direction": "Lower scores mean family is considered more important.",
    },
    "D027": {
        "label": "Faithfulness for successful marriage/partnership",
        "valid_codes": [1, 2, 3],
        "code1_label": "Very important",
        "direction": "Lower scores mean greater importance.",
    },
    "D028": {
        "label": "Adequate income for successful marriage/partnership",
        "valid_codes": [1, 2, 3],
        "code1_label": "Very important",
        "direction": "Lower scores mean greater importance.",
    },
    "D029": {
        "label": "Same social background for successful marriage/partnership",
        "valid_codes": [1, 2, 3],
        "code1_label": "Very important",
        "direction": "Lower scores mean greater importance.",
    },
    "D030": {
        "label": "Respect and appreciation for successful marriage/partnership",
        "valid_codes": [1, 2, 3],
        "code1_label": "Very important",
        "direction": "Lower scores mean greater importance.",
    },
    "D031": {
        "label": "Shared religious beliefs for successful marriage/partnership",
        "valid_codes": [1, 2, 3],
        "code1_label": "Very important",
        "direction": "Lower scores mean greater importance.",
    },
    "D043": {
        "label": "Common tastes/interests for successful marriage/partnership",
        "valid_codes": [1, 2, 3],
        "code1_label": "Very important",
        "direction": "Lower scores mean greater importance.",
    },
    "F135A": {
        "label": "Justifiability of sex before marriage",
        "valid_codes": list(range(1, 11)),
        "code1_label": "Never justifiable",
        "direction": "Higher scores mean greater acceptance/justifiability.",
    },
}

INDICATORS = {
    "gdp_per_capita_current_usd": "GDP per capita (current US$)",
    "youth_unemployment_percent": "Youth unemployment (%)",
    "fertility_rate_births_per_woman": "Fertility rate (births per woman)",
}

BASE_COLUMNS = [
    "COUNTRY_ALPHA", "S020", "X003", "Generation", "S018",
    *ATTITUDES.keys(), *INDICATORS.keys()
]


def find_project_root():
    here = Path(__file__).resolve().parent
    # Standard layout: script lives in Project/Python_Scripts/.
    if here.name == "Python_Scripts":
        return here.parent
    for folder in [here, *here.parents]:
        if (folder / "External_Data").exists():
            return folder
    return Path.cwd().resolve()


def weighted_summary(group, variable, valid_codes):
    """Return weighted mean, weighted code-1 share, and respondent counts."""
    values = group[variable]
    valid_mask = values.isin(valid_codes)
    valid = group.loc[valid_mask, [variable, "S018"]].copy()
    valid["S018"] = pd.to_numeric(valid["S018"], errors="coerce")
    valid = valid.loc[valid["S018"].gt(0)]

    n_valid = int(valid_mask.sum())
    n_weighted_valid = len(valid)
    if valid.empty or valid["S018"].sum() <= 0:
        return {
            "valid_respondents": n_valid,
            "respondents_with_valid_weight": n_weighted_valid,
            "weighted_mean": pd.NA,
            "weighted_percent_code_1": pd.NA,
            "weight_sum": 0.0,
        }

    weights = valid["S018"]
    vals = valid[variable]
    weighted_mean = (vals * weights).sum() / weights.sum()
    weighted_code1 = (
        weights[vals.eq(1)].sum() / weights.sum() * 100
    )
    return {
        "valid_respondents": n_valid,
        "respondents_with_valid_weight": n_weighted_valid,
        "weighted_mean": weighted_mean,
        "weighted_percent_code_1": weighted_code1,
        "weight_sum": float(weights.sum()),
    }


def main():
    parser = argparse.ArgumentParser(
        description="Analyse World Bank context against WVS relationship attitudes."
    )
    parser.add_argument(
        "input_csv",
        nargs="?",
        help="Optional path to 01_WVS_Main_With_WorldBank.csv",
    )
    args = parser.parse_args()

    root = find_project_root()
    input_path = (
        Path(args.input_csv).expanduser()
        if args.input_csv
        else root / "External_Data" / "integration_results"
        / "01_WVS_Main_With_WorldBank.csv"
    )
    if input_path.parent.name == "integration_results":
        output_dir = input_path.parent.parent / "world_bank_insights"
    else:
        output_dir = root / "External_Data" / "world_bank_insights"
    output_dir.mkdir(parents=True, exist_ok=True)

    if not input_path.exists():
        print(f"ERROR: Cannot find integrated dataset: {input_path}")
        sys.exit(1)

    print("Reading integrated WVS + World Bank dataset...")
    df = pd.read_csv(input_path, usecols=lambda c: c in BASE_COLUMNS, low_memory=False)

    missing = [c for c in BASE_COLUMNS if c not in df.columns]
    if missing:
        print("ERROR: Missing required columns:", ", ".join(missing))
        sys.exit(1)

    numeric_columns = [
        "S020", "X003", "S018", *ATTITUDES.keys(), *INDICATORS.keys()
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    adults = df.loc[df["X003"].ge(18)].copy()
    adults = adults.loc[adults["COUNTRY_ALPHA"].notna() & adults["S020"].notna()]
    adults["Generation"] = adults["Generation"].fillna("Unknown")

    # One row per country-year for World Bank context.
    wb_columns = ["COUNTRY_ALPHA", "S020", *INDICATORS.keys()]
    wb = adults[wb_columns].drop_duplicates(["COUNTRY_ALPHA", "S020"]).copy()
    wb = wb.rename(columns={"S020": "survey_year"})

    # Summaries for all adults and separately for each generation.
    summary_rows = []
    grouping_specs = [("All adults", adults)]
    for generation in GENERATIONS:
        grouping_specs.append(
            (generation, adults.loc[adults["Generation"].eq(generation)])
        )

    for generation_label, frame in grouping_specs:
        for (country, year), group in frame.groupby(
            ["COUNTRY_ALPHA", "S020"], dropna=True
        ):
            for variable, metadata in ATTITUDES.items():
                result = weighted_summary(
                    group, variable, metadata["valid_codes"]
                )
                summary_rows.append({
                    "COUNTRY_ALPHA": country,
                    "survey_year": year,
                    "generation": generation_label,
                    "variable": variable,
                    "attitude": metadata["label"],
                    **result,
                })

    attitudes = pd.DataFrame(summary_rows)
    attitudes_with_context = attitudes.merge(
        wb,
        on=["COUNTRY_ALPHA", "survey_year"],
        how="left",
        validate="many_to_one",
    )
    attitudes_with_context.to_csv(
        output_dir / "01_wvs_attitudes_by_country_year_generation.csv",
        index=False,
    )

    # Indicator coverage for each WVS attitude variable, based on the
    # country-year observations where the attitude measure is available.
    coverage_rows = []
    for variable, metadata in ATTITUDES.items():
        subset = attitudes_with_context.loc[
            (attitudes_with_context["variable"] == variable)
            & (attitudes_with_context["generation"] == "All adults")
        ]
        for indicator, indicator_label in INDICATORS.items():
            n_total = int(subset["weighted_mean"].notna().sum())
            n_available = int(
                subset.loc[subset["weighted_mean"].notna(), indicator].notna().sum()
            )
            coverage_rows.append({
                "variable": variable,
                "attitude": metadata["label"],
                "indicator": indicator,
                "indicator_label": indicator_label,
                "country_years_with_attitude": n_total,
                "country_years_with_indicator": n_available,
            })
    pd.DataFrame(coverage_rows).to_csv(
        output_dir / "02_attitude_indicator_coverage.csv", index=False
    )

    # Spearman correlations are calculated separately for each generation
    # to avoid treating repeated generation rows as independent pooled data.
    correlation_rows = []
    for indicator, indicator_label in INDICATORS.items():
        for variable, metadata in ATTITUDES.items():
            for generation_label, _ in grouping_specs:
                subset = attitudes_with_context.loc[
                    (attitudes_with_context["variable"] == variable)
                    & (attitudes_with_context["generation"] == generation_label),
                    [indicator, "weighted_mean"],
                ].dropna()
                n = len(subset)
                rho = (
                    subset[indicator].corr(
                        subset["weighted_mean"], method="spearman"
                    )
                    if n >= 3 else pd.NA
                )
                correlation_rows.append({
                    "indicator": indicator,
                    "indicator_label": indicator_label,
                    "variable": variable,
                    "attitude": metadata["label"],
                    "generation": generation_label,
                    "country_year_observations": n,
                    "spearman_correlation": rho,
                    "sample_size_flag": (
                        "Primary descriptive evidence" if n >= 30
                        else "Exploratory only: fewer than 30 country-year observations"
                    ),
                    "interpretation_direction": metadata["direction"],
                })

    correlations = pd.DataFrame(correlation_rows)
    correlations.to_csv(
        output_dir / "03_world_bank_attitude_correlations.csv", index=False
    )

    # Overall-adult correlation heatmaps, with cell labels showing rho and n.
    for indicator, indicator_label in INDICATORS.items():
        subset = correlations.loc[
            (correlations["indicator"] == indicator)
            & (correlations["generation"] == "All adults")
        ].copy()
        subset = subset.set_index("attitude").reindex(
            [ATTITUDES[v]["label"] for v in ATTITUDES]
        )
        fig, ax = plt.subplots(figsize=(10, 6))
        values = pd.to_numeric(
            subset["spearman_correlation"], errors="coerce"
        ).to_numpy().reshape(-1, 1)
        image = ax.imshow(values, vmin=-1, vmax=1, aspect="auto")
        ax.set_yticks(range(len(subset.index)))
        ax.set_yticklabels(subset.index)
        ax.set_xticks([0])
        ax.set_xticklabels([indicator_label], rotation=15, ha="right")
        ax.set_title(
            f"Association Between {indicator_label} and WVS Attitudes\n"
            "(Spearman correlation across country-year observations)"
        )
        for i, (_, row) in enumerate(subset.iterrows()):
            rho = row["spearman_correlation"]
            n = row["country_year_observations"]
            label = f"n={n}" if pd.isna(rho) else f"ρ={rho:.2f}\\nn={n}"
            ax.text(0, i, label, ha="center", va="center", fontsize=9)
        fig.colorbar(image, ax=ax, label="Spearman correlation")
        fig.tight_layout()
        fig.savefig(
            output_dir / f"04_{indicator}_attitude_correlations.png",
            dpi=200,
        )
        plt.close(fig)

    # Readme explains definitions and limitations.
    lines = [
        "WORLD BANK INDICATORS AND WVS RELATIONSHIP ATTITUDES",
        "=" * 58,
        f"Input: {input_path}",
        f"Adult respondent records: {len(adults):,}",
        f"Country-year observations in World Bank table: {len(wb):,}",
        "",
        "WVS variables and coding:",
    ]
    for variable, metadata in ATTITUDES.items():
        lines.append(f"  {variable}: {metadata['label']}")
        lines.append(f"    Valid codes: {metadata['valid_codes']}")
        lines.append(f"    Direction: {metadata['direction']}")
    lines += [
        "",
        "World Bank indicators:",
        *[f"  {key}: {value}" for key, value in INDICATORS.items()],
        "",
        "Method:",
        "  Adult respondents only (X003 >= 18). Country-year and",
        "  country-year-generation summaries use positive S018",
        "  equilibrated weights. Unweighted valid respondent counts",
        "  are retained. Spearman correlations are calculated across",
        "  country-year summaries, separately by generation and for",
        "  all adults.",
        "",
        "Limitations:",
        "  These are ecological associations, not individual-level effects.",
        "  They do not establish causation. GDP, unemployment and fertility",
        "  describe country-year context, not each respondent's personal",
        "  income, employment status or family circumstances.",
        "  The marriage/partnership expectation items may be available only",
        "  in a small number of historical country-years. Check n in every",
        "  correlation row before interpreting it.",
        "  Correlations with fewer than 30 country-year observations are",
        "  labelled exploratory only and should not support strong conclusions.",
        "  In this dataset, D027-D043 have only 11 country-years. Youth",
        "  unemployment has only one available country-year for these items,",
        "  so those specific correlations are not interpretable.",
        "  WVS is repeated cross-sectional data, not a panel following",
        "  the same people over time.",
    ]
    (output_dir / "05_analysis_notes.txt").write_text(
        "\n".join(lines) + "\n", encoding="utf-8"
    )

    print("\nAnalysis completed.")
    print(f"Adult respondent records: {len(adults):,}")
    print(f"Country-year World Bank records: {len(wb):,}")
    print(f"Results saved to: {output_dir}")
    print("\nOpen these files first:")
    print(" - 02_attitude_indicator_coverage.csv")
    print(" - 03_world_bank_attitude_correlations.csv")
    print(" - 05_analysis_notes.txt")
    print("\nAlways check country-year observation counts (n) before interpreting correlations.")


if __name__ == "__main__":
    main()
