# Different Generations, Different Views on Love?
## World Values Survey Big Data Project

### 1. Project Overview

This project explores differences and similarities in attitudes towards family, relationships and partner expectations across generations and countries, using the **World Values Survey (WVS) Time Series 1981–2022, Version 5.0**.

The project combines data exploration, preprocessing, data management, weighted analysis, clustering, experimental synthetic-data generation and contextual integration with World Bank indicators.

The objective is to build an end-to-end data workflow that transforms survey data into structured analytical datasets and supports the investigation of generational and cross-country patterns.

### 2. Project Components

The repository brings together three main workstreams:

- **Data Exploration:** Initial dataset profiling, variable coverage analysis and exploration of partner-expectation variables.
- **Data Architecture:** Database schema design, SQL data loading and validation, weighted views, and country and age-group comparisons.
- **WVS Preprocessing and Analytics:** Data preparation, weight auditing, weighted country-generation profiles, clustering experiments, validation and experimental synthetic respondent generation.
- **World Bank Integration:** Collection of external country-year indicators, integration with WVS data and exploratory contextual analysis.

### 3. Repository Structure

```text
WVS_BigDataProject/
│
├── Data Exploration/
│   └── 01_Python_Scripts/
│       └── Dataset profiling and exploratory analysis
│
├── Data Architecture/
│   ├── data/
│   ├── documentation/
│   ├── results/
│   └── sql/
│
├── WVS_Preprocessing/
│   ├── data_original/
│   ├── data_processed/
│   ├── data_analytical/
│   ├── reports/
│   ├── scripts/
│   ├── weight_incorporation_preprocessing/
│   ├── world_bank_integration/
│   └── requirements.txt
│
└── README.md
```

### 4. Data Sources

**World Values Survey**

The primary source is the World Values Survey Time Series 1981–2022, Version 5.0.

The original CSV is:

`WVS_Time_Series_1981-2022_csv_v5_0.csv`

It is intentionally excluded from Git version control because of its size. Obtain the dataset from the official World Values Survey data repository and place it in:

`WVS_Preprocessing/data_original/`

The project also includes processed WVS datasets, analytical profiles, clustering results and validation outputs.

**World Bank**

The project uses country-year indicators including GDP per capita, youth unemployment and fertility rate. These are integrated with WVS observations to provide additional country-level context.

See `WVS_Preprocessing/world_bank_integration/README.md` for the detailed integration workflow.

### 5. Environment Setup

Python 3 is required.

From the repository root, install the project dependencies:

```bash
python3 -m pip install -r WVS_Preprocessing/requirements.txt
python3 -m pip install -r WVS_Preprocessing/world_bank_integration/requirements.txt
```

The project uses libraries including:

- pandas and NumPy for data manipulation.
- SciPy and scikit-learn for statistical analysis and clustering.
- Matplotlib for visualizations.
- psycopg for PostgreSQL connectivity.
- requests for World Bank API access.

### 6. Main Workflows

**A. Data Exploration**

The scripts in `Data Exploration/01_Python_Scripts/` profile the original dataset, examine variable coverage and investigate partner-expectation responses.

**B. Data Architecture and SQL**

The `Data Architecture/sql/` folder contains SQL scripts for schema creation, table setup, data import, validation, weighted views and comparative analysis.

The accompanying `documentation/` folder contains the database schema and pipeline diagrams. SQL execution requires a configured PostgreSQL database and the corresponding input datasets.

**C. WVS Preprocessing and Weighted Analysis**

The `WVS_Preprocessing/scripts/` folder contains the initial processing and descriptive-analysis scripts.

The `weight_incorporation_preprocessing/` folder contains scripts for auditing and incorporating survey weights.

The `data_analytical/` folder contains the analytical workflow, including:

1. Construction and auditing of the analytical base.
2. Weighted country-generation profile creation.
3. Profile coverage and reliability validation.
4. Clustering dataset preparation and hierarchical clustering.
5. Generation-specific clustering and comparison experiments.
6. Experimental synthetic respondent generation and validation.

**D. World Bank Integration**

The World Bank workflow is documented separately in:

`WVS_Preprocessing/world_bank_integration/README.md`

It describes the scripts, execution order, external data requirements and interpretation cautions.

### 7. Analytical Outputs

The repository includes:

- Processed WVS datasets and data dictionaries.
- Weighted profile datasets and reliability diagnostics.
- Clustering assignments, comparison tables and visualizations.
- Synthetic respondent data and validation diagnostics.
- World Bank integration datasets and country-level contextual analysis.
- SQL-generated weighted comparison results.

The synthetic respondent dataset is an **experimental extension**. It is not original WVS survey data and should not be interpreted as additional observed respondents.

### 8. Important Methodological Considerations

- Survey weights must be interpreted according to their formal WVS definitions and intended use.
- Country-generation profiles are aggregated analytical units; their results should not be interpreted as individual-level relationships.
- Clustering results describe similarities in the selected profile features and do not establish causal or cultural explanations.
- Synthetic data approximates selected distributions and does not reproduce the original survey responses.
- World Bank indicators represent country-year context, not individual respondent characteristics.
- Associations between contextual indicators and survey attitudes are descriptive and do not establish causation.

### 9. Reproducibility and Data Handling

The original WVS dataset is excluded from Git because of its size. Users must obtain it separately and place it in the specified input directory before running workflows that require it.

Processed datasets and analytical outputs are included where available. Some workflows depend on outputs generated by earlier scripts, so execution should follow the relevant workflow documentation.

The project contains both Python and SQL components. Reproducing the complete pipeline requires the appropriate Python environment, PostgreSQL configuration and source datasets.

### 10. Project Scope

This repository contains the technical implementation and supporting outputs for the Big Data project. Research findings, interpretation, legal considerations and final conclusions should be read alongside the accompanying project report.