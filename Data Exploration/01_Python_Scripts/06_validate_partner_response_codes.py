#!/usr/bin/env python3
"""
WVS partner-expectations response-code validation.

Checks exact response-code frequencies for D027-D031 and D043 among adults
in the 11 country-wave combinations previously identified as having usable
responses. Adult eligibility is based ONLY on reported age X003 >= 18.
Birth year X002 is used only to classify the four generations.

Run:
 python wvs_partner_response_validation.py "WVS_Time_Series_1981-2022_csv_v5_0.csv"
"""

import argparse
import csv
from collections import Counter
from pathlib import Path
import pandas as pd

COUNTRIES = {
    "ARG": 1991, "CHE": 1989, "CHL": 1990, "CHN": 1990,
    "ESP": 1990, "IND": 1990, "JPN": 1990, "KOR": 1990,
    "MEX": 1990, "NGA": 1990, "RUS": 1990,
}
ITEMS = ["D027", "D028", "D029", "D030", "D031", "D043"]
GENERATION_RANGES = {
    "Baby Boomer": (1946, 1964),
    "Generation X": (1965, 1980),
    "Millennial": (1981, 1996),
    "Gen Z": (1997, 2012),
}
GENS = list(GENERATION_RANGES)

def generation(birth, age):
    if pd.isna(age) or age < 0:
        return "Age unavailable"
    if age < 18:
        return "Under 18"
    if pd.isna(birth) or birth < 1900 or birth > 2022:
        return "Birth year unavailable/invalid"
    y = int(birth)
    for name, (lo, hi) in GENERATION_RANGES.items():
        if lo <= y <= hi:
            return name
    return "Other cohort"

def detect_format(path):
    encodings = ["utf-8-sig", "utf-8", "cp1252", "latin-1"]
    sample = None
    encoding = None
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc, newline="") as f:
                sample = f.read(100_000)
            encoding = enc
            break
        except UnicodeDecodeError:
            pass
    if sample is None:
        raise RuntimeError("Could not read CSV using common encodings.")
    try:
        delimiter = csv.Sniffer().sniff(sample[:20_000], delimiters=",;\t|").delimiter
    except csv.Error:
        delimiter = ","
    return encoding, delimiter

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    parser.add_argument("--chunksize", type=int, default=50_000)
    args = parser.parse_args()

    source = Path(args.csv_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(source)

    outdir = source.parent / "wvs_partner_response_validation"
    outdir.mkdir(exist_ok=True)

    encoding, delimiter = detect_format(source)
    columns = ["COUNTRY_ALPHA", "S002VS", "S020", "X002", "X003"] + ITEMS
    header = pd.read_csv(source, sep=delimiter, encoding=encoding, nrows=0).columns.tolist()
    missing = [c for c in columns if c not in header]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))

    # Exact response-code counts, by country, survey year, generation, item.
    counts = Counter()
    adult_n = Counter()
    total_rows = 0

    reader = pd.read_csv(
        source, sep=delimiter, encoding=encoding, dtype=str, usecols=columns,
        chunksize=args.chunksize, keep_default_na=True, na_values=["", " "],
        on_bad_lines="warn"
    )

    for chunk_no, chunk in enumerate(reader, start=1):
        total_rows += len(chunk)
        for col in columns:
            chunk[col] = chunk[col].astype("string").str.strip()

        country = chunk["COUNTRY_ALPHA"].fillna("").astype(str)
        wave = pd.to_numeric(chunk["S002VS"], errors="coerce")
        year = pd.to_numeric(chunk["S020"], errors="coerce")
        age = pd.to_numeric(chunk["X003"], errors="coerce")
        birth = pd.to_numeric(chunk["X002"], errors="coerce")

        # Keep only the agreed country-year pairs, Wave 2, and adult respondents.
        expected_year = country.map(COUNTRIES)
        mask = (
            country.isin(COUNTRIES)
            & wave.eq(2)
            & year.eq(expected_year)
            & age.ge(18)
        )
        if not mask.any():
            continue

        frame = pd.DataFrame({
            "country": country[mask],
            "year": year[mask],
            "generation": [
                generation(b, a) for b, a in zip(birth[mask].tolist(), age[mask].tolist())
            ],
        }, index=chunk.index[mask])
        frame = frame[frame["generation"].isin(GENS)]

        for (ctry, yr, gen), idx in frame.groupby(
            ["country", "year", "generation"], sort=False
        ).groups.items():
            group_key = (ctry, int(yr) if pd.notna(yr) else None, gen)
            adult_n[group_key] += len(idx)
            for item in ITEMS:
                vals = chunk.loc[idx, item].fillna("<BLANK>").astype(str)
                for code, n in vals.value_counts().items():
                    counts[group_key + (item, code)] += int(n)

        if chunk_no % 10 == 0:
            print(f"Processed {total_rows:,} rows...")

    # Detailed frequencies including every observed code.
    rows = []
    for key, n in sorted(adult_n.items(), key=lambda x: str(x[0])):
        ctry, yr, gen = key
        for item in ITEMS:
            item_codes = {
                code: count for (c, y, g, v, code), count in counts.items()
                if (c, y, g, v) == (ctry, yr, gen, item)
            }
            if not item_codes:
                item_codes = {"<BLANK>": 0}
            for code, count in sorted(item_codes.items(), key=lambda x: x[0]):
                if code == "<BLANK>":
                    label = "Blank"
                elif code.startswith("-"):
                    label = "Negative/special code (check codebook)"
                else:
                    label = {
                        "1": "Very important (expected codebook label)",
                        "2": "Rather important (expected codebook label)",
                        "3": "Not very important (expected codebook label)",
                    }.get(code, "Unexpected/nonstandard positive code — investigate")
                rows.append({
                    "country_alpha": ctry,
                    "survey_year": yr,
                    "generation": gen,
                    "variable": item,
                    "response_code": code,
                    "provisional_label": label,
                    "count": count,
                    "percent_of_adult_generation_group": round(100*count/n, 2) if n else 0,
                    "adult_generation_group_n": n,
                })

    detail = pd.DataFrame(rows)
    detail.to_csv(outdir / "partner_item_response_code_frequencies.csv", index=False)

    # Summary: counts and rates for expected codes 1,2,3 and all special values.
    summary_rows = []
    for item in ITEMS:
        for gen in GENS:
            sub = detail[(detail.variable == item) & (detail.generation == gen)]
            total = int(sub.drop_duplicates(
                ["country_alpha", "survey_year", "generation"]
            )["adult_generation_group_n"].sum())
            code_counts = {
                str(code): int(sub.loc[sub.response_code.astype(str) == str(code), "count"].sum())
                for code in [1, 2, 3, -1, -2, -4, -5]
            }
            blanks = int(sub.loc[sub.response_code == "<BLANK>", "count"].sum())
            positive_total = sum(code_counts[str(c)] for c in [1, 2, 3])
            unexpected = int(sub[
                sub.response_code.astype(str).str.match(r"^(?!-)(?!<BLANK>$)\d+$")
                & ~sub.response_code.astype(str).isin(["1", "2", "3"])
            ]["count"].sum())
            summary_rows.append({
                "variable": item,
                "generation": gen,
                "adult_n": total,
                "code_1_very_important_n": code_counts["1"],
                "code_2_rather_important_n": code_counts["2"],
                "code_3_not_very_important_n": code_counts["3"],
                "expected_scale_total_1_to_3": positive_total,
                "expected_scale_percent_of_adults": round(100*positive_total/total, 2) if total else 0,
                "dont_know_minus1_n": code_counts["-1"],
                "no_answer_minus2_n": code_counts["-2"],
                "not_asked_minus4_n": code_counts["-4"],
                "missing_unknown_minus5_n": code_counts["-5"],
                "blank_n": blanks,
                "other_positive_codes_n": unexpected,
            })
    pd.DataFrame(summary_rows).to_csv(
        outdir / "partner_item_response_code_summary.csv", index=False
    )

    # Country-level comparability: do any nonstandard positive codes appear?
    consistency = []
    for item in ITEMS:
        sub = detail[detail.variable == item]
        for ctry, grp in sub.groupby("country_alpha"):
            observed = sorted(set(
                grp.loc[grp.response_code.astype(str).str.match(r"^\d+$"),
                        "response_code"].astype(str)
            ))
            consistency.append({
                "country_alpha": ctry,
                "variable": item,
                "observed_nonnegative_codes": ", ".join(observed),
                "only_expected_codes_1_2_3": set(observed).issubset({"1", "2", "3"}),
                "unexpected_positive_codes": ", ".join(
                    c for c in observed if c not in {"1", "2", "3"}
                ),
            })
    pd.DataFrame(consistency).to_csv(
        outdir / "partner_item_country_code_consistency.csv", index=False
    )

    notes = [
        f"Source file: {source.name}",
        f"Rows scanned: {total_rows:,}",
        f"Countries included: {', '.join(COUNTRIES)}",
        "Wave filter: S002VS = 2.",
        "Adult eligibility: reported age X003 >= 18 only.",
        "Generation classification: X002 birth year only.",
        "No calculated age is used.",
        "Items: D027, D028, D029, D030, D031, D043.",
        "Expected codebook scale: 1 Very important; 2 Rather important; 3 Not very important.",
        "Special codes to check: -1 Don't know; -2 No answer; -4 Not asked; -5 Missing/Unknown.",
        "Labels are provisional and should be checked against the official WVS Variables Report V5.0.",
        "Any positive code outside 1, 2, 3 is flagged for investigation.",
        "Only the 11 specified country-year pairs in Wave 2 are included.",
    ]
    (outdir / "run_summary.txt").write_text("\n".join(notes), encoding="utf-8")

    print("\nResponse-code validation completed.")
    print(f"Rows scanned: {total_rows:,}")
    print(f"Output folder: {outdir}")
    

if __name__ == "__main__":
    main()
