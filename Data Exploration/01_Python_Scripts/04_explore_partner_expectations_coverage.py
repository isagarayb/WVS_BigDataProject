#!/usr/bin/env python3
"""
WVS partner-expectations coverage analysis.

Purpose:
Find country-wave combinations where WVS partner/marriage expectation items
were asked and have usable adult responses, without requiring all four
generations to be present in every country-wave.

Age and cohort rules:
- X003 reported age >= 18 determines adult eligibility.
- X002 birth year determines generation only.

Run in VS Code terminal:
 python wvs_partner_expectations_coverage.py "WVS_Time_Series_1981-2022_csv_v5_0.csv"

Optional:
 python wvs_partner_expectations_coverage.py "your_file.csv" --min-per-generation 30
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

# Items specifically about characteristics of a successful marriage/partnership.
TARGET_VARS = ["D027", "D028", "D029", "D030", "D031", "D043"]

def get_generation(birth, age):
    if pd.isna(age) or age < 0:
        return "Age unavailable"
    if age < 18:
        return "Under 18"
    if pd.isna(birth) or birth < 0:
        return "Birth year unavailable"
    if birth < 1900 or birth > 2022:
        return "Birth year invalid"
    year = int(birth)
    for label, (start, end) in GENERATION_RANGES.items():
        if start <= year <= end:
            return label
    return "Other cohort"

def detect_format(path):
    encodings = ("utf-8-sig", "utf-8", "cp1252", "latin-1")
    sample = None
    encoding = None
    for candidate in encodings:
        try:
            with open(path, "r", encoding=candidate, newline="") as f:
                sample = f.read(100_000)
            encoding = candidate
            break
        except UnicodeDecodeError:
            continue
    if sample is None:
        raise RuntimeError("Could not read the CSV using common encodings.")
    try:
        delimiter = csv.Sniffer().sniff(
            sample[:20_000], delimiters=",;\t|"
        ).delimiter
    except csv.Error:
        delimiter = "," if sample.count(",") >= sample.count(";") else ";"
    return encoding, delimiter

def classify_code(code):
    """Broad screening only; verify item-specific codes in the WVS codebook."""
    if code == "<BLANK>":
        return "blank"
    if code.startswith("-"):
        return "negative_special"
    return "nonnegative_response"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path")
    parser.add_argument("--chunksize", type=int, default=50_000)
    parser.add_argument("--min-per-generation", type=int, default=30)
    args = parser.parse_args()
    if args.min_per_generation < 1:
        parser.error("--min-per-generation must be at least 1")

    source = Path(args.csv_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"CSV not found: {source}")
    outdir = source.parent / "wvs_partner_expectations_coverage"
    outdir.mkdir(parents=True, exist_ok=True)

    needed = [COUNTRY_COL, WAVE_COL, AGE_COL, BIRTH_COL] + TARGET_VARS
    encoding, delimiter = detect_format(source)
    header = pd.read_csv(source, sep=delimiter, encoding=encoding, nrows=0).columns.tolist()
    missing = [c for c in needed if c not in header]
    if missing:
        raise ValueError("Missing required columns: " + ", ".join(missing))

    # key = (country, wave, generation, variable)
    response_counts = defaultdict(Counter)
    generation_counts = defaultdict(Counter)
    total_rows = 0

    reader = pd.read_csv(
        source, sep=delimiter, encoding=encoding, dtype=str,
        usecols=needed, chunksize=args.chunksize,
        keep_default_na=True, na_values=["", " "], on_bad_lines="warn"
    )

    for chunk_no, chunk in enumerate(reader, start=1):
        total_rows += len(chunk)
        for col in needed:
            chunk[col] = chunk[col].astype("string").str.strip()

        age = pd.to_numeric(chunk[AGE_COL], errors="coerce")
        birth = pd.to_numeric(chunk[BIRTH_COL], errors="coerce")
        labels = [get_generation(b, a) for b, a in zip(birth.tolist(), age.tolist())]

        frame = pd.DataFrame({
            "country": chunk[COUNTRY_COL].fillna("<BLANK>").astype(str),
            "wave": chunk[WAVE_COL].fillna("<BLANK>").astype(str),
            "generation": labels,
        })
        adult = frame[frame["generation"].isin(GENERATIONS)]

        for (country, wave, gen), idx in adult.groupby(
            ["country", "wave", "generation"], sort=False
        ).groups.items():
            group_key = (country, wave)
            generation_counts[group_key][gen] += len(idx)
            for var in TARGET_VARS:
                vals = chunk.loc[idx, var].fillna("<BLANK>").astype(str)
                response_counts[(country, wave, gen, var)].update(
                    vals.value_counts().to_dict()
                )

        if chunk_no % 10 == 0:
            print(f"Processed {total_rows:,} rows...")

    # Detailed rows: one row per country-wave-generation-variable.
    detail_rows = []
    for (country, wave), gen_counter in sorted(generation_counts.items()):
        for var in TARGET_VARS:
            for gen in GENERATIONS:
                denom = gen_counter.get(gen, 0)
                codes = response_counts[(country, wave, gen, var)]
                nonnegative = sum(n for code, n in codes.items()
                                  if classify_code(code) == "nonnegative_response")
                negative = sum(n for code, n in codes.items()
                               if classify_code(code) == "negative_special")
                blank = codes.get("<BLANK>", 0)
                detail_rows.append({
                    "country_alpha": country,
                    "wave": wave,
                    "variable": var,
                    "generation": gen,
                    "adult_generation_n": denom,
                    "nonnegative_response_n": nonnegative,
                    "negative_special_code_n": negative,
                    "blank_n": blank,
                    "nonnegative_response_percent": round(100 * nonnegative / denom, 2) if denom else 0,
                    "generation_meets_minimum_n": denom >= args.min_per_generation,
                    "has_any_nonnegative_responses": nonnegative > 0,
                })

    detail = pd.DataFrame(detail_rows)
    detail.to_csv(
        outdir / "partner_expectations_country_wave_generation_detail.csv",
        index=False
    )

    # Summary per item, including coverage across all waves and availability by generation.
    summary_rows = []
    for var in TARGET_VARS:
        subset = detail[detail["variable"] == var]
        country_wave_groups = subset.groupby(["country_alpha", "wave"])
        any_valid_cw = int(
            country_wave_groups["nonnegative_response_n"].sum().gt(0).sum()
        )
        all_gen_valid_cw = 0
        gen_metrics = {}
        for gen in GENERATIONS:
            gs = subset[subset["generation"] == gen]
            gen_valid_cw = int(gs["nonnegative_response_n"].gt(0).sum())
            gen_min_cw = int(
                (gs["adult_generation_n"].ge(args.min_per_generation)
                 & gs["nonnegative_response_n"].gt(0)).sum()
            )
            gen_n = int(gs["adult_generation_n"].sum())
            gen_valid = int(gs["nonnegative_response_n"].sum())
            gen_metrics[f"{gen.lower().replace(' ', '_')}_country_waves_with_valid"] = gen_valid_cw
            gen_metrics[f"{gen.lower().replace(' ', '_')}_country_waves_min_n_and_valid"] = gen_min_cw
            gen_metrics[f"{gen.lower().replace(' ', '_')}_adult_n"] = gen_n
            gen_metrics[f"{gen.lower().replace(' ', '_')}_valid_n"] = gen_valid

        for _, group in country_wave_groups:
            # A combination qualifies for this variable if each generation has
            # at least one nonnegative response; report this separately from n threshold.
            if all(
                int(group.loc[group["generation"] == gen, "nonnegative_response_n"].sum()) > 0
                for gen in GENERATIONS
            ):
                all_gen_valid_cw += 1

        total_adults = int(subset["adult_generation_n"].sum())
        total_valid = int(subset["nonnegative_response_n"].sum())
        summary_rows.append({
            "variable": var,
            "country_wave_combinations_in_dataset": subset[["country_alpha", "wave"]].drop_duplicates().shape[0],
            "country_waves_with_any_nonnegative_responses": any_valid_cw,
            "country_waves_with_valid_responses_in_all_four_generations": all_gen_valid_cw,
            "adult_records_across_country_waves": total_adults,
            "nonnegative_responses": total_valid,
            "nonnegative_response_percent": round(100 * total_valid / total_adults, 2) if total_adults else 0,
            **gen_metrics,
        })

    summary = pd.DataFrame(summary_rows).sort_values(
        ["country_waves_with_valid_responses_in_all_four_generations",
         "country_waves_with_any_nonnegative_responses"],
        ascending=False
    )
    summary.to_csv(outdir / "partner_expectations_variable_summary.csv", index=False)

    # Best country-wave candidates per variable: show generation n and valid n.
    candidates = detail[
        detail["generation_meets_minimum_n"] & detail["has_any_nonnegative_responses"]
    ].copy()
    candidates.to_csv(
        outdir / "partner_expectations_country_wave_candidates.csv",
        index=False
    )

    notes = [
        f"Source file: {source.name}",
        f"Rows scanned: {total_rows:,}",
        f"Target variables: {', '.join(TARGET_VARS)}",
        f"Minimum respondents per generation for candidate flag: {args.min_per_generation}",
        "Adult eligibility: reported age X003 >= 18 only.",
        "Generation classification: birth year X002 only.",
        "No age calculation using S020 - X002 is performed.",
        "Generations: Baby Boomers 1946-1964; Generation X 1965-1980; Millennials 1981-1996; Gen Z 1997-2012.",
        "Code classification is preliminary: nonnegative, nonblank values are counted as responses.",
        "Negative values are counted as special codes; blanks are counted separately.",
        "Important: a nonnegative value is not automatically a substantive opinion. Verify each item's response codes and question wording in the WVS codebook before analysis.",
        "A country-wave may have a valid response for one generation but not another.",
        "Candidate rows flag a generation with at least the minimum adult sample size AND at least one nonnegative response; compare response rates before choosing samples.",
        "Source CSV was not modified.",
    ]
    (outdir / "run_summary.txt").write_text("\n".join(notes), encoding="utf-8")

    print("\nPartner-expectations coverage analysis complete.")
    print(f"Rows scanned: {total_rows:,}")
    print(f"Output folder: {outdir}")
   

if __name__ == "__main__":
    main()
