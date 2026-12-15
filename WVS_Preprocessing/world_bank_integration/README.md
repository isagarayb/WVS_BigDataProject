# WVS + World Bank integration and analysis

This folder restores the World Bank contextual-analysis workflow in the existing group repository. It is designed to sit at `WVS_Preprocessing/world_bank_integration/`.

## Existing project inputs

The WVS respondent dataset is already stored in the repository at:

`WVS_Preprocessing/data_processed/WVS_Main_Four_Generations_Complete.csv`

The dataset includes `COUNTRY_ALPHA`, `S020`, `S007`, `S018`, `S021`, `S002VS`, the attitude variables, and `Generation`, which are required by the integration workflow. Do not copy another WVS file into this folder.

The World Bank API output is saved locally in this folder:

`WVS_Preprocessing/world_bank_integration/External_Data/world_bank_country_year_indicators_1981_2022.csv`

## Scripts and run order

Run commands from the **repository root** (`WVS_BigDataProject-1` in your local VS Code folder):

1. `python3 WVS_Preprocessing/world_bank_integration/01_download_world_bank_indicators.py` — downloads GDP per capita, youth unemployment (ages 15–24), and fertility rate for 1981–2022 from the World Bank API.
2. `python3 WVS_Preprocessing/world_bank_integration/02_profile_world_bank_data.py` — profiles missingness, coverage, duplicate keys and possible value issues.
3. `python3 WVS_Preprocessing/world_bank_integration/03_visualize_world_bank_missingness.py` — creates a missingness visual from Script 02 output.
4. `python3 WVS_Preprocessing/world_bank_integration/04_visualize_world_indicator_trends.py` — plots World Bank World aggregate trends where available.
5. `python3 WVS_Preprocessing/world_bank_integration/05_integrate_wvs_world_bank.py` — left-joins WVS respondents to World Bank country-year indicators; validates row count and respondent ID order. Reads the existing WVS file from `WVS_Preprocessing/data_processed/` and writes results under `External_Data/integration_results/` in this folder.
6. `python3 WVS_Preprocessing/world_bank_integration/06_analyse_integrated_dataset.py` — optional supporting overview and coverage checks. It is a baseline/QC step, not the main new contextual analysis.
7. `python3 WVS_Preprocessing/world_bank_integration/07_analyse_world_bank_relationships.py` — main contextual analysis. Calculates weighted country-year and country-year-generation summaries using positive `S018` values and exploratory Spearman associations.

If the World Bank indicator CSV already exists, Scripts 01–04 do not need to be rerun just to repeat integration and analysis. You can proceed with Script 05, then optionally 06, then 07.

## Install dependencies once

```bash
python3 -m pip install -r WVS_Preprocessing/world_bank_integration/requirements.txt
```

Dependencies: `pandas`, `matplotlib`, and `requests`.

## Output folders

All generated data and outputs are local under this folder's `External_Data/` directory:

- `profile_results/`
- `integration_results/`
- `analysis_results/`
- `world_bank_insights/`

Large downloaded data and generated outputs should generally remain local rather than being committed to GitHub. Keep scripts and documentation in GitHub; use the team's agreed data-sharing location for large datasets and results.

## Interpretation cautions

- World Bank indicators describe country-year context, not an individual respondent's personal income, employment or family circumstances.
- Associations are ecological/descriptive and do not establish causation.
- WVS is repeated cross-sectional data, not a panel following the same individuals.
- Partner-expectation items `D027`–`D031` and `D043` have limited country-year coverage; correlations based on small numbers of country-year observations are exploratory.
- The analysis script currently filters to positive `S018` values. Confirm the formal WVS definition and recommended use of `S018` from the official codebook before describing it as a particular weight type in the report.
