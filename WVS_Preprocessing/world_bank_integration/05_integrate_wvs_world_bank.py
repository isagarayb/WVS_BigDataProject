"""
Integrate the weighted WVS main dataset with World Bank indicators.

Join key:
    WVS: COUNTRY_ALPHA + S020 (survey country code + survey year)
    World Bank: country_iso3 + year

The script performs a LEFT JOIN, so WVS respondents are not discarded when
a World Bank country-year match or indicator value is unavailable.

Expected inputs:
    WVS_Preprocessing/data_processed/WVS_Main_Four_Generations_Complete.csv
    WVS_Preprocessing/world_bank_integration/External_Data/world_bank_country_year_indicators_1981_2022.csv

Outputs in WVS_Preprocessing/world_bank_integration/External_Data/integration_results/:
    01_WVS_Main_With_WorldBank.csv
    02_country_year_match_summary.csv
    03_unmatched_WVS_country_years.csv
    04_indicator_availability_after_join.csv
    05_integration_validation.txt

Run from the repository root:
    python3 WVS_Preprocessing/world_bank_integration/05_integrate_wvs_world_bank.py
"""

from pathlib import Path
import pandas as pd

WVS_FILE = "WVS_Main_Four_Generations_Complete.csv"
WB_FILE = "world_bank_country_year_indicators_1981_2022.csv"

WVS_KEY = ["COUNTRY_ALPHA", "S020"]
WB_KEY = ["country_iso3", "year"]
INDICATORS = [
    "gdp_per_capita_current_usd",
    "youth_unemployment_percent",
    "fertility_rate_births_per_woman",
]


def find_input(name):
    script_dir = Path(__file__).resolve().parent
    if name == WVS_FILE:
        candidates = [
            script_dir.parent / "data_processed" / name,
            script_dir / "External_Data" / name,
        ]
    else:
        candidates = [
            script_dir / "External_Data" / name,
            Path.cwd() / "WVS_Preprocessing" / "world_bank_integration" / "External_Data" / name,
        ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        f"Could not find {name}. Check the documented WVS_Preprocessing input folders.\n"
        "Checked:\n" + "\n".join(str(p) for p in candidates)
    )


def main():
    wvs_path = find_input(WVS_FILE)
    wb_path = find_input(WB_FILE)
    output_dir = wvs_path.parent / "integration_results"
    output_dir.mkdir(parents=True, exist_ok=True)

    print("Reading WVS and World Bank files...")
    wvs = pd.read_csv(wvs_path, low_memory=False)
    wb = pd.read_csv(wb_path, low_memory=False)

    required_wvs = set(WVS_KEY + ["S007", "S018", "S021", "S002VS"])
    required_wb = set(WB_KEY + INDICATORS)
    missing_wvs = required_wvs - set(wvs.columns)
    missing_wb = required_wb - set(wb.columns)
    if missing_wvs:
        raise ValueError(f"WVS file is missing required columns: {sorted(missing_wvs)}")
    if missing_wb:
        raise ValueError(f"World Bank file is missing required columns: {sorted(missing_wb)}")

    # Standardize join keys without changing the source columns' meaning.
    wvs[WVS_KEY[0]] = wvs[WVS_KEY[0]].astype("string").str.strip().str.upper()
    wb[WB_KEY[0]] = wb[WB_KEY[0]].astype("string").str.strip().str.upper()
    wvs[WVS_KEY[1]] = pd.to_numeric(wvs[WVS_KEY[1]], errors="coerce").astype("Int64")
    wb[WB_KEY[1]] = pd.to_numeric(wb[WB_KEY[1]], errors="coerce").astype("Int64")

    # The World Bank source should have one row per ISO-3/year.
    duplicate_wb = int(wb.duplicated(WB_KEY).sum())
    if duplicate_wb:
        raise ValueError(
            f"World Bank file contains {duplicate_wb} duplicate country-year keys. "
            "Resolve these before joining to avoid multiplying WVS respondents."
        )

    original_rows = len(wvs)
    original_ids = wvs["S007"].copy()
    wvs_key_count = len(wvs[WVS_KEY].drop_duplicates())

    wb_for_join = wb[WB_KEY + INDICATORS].rename(
        columns={"country_iso3": "COUNTRY_ALPHA", "year": "S020"}
    )

    merged = wvs.merge(
        wb_for_join,
        on=WVS_KEY,
        how="left",
        indicator="_world_bank_match",
        validate="many_to_one",
    )

    # Validate that the left join retained every WVS respondent in original order.
    if len(merged) != original_rows:
        raise AssertionError(
            f"Row count changed: WVS={original_rows:,}, joined={len(merged):,}"
        )
    if not merged["S007"].equals(original_ids):
        raise AssertionError("Respondent IDs or row order changed during integration.")

    matched_mask = merged["_world_bank_match"].eq("both")
    matched_respondents = int(matched_mask.sum())
    unmatched_respondents = int((~matched_mask).sum())

    key_status = (
        wvs[WVS_KEY].drop_duplicates()
        .merge(
            wb_for_join[WVS_KEY].drop_duplicates(),
            on=WVS_KEY,
            how="left",
            indicator=True,
        )
        .sort_values(WVS_KEY)
    )
    key_status.to_csv(output_dir / "02_country_year_match_summary.csv", index=False)

    unmatched_keys = key_status[key_status["_merge"] == "left_only"].copy()
    unmatched_keys.to_csv(
        output_dir / "03_unmatched_WVS_country_years.csv", index=False
    )

    # Remove the technical merge indicator from the deliverable dataset.
    merged = merged.drop(columns=["_world_bank_match"])
    merged.to_csv(output_dir / "01_WVS_Main_With_WorldBank.csv", index=False)

    availability_rows = []
    for indicator in INDICATORS:
        values = pd.to_numeric(merged[indicator], errors="coerce")
        matched_values = values[matched_mask]
        availability_rows.append({
            "indicator": indicator,
            "WVS_respondents_with_country_year_match": matched_respondents,
            "non_missing_indicator_values_after_join": int(values.notna().sum()),
            "missing_indicator_values_after_join": int(values.isna().sum()),
            "non_missing_percent_of_all_WVS_respondents": round(values.notna().mean() * 100, 2),
            "non_missing_percent_among_matched_respondents": round(
                matched_values.notna().mean() * 100, 2
            ) if len(matched_values) else 0.0,
        })
    availability = pd.DataFrame(availability_rows)
    availability.to_csv(
        output_dir / "04_indicator_availability_after_join.csv", index=False
    )

    # A compact text audit for the report and team.
    years = sorted(wvs["S020"].dropna().astype(int).unique().tolist())
    unmatched_text = (
        unmatched_keys[WVS_KEY].to_string(index=False)
        if not unmatched_keys.empty else "None"
    )
    validation = [
        "WVS–WORLD BANK INTEGRATION VALIDATION",
        "=" * 40,
        f"WVS input rows: {original_rows:,}",
        f"Joined output rows: {len(merged):,}",
        f"WVS distinct country-year combinations: {wvs_key_count:,}",
        f"Matched WVS respondents: {matched_respondents:,}",
        f"Unmatched WVS respondents: {unmatched_respondents:,}",
        f"Matched respondent percentage: {matched_respondents / original_rows * 100:.2f}%",
        f"World Bank duplicate country-year keys: {duplicate_wb}",
        f"WVS survey-year range: {min(years)}–{max(years)}",
        f"Unmatched WVS country-year combinations: {len(unmatched_keys)}",
        "",
        "Unmatched country-year combinations:",
        unmatched_text,
        "",
        "Validation: WVS row count and S007 respondent IDs/order were preserved.",
        "Join type: LEFT JOIN on standardized ISO-3 country code and survey year.",
        "Missing World Bank values were retained as missing; no imputation was performed.",
        "S018 survey weights were retained from the WVS input and not modified.",
    ]
    (output_dir / "05_integration_validation.txt").write_text(
        "\n".join(validation), encoding="utf-8"
    )

    print("\nINTEGRATION COMPLETED")
    print(f"WVS rows: {original_rows:,}")
    print(f"Output rows: {len(merged):,}")
    print(f"Matched respondents: {matched_respondents:,} "
          f"({matched_respondents / original_rows * 100:.2f}%)")
    print(f"Unmatched respondents: {unmatched_respondents:,}")
    print(f"Unmatched country-year combinations: {len(unmatched_keys)}")
    print(f"Results saved to: {output_dir}")
    print("\nIndicator availability:")
    print(availability.to_string(index=False))


if __name__ == "__main__":
    main()
