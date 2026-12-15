#!/usr/bin/env python3
"""
Targeted WVS relationship-variable coverage analysis.

Uses reported age X003 >= 18 for adult eligibility and X002 only for generation.

Run:
 python wvs_relationship_coverage.py "WVS_Time_Series_1981-2022_csv_v5_0.csv"

Optional:
 python wvs_relationship_coverage.py "your_file.csv" --min-per-generation 30
"""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd

COUNTRY_COL = "COUNTRY_ALPHA"
WAVE_COL = "S002VS"
AGE_COL = "X003"
BIRTH_COL = "X002"

GENERATION_RANGES = {
    "Baby Boomer": (1946, 1964),
    "Generation X": (1965, 1980),
    "Millennial": (1981, 1996),
    "Gen Z": (1997, 2012),
}
GENERATIONS = list(GENERATION_RANGES)

# Relationship, marriage, family and partner-attitude variables from the team shortlist.
RELATIONSHIP_VARS = [
    "D003", "D004", "D005", "D006", "D007", "D008",
    "D017", "D018", "D019", "D022", "D023", "D024",
    "D027", "D028", "D029", "D030", "D031", "D038", "D043",
    "D058", "E019", "F135A", "F188", "F193", "F196",
    "X008", "X010", "X011A",
]

def generation(birth, age):
    if pd.isna(age) or age < 0:
        return "Age unavailable"
    if age < 18:
        return "Under 18"
    if pd.isna(birth) or birth < 0:
        return "Birth year unavailable"
    if birth < 1900 or birth > 2022:
        return "Birth year invalid"
    y = int(birth)
    for name, (lo, hi) in GENERATION_RANGES.items():
        if lo <= y <= hi:
            return name
    return "Other cohort"

def substantive(code):
    # Screening rule only. Check variable-specific response codes in the codebook.
    return code != "<BLANK>" and not code.startswith("-")

def detect_format(path):
    encodings = ("utf-8-sig", "utf-8", "cp1252", "latin-1")
    sample = None
    encoding = None
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc, newline="") as f:
                sample = f.read(100000)
            encoding = enc
            break
        except UnicodeDecodeError:
            continue
    if sample is None:
        raise RuntimeError("Could not detect a readable CSV encoding.")
    try:
        delimiter = csv.Sniffer().sniff(sample[:20000], delimiters=",;\t|").delimiter
    except csv.Error:
        delimiter = "," if sample.count(",") >= sample.count(";") else ";"
    return encoding, delimiter

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    parser.add_argument("--chunksize", type=int, default=50000)
    parser.add_argument("--min-per-generation", type=int, default=30)
    args = parser.parse_args()
    if args.min_per_generation < 1:
        parser.error("--min-per-generation must be at least 1")

    source = Path(args.csv_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"CSV not found: {source}")
    outdir = source.parent / "wvs_relationship_coverage"
    outdir.mkdir(exist_ok=True)

    encoding, delimiter = detect_format(source)
    needed = [COUNTRY_COL, WAVE_COL, AGE_COL, BIRTH_COL] + RELATIONSHIP_VARS
    header = pd.read_csv(source, sep=delimiter, encoding=encoding, nrows=0).columns.tolist()
    missing = [c for c in needed if c not in header]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))

    # Aggregate response codes by country-wave-generation-variable.
    counts = defaultdict(Counter)
    generation_n = defaultdict(Counter)
    total_rows = 0

    reader = pd.read_csv(
        source, sep=delimiter, encoding=encoding, dtype=str, usecols=needed,
        chunksize=args.chunksize, keep_default_na=True, na_values=["", " "],
        on_bad_lines="warn"
    )

    for chunk_no, chunk in enumerate(reader, start=1):
        total_rows += len(chunk)
        for col in needed:
            chunk[col] = chunk[col].astype("string").str.strip()

        age = pd.to_numeric(chunk[AGE_COL], errors="coerce")
        birth = pd.to_numeric(chunk[BIRTH_COL], errors="coerce")
        labels = [generation(b, a) for b, a in zip(birth.tolist(), age.tolist())]
        frame = pd.DataFrame({
            "country": chunk[COUNTRY_COL].fillna("<BLANK>").astype(str),
            "wave": chunk[WAVE_COL].fillna("<BLANK>").astype(str),
            "generation": labels,
        })

        adult_mask = frame["generation"].isin(GENERATIONS)
        adult_frame = frame.loc[adult_mask]
        for (country, wave, gen), idx in adult_frame.groupby(
            ["country", "wave", "generation"], sort=False
        ).groups.items():
            key = (country, wave)
            generation_n[key][gen] += len(idx)
            for var in RELATIONSHIP_VARS:
                vals = chunk.loc[idx, var].fillna("<BLANK>").astype(str)
                counts[(country, wave, gen, var)].update(vals.value_counts().to_dict())

        if chunk_no % 10 == 0:
            print(f"Processed {total_rows:,} rows...")

    # One row per country-wave-variable-generation, including all four generations
    # where that country-wave meets the sample threshold.
    qualifying = [
        key for key, gen_counts in generation_n.items()
        if all(gen_counts.get(g, 0) >= args.min_per_generation for g in GENERATIONS)
    ]

    detail_rows = []
    summary_acc = defaultdict(lambda: {
        "country_waves": 0, "adult_n": 0, "valid_n": 0,
        "generation_waves": 0, "generation_adult_n": 0,
        "generation_valid_n": 0
    })

    for country, wave in sorted(qualifying):
        gen_counts = generation_n[(country, wave)]
        for var in RELATIONSHIP_VARS:
            for gen in GENERATIONS:
                response_counts = counts[(country, wave, gen, var)]
                denominator = gen_counts.get(gen, 0)
                valid_n = sum(n for code, n in response_counts.items() if substantive(code))
                blank_n = response_counts.get("<BLANK>", 0)
                special_n = denominator - valid_n - blank_n
                detail_rows.append({
                    "country_alpha": country,
                    "wave": wave,
                    "variable": var,
                    "generation": gen,
                    "generation_respondents": denominator,
                    "preliminary_valid_responses": valid_n,
                    "negative_special_codes": special_n,
                    "blank_values": blank_n,
                    "preliminary_valid_percent_within_generation": round(100 * valid_n / denominator, 2) if denominator else 0,
                })
                acc = summary_acc[var]
                acc["generation_waves"] += 1
                acc["generation_adult_n"] += denominator
                acc["generation_valid_n"] += valid_n
            summary_acc[var]["country_waves"] += 1
            summary_acc[var]["adult_n"] += sum(gen_counts.get(g, 0) for g in GENERATIONS)
            summary_acc[var]["valid_n"] += sum(
                sum(n for code, n in counts[(country, wave, g, var)].items() if substantive(code))
                for g in GENERATIONS
            )

    detail = pd.DataFrame(detail_rows)
    detail.to_csv(outdir / "relationship_country_wave_generation_coverage.csv", index=False)

    summary_rows = []
    for var in RELATIONSHIP_VARS:
        x = summary_acc[var]
        summary_rows.append({
            "variable": var,
            "qualifying_country_wave_combinations": len(qualifying),
            "country_waves_with_any_valid_responses": (
                int(detail.loc[detail["variable"].eq(var)].groupby(
                    ["country_alpha", "wave"]
                )["preliminary_valid_responses"].sum().gt(0).sum()) if not detail.empty else 0
            ),
            "adult_respondents_in_qualifying_combinations": x["adult_n"],
            "preliminary_valid_responses": x["valid_n"],
            "preliminary_valid_percent": round(100*x["valid_n"]/x["adult_n"], 2) if x["adult_n"] else 0,
        })
    summary = pd.DataFrame(summary_rows).sort_values(
        ["preliminary_valid_percent", "country_waves_with_any_valid_responses"],
        ascending=False
    )
    summary.to_csv(outdir / "relationship_variable_summary.csv", index=False)

    # Find combinations that have valid responses for a variable in every generation.
    if not detail.empty:
        pivot = detail.pivot_table(
            index=["country_alpha", "wave", "variable"],
            columns="generation",
            values="preliminary_valid_responses",
            aggfunc="sum",
            fill_value=0
        ).reset_index()
        for g in GENERATIONS:
            if g not in pivot.columns:
                pivot[g] = 0
        pivot["all_four_generations_have_valid_responses"] = pivot[GENERATIONS].gt(0).all(axis=1)
        pivot.to_csv(outdir / "relationship_comparable_country_waves.csv", index=False)
    else:
        pd.DataFrame(columns=[
            "country_alpha", "wave", "variable", *GENERATIONS,
            "all_four_generations_have_valid_responses"
        ]).to_csv(outdir / "relationship_comparable_country_waves.csv", index=False)

    summary_text = [
        f"Source file: {source.name}",
        f"Rows scanned: {total_rows:,}",
        f"Relationship variables checked: {len(RELATIONSHIP_VARS)}",
        f"Minimum respondents per generation: {args.min_per_generation}",
        f"Country-wave combinations meeting threshold for all four generations: {len(qualifying)}",
        f"Adult eligibility: reported age X003 >= 18 only",
        "Generation classification: X002 birth year only",
        "No calculated age from S020 - X002 is used.",
        "Preliminary valid response rule: non-negative and nonblank.",
        "IMPORTANT: this is only a screening rule. Verify positive codes and question wording in the WVS codebook before final analysis.",
        "The output is restricted to country-wave combinations with at least the requested number of respondents in EACH of the four generations.",
    ]
    (outdir / "run_summary.txt").write_text("\n".join(summary_text), encoding="utf-8")

    print("\nCompleted relationship-variable coverage analysis.")
    print(f"Rows scanned: {total_rows:,}")
    print(f"Four-generation qualifying country-waves: {len(qualifying)}")
    print(f"Reports saved in: {outdir}")
    

if __name__ == "__main__":
    main()
