"""
Download three World Bank indicators for 1981-2022.

Indicators:
- NY.GDP.PCAP.CD: GDP per capita (current US$)
- SL.UEM.1524.ZS: Unemployment, youth total (% of total labor force ages 15-24)
- SP.DYN.TFRT.IN: Fertility rate, total (births per woman)

The script saves one tidy CSV with one row per country-year.
It does not modify or require the WVS dataset.

Run:
    python3 01_download_world_bank_indicators.py

Install dependencies once:
    python3 -m pip install requests pandas
"""

from pathlib import Path
import time
import requests
import pandas as pd

START_YEAR = 1981
END_YEAR = 2022

INDICATORS = {
    "NY.GDP.PCAP.CD": "gdp_per_capita_current_usd",
    "SL.UEM.1524.ZS": "youth_unemployment_percent",
    "SP.DYN.TFRT.IN": "fertility_rate_births_per_woman",
}

BASE_URL = "https://api.worldbank.org/v2/country/all/indicator/{indicator}"


def fetch_indicator(indicator_code, output_column):
    records = []
    page = 1
    total_pages = 1

    while page <= total_pages:
        url = BASE_URL.format(indicator=indicator_code)
        params = {
            "date": f"{START_YEAR}:{END_YEAR}",
            "format": "json",
            "per_page": 20000,
            "page": page,
        }

        response = requests.get(url, params=params, timeout=180)
        response.raise_for_status()
        payload = response.json()

        if not isinstance(payload, list) or len(payload) < 2 or payload[1] is None:
            break

        metadata, observations = payload
        total_pages = int(metadata.get("pages", 1))

        for observation in observations:
            country = observation.get("country") or {}
            iso3 = observation.get("countryiso3code")
            year = observation.get("date")

            # Exclude regional/income aggregates; retain ISO-3 country records.
            if iso3 and len(iso3) == 3 and year:
                records.append({
                    "country_iso3": iso3,
                    "country_name": country.get("value"),
                    "year": int(year),
                    output_column: observation.get("value"),
                })

        page += 1
        time.sleep(0.1)

    return pd.DataFrame(records)


def main():
    output_dir = Path(__file__).resolve().parent / "External_Data"
    output_dir.mkdir(parents=True, exist_ok=True)

    combined = None

    for code, column in INDICATORS.items():
        print(f"Downloading {code}: {column}")
        current = fetch_indicator(code, column)

        if current.empty:
            print(f"WARNING: No observations returned for {code}.")
            continue

        print(f"  Retrieved {len(current):,} country-year observations.")

        if combined is None:
            combined = current
        else:
            combined = combined.merge(
                current,
                on=["country_iso3", "country_name", "year"],
                how="outer",
            )

    if combined is None or combined.empty:
        raise RuntimeError(
            "No data was downloaded. Check your internet connection and try again."
        )

    combined = combined.sort_values(
        ["country_iso3", "year"]
    ).reset_index(drop=True)

    output_file = output_dir / "world_bank_country_year_indicators_1981_2022.csv"
    combined.to_csv(output_file, index=False, encoding="utf-8")

    print("\nDownload complete.")
    print(f"Rows: {len(combined):,}")
    print(f"Countries: {combined['country_iso3'].nunique():,}")
    print(f"Years: {combined['year'].min()}-{combined['year'].max()}")
    print(f"Saved to: {output_file}")
    print("\nMissing values per indicator:")
    print(combined[list(INDICATORS.values())].isna().sum().to_string())


if __name__ == "__main__":
    main()
