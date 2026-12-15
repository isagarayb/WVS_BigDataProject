"""
Create Figure 4.3: Country and Survey-Year Coverage of Partner-Expectation Variables.

This figure uses the 11 country-year combinations selected during Script 05
(country/year exploration). It does not need to read or rescan the original
1.285 GB WVS dataset.

Run:
    python3 07_create_partner_country_year_graph.py

Output:
    Figure_4_3_Partner_Expectation_Country_Year_Coverage.png
"""

import matplotlib.pyplot as plt
from pathlib import Path

# Country-year combinations identified by the Wave 2 country/year exploration.
countries = [
    "Switzerland",
    "Argentina",
    "Chile",
    "China",
    "Spain",
    "India",
    "Japan",
    "South Korea",
    "Mexico",
    "Nigeria",
    "Russia",
]

survey_years = [
    1989,  # Switzerland
    1991,  # Argentina
    1990,  # Chile
    1990,  # China
    1990,  # Spain
    1990,  # India
    1990,  # Japan
    1990,  # South Korea
    1990,  # Mexico
    1990,  # Nigeria
    1990,  # Russia
]


def main():
    output_dir = Path(__file__).resolve().parent
    output_file = output_dir / (
        "Figure_4_3_Partner_Expectation_Country_Year_Coverage.png"
    )

    fig, ax = plt.subplots(figsize=(9, 5.5))
    y_positions = list(range(len(countries)))

    ax.scatter(survey_years, y_positions, s=85)
    ax.set_yticks(y_positions)
    ax.set_yticklabels(countries)
    ax.invert_yaxis()
    ax.set_xticks([1989, 1990, 1991])
    ax.set_xlim(1988.6, 1991.4)
    ax.set_xlabel("Survey year")
    ax.set_title("Wave 2 Partner-Expectation Survey Coverage")
    ax.grid(axis="x", linestyle="--", alpha=0.5)
    ax.set_axisbelow(True)

    fig.text(
        0.01,
        0.01,
        "Source: World Values Survey Wave 2 country-year selection used in this project.",
        ha="left",
        fontsize=8,
    )

    plt.tight_layout(rect=[0, 0.04, 1, 1])
    fig.savefig(output_file, dpi=300, bbox_inches="tight")
    plt.close(fig)

    print(f"Graph saved to: {output_file}")


if __name__ == "__main__":
    main()
