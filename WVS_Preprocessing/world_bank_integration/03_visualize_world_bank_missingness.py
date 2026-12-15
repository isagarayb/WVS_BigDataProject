"""
Create a missing-data visualization for the three World Bank indicators.

Input:
    Python_Scripts/External_Data/profile_results/03_missing_values.csv

Output:
    Python_Scripts/External_Data/profile_results/08_indicator_missingness.png

Run from the Assessment 2 project root:
    python3 Python_Scripts/03_visualize_world_bank_missingness.py

This script uses the profiling output already created. It does not download
or rescan the original World Bank dataset.
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

TARGET_INDICATORS = {
    "gdp_per_capita_current_usd": "GDP per capita",
    "youth_unemployment_percent": "Youth unemployment",
    "fertility_rate_births_per_woman": "Fertility rate",
}


def find_missing_values_file():
    script_dir = Path(__file__).resolve().parent
    candidates = [
        script_dir / "External_Data" / "profile_results" / "03_missing_values.csv",
        script_dir.parent / "Python_Scripts" / "External_Data" / "profile_results" / "03_missing_values.csv",
        Path.cwd() / "Python_Scripts" / "External_Data" / "profile_results" / "03_missing_values.csv",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "Could not find 03_missing_values.csv. Expected it in "
        "Python_Scripts/External_Data/profile_results/."
    )


def main():
    input_file = find_missing_values_file()
    output_dir = input_file.parent
    data = pd.read_csv(input_file)

    required_columns = {"column", "missing_percent"}
    if not required_columns.issubset(data.columns):
        raise ValueError(
            f"Input must contain columns {sorted(required_columns)}. "
            f"Found: {list(data.columns)}"
        )

    selected = data[data["column"].isin(TARGET_INDICATORS)].copy()
    missing_names = set(TARGET_INDICATORS) - set(selected["column"])
    if missing_names:
        raise ValueError(f"Missing indicator rows in CSV: {sorted(missing_names)}")

    selected["label"] = selected["column"].map(TARGET_INDICATORS)
    selected = selected.set_index("label").loc[
        ["GDP per capita", "Youth unemployment", "Fertility rate"]
    ].reset_index()

    # Draw a horizontal bar chart with the actual missing percentages.
    fig, ax = plt.subplots(figsize=(9, 5.2))
    bars = ax.barh(
        selected["label"],
        selected["missing_percent"],
        height=0.55
    )
    ax.invert_yaxis()
    ax.set_title(
        "Missing Data Across World Bank Indicators",
        fontsize=14,
        pad=14
    )
    ax.set_xlabel("Missing observations (%)")
    ax.set_ylabel("")
    ax.set_xlim(0, max(40, float(selected["missing_percent"].max()) + 6))
    ax.grid(axis="x", linestyle="--", alpha=0.35)
    ax.set_axisbelow(True)

    for bar, value in zip(bars, selected["missing_percent"]):
        ax.text(
            value + 0.6,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.2f}%",
            va="center",
            fontsize=10
        )

    fig.text(
        0.5,
        0.015,
        "Source: World Bank country-year indicator dataset, 1981–2022. "
        "Percentages are calculated across all downloaded country/economy-year records.",
        ha="center",
        fontsize=8,
        wrap=True
    )
    fig.tight_layout(rect=[0, 0.07, 1, 1])

    output_file = output_dir / "08_indicator_missingness.png"
    fig.savefig(output_file, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print("Visualization created successfully.")
    print(f"Input:  {input_file}")
    print(f"Output: {output_file}")
    print("\nMissing percentages:")
    for _, row in selected.iterrows():
        print(f"  {row['label']}: {row['missing_percent']:.2f}%")


if __name__ == "__main__":
    main()
