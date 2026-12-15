"""
Create a three-panel time-series visualization for World Bank indicators.

The script uses the World aggregate (ISO-3 code WLD), if present, rather
than averaging countries and regional aggregates together.

Input:
    Python_Scripts/External_Data/world_bank_country_year_indicators_1981_2022.csv

Output:
    Python_Scripts/External_Data/profile_results/09_world_indicator_trends.png

Run from the Assessment 2 project root:
    python3 Python_Scripts/04_visualize_world_indicator_trends.py
"""

from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt

INPUT_FILE_NAME = "world_bank_country_year_indicators_1981_2022.csv"

INDICATORS = [
    ("gdp_per_capita_current_usd", "GDP per capita (current US$)", "US$"),
    ("youth_unemployment_percent", "Youth unemployment (ages 15–24)", "%"),
    ("fertility_rate_births_per_woman", "Fertility rate (births per woman)", "Births per woman"),
]


def find_input_file():
    script_dir = Path(__file__).resolve().parent
    candidates = [
        script_dir / "External_Data" / INPUT_FILE_NAME,
        script_dir.parent / "Python_Scripts" / "External_Data" / INPUT_FILE_NAME,
        Path.cwd() / "Python_Scripts" / "External_Data" / INPUT_FILE_NAME,
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"Could not find {INPUT_FILE_NAME} in Python_Scripts/External_Data/."
    )


def main():
    input_file = find_input_file()
    output_dir = input_file.parent / "profile_results"
    output_dir.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(input_file)

    required = {"country_iso3", "country_name", "year"} | {
        column for column, _, _ in INDICATORS
    }
    missing_columns = required - set(df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {sorted(missing_columns)}")

    # Use the World Bank's World aggregate, not a simple average of countries.
    world = df[df["country_iso3"].astype(str).str.upper() == "WLD"].copy()
    if world.empty:
        world = df[df["country_name"].astype(str).str.strip().str.lower() == "world"].copy()

    if world.empty:
        examples = (
            df[["country_iso3", "country_name"]]
            .drop_duplicates()
            .head(20)
            .to_string(index=False)
        )
        raise ValueError(
            "The dataset does not contain a World aggregate (WLD / World). "
            "To avoid creating a misleading average across countries and "
            "regional aggregates, this script stopped. Some available entries:\n"
            + examples
        )

    world["year"] = pd.to_numeric(world["year"], errors="coerce")
    world = world.sort_values("year")

    if world["year"].duplicated().any():
        raise ValueError(
            "More than one World record exists for at least one year. "
            "Please inspect the source before plotting."
        )

    fig, axes = plt.subplots(3, 1, figsize=(11, 10), sharex=True)

    for ax, (column, title, unit) in zip(axes, INDICATORS):
        world[column] = pd.to_numeric(world[column], errors="coerce")
        series = world[["year", column]].dropna()

        if series.empty:
            ax.set_title(f"{title} — no available World observations")
            ax.set_ylabel(unit)
            ax.grid(axis="y", linestyle="--", alpha=0.3)
            continue

        ax.plot(series["year"], series[column], marker="o", markersize=2.5)
        ax.set_title(title, loc="left", fontsize=11)
        ax.set_ylabel(unit)
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        ax.margins(x=0.02)

        ax.text(
            0.99, 0.92,
            f"{len(series)} annual observations",
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=8
        )

    axes[-1].set_xlabel("Year")
    axes[-1].set_xlim(1981, 2022)
    fig.suptitle(
        "World Trends in Economic and Demographic Indicators, 1981–2022",
        fontsize=14,
        y=0.995
    )
    fig.text(
        0.5,
        0.012,
        "Source: World Bank country-year indicator dataset. "
        "World aggregate series; missing years are omitted, not imputed. "
        "GDP per capita is in current US dollars (not inflation-adjusted).",
        ha="center",
        fontsize=8,
        wrap=True
    )
    fig.tight_layout(rect=[0, 0.045, 1, 0.97])

    output_file = output_dir / "09_world_indicator_trends.png"
    fig.savefig(output_file, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print("World indicator trend visualization created.")
    print(f"World records found: {len(world)}")
    print(f"Output: {output_file}")
    for column, title, _ in INDICATORS:
        count = int(pd.to_numeric(world[column], errors="coerce").notna().sum())
        print(f"{title}: {count} available annual observations")


if __name__ == "__main__":
    main()
