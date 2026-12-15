#!/usr/bin/env python3
"""
WVS coverage profiler — four generations and common-sample coverage.

Rules:
- Reported age X003 is the ONLY source used for adult eligibility.
- Birth year X002 is used only to assign generation.
- The source CSV is read in chunks and never modified.

Run in VS Code terminal:
    python wvs_coverage_profile_final.py "WVS_Time_Series_1981-2022_csv_v5_0.csv"

Optional minimum per generation (default 30):
    python wvs_coverage_profile_final.py "your_file.csv" --min-per-generation 30
"""

import argparse
import csv
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd

COUNTRY_COL = "COUNTRY_ALPHA"
WAVE_COL = "S002VS"
BIRTH_COL = "X002"
AGE_COL = "X003"

GENERATIONS = ["Baby Boomer", "Generation X", "Millennial", "Gen Z"]
GENERATION_RANGES = {
    "Baby Boomer": (1946, 1964),
    "Generation X": (1965, 1980),
    "Millennial": (1981, 1996),
    "Gen Z": (1997, 2012),
}

SELECTED_VARS = [
    "S020", "S024", "S025", "A001",
    "D003", "D004", "D005", "D006", "D007", "D008",
    "D017", "D018", "D019", "D022", "D023", "D024",
    "D027", "D028", "D029", "D030", "D031", "D038",
    "D043", "D058", "E019", "F135A", "F188", "F193",
    "F196", "X001", "X002", "X002_02A", "X003",
    "X007", "X010", "X008", "X011", "X011A",
]

def is_substantive(value):
    """First-pass rule only; variable-specific codebook validation is still required."""
    return value != "<BLANK>" and not value.startswith("-")

def generation_for(birth_value, age_value):
    """Return a generation only for adults with a usable birth year."""
    if pd.isna(age_value):
        return "Age unavailable"
    if age_value < 0:
        return "Age unavailable"
    if age_value < 18:
        return "Under 18"
    if pd.isna(birth_value) or birth_value < 0:
        return "Birth year unavailable"
    if birth_value < 1900 or birth_value > 2022:
        return "Birth year invalid"
    year = int(birth_value)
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
        raise RuntimeError("Could not decode the CSV using common encodings.")
    try:
        delimiter = csv.Sniffer().sniff(
            sample[:20_000], delimiters=",;\t|"
        ).delimiter
    except csv.Error:
        delimiter = "," if sample.count(",") >= sample.count(";") else ";"
    return encoding, delimiter

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", help="Path to the original WVS CSV")
    parser.add_argument("--chunksize", type=int, default=50_000)
    parser.add_argument("--min-per-generation", type=int, default=30)
    args = parser.parse_args()

    if args.min_per_generation < 1:
        parser.error("--min-per-generation must be at least 1")

    source = Path(args.csv_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"CSV not found: {source}")

    outdir = source.parent / "wvs_coverage_profile"
    outdir.mkdir(parents=True, exist_ok=True)
    encoding, delimiter = detect_format(source)

    required = list(dict.fromkeys(
        [COUNTRY_COL, WAVE_COL, BIRTH_COL, AGE_COL] + SELECTED_VARS
    ))
    header = pd.read_csv(source, sep=delimiter, encoding=encoding, nrows=0).columns.tolist()
    missing = [c for c in required if c not in header]
    if missing:
        raise ValueError("Required columns missing from CSV: " + ", ".join(missing))

    # Per country-wave accumulators. Only aggregate counters are retained in memory.
    groups = defaultdict(lambda: {
        "records": 0,
        "adult_records": 0,
        "generation_counts": Counter(),
        "age_missing": 0,
        "age_negative_special": 0,
        "age_under_18": 0,
        "age_over_110": 0,
        "birth_missing_or_negative": 0,
        "birth_invalid": 0,
        "all_var_counts": defaultdict(Counter),
        "adult_var_counts": defaultdict(Counter),
    })
    overall_counts = {v: Counter() for v in SELECTED_VARS}
    total_rows = 0

    reader = pd.read_csv(
        source, sep=delimiter, encoding=encoding, dtype=str,
        usecols=required, chunksize=args.chunksize,
        keep_default_na=True, na_values=["", " "], on_bad_lines="warn"
    )

    for chunk_no, chunk in enumerate(reader, start=1):
        total_rows += len(chunk)
        for col in required:
            chunk[col] = chunk[col].astype("string").str.strip()

        for var in SELECTED_VARS:
            overall_counts[var].update(
                chunk[var].fillna("<BLANK>").astype(str).value_counts().to_dict()
            )

        age = pd.to_numeric(chunk[AGE_COL], errors="coerce")
        birth = pd.to_numeric(chunk[BIRTH_COL], errors="coerce")
        country = chunk[COUNTRY_COL].fillna("<BLANK>").astype(str)
        wave = chunk[WAVE_COL].fillna("<BLANK>").astype(str)

        # X003 is the sole adult eligibility field.
        generation_labels = [
            generation_for(b, a) for b, a in zip(birth.tolist(), age.tolist())
        ]
        work = pd.DataFrame({
            "country": country,
            "wave": wave,
            "age": age,
            "birth": birth,
            "generation": generation_labels,
        })

        for (country_code, wave_code), idx in work.groupby(
            ["country", "wave"], sort=False
        ).groups.items():
            st = groups[(country_code, wave_code)]
            st["records"] += len(idx)

            ages = work.loc[idx, "age"]
            births = work.loc[idx, "birth"]
            st["age_missing"] += int(ages.isna().sum())
            st["age_negative_special"] += int(ages.lt(0).sum())
            st["age_under_18"] += int(ages.ge(0).mul(ages.lt(18)).sum())
            st["age_over_110"] += int(ages.gt(110).sum())
            st["birth_missing_or_negative"] += int(
                births.isna().sum() + births.lt(0).sum()
            )
            st["birth_invalid"] += int(
                (births.notna() & births.ge(0) & ((births < 1900) | (births > 2022))).sum()
            )

            labels = work.loc[idx, "generation"]
            st["generation_counts"].update(labels.value_counts().to_dict())
            adult_idx = labels[labels.isin(GENERATIONS)].index
            st["adult_records"] += len(adult_idx)

            for var in SELECTED_VARS:
                vals_all = chunk.loc[idx, var].fillna("<BLANK>").astype(str)
                st["all_var_counts"][var].update(vals_all.value_counts().to_dict())
                if len(adult_idx):
                    vals_adult = chunk.loc[adult_idx, var].fillna("<BLANK>").astype(str)
                    st["adult_var_counts"][var].update(vals_adult.value_counts().to_dict())

        if chunk_no % 10 == 0:
            print(f"Processed {total_rows:,} rows...")

    # Identify country-wave combinations with all four generations >= threshold.
    qualifying = {}
    for key, st in groups.items():
        counts = st["generation_counts"]
        if all(counts.get(g, 0) >= args.min_per_generation for g in GENERATIONS):
            qualifying[key] = st

    # Overall value frequencies for codebook review.
    rows = []
    for var, counter in overall_counts.items():
        for code, count in counter.most_common():
            rows.append({
                "variable": var,
                "value_code": code,
                "count": count,
                "percent_of_all_records": round(100 * count / total_rows, 3) if total_rows else 0,
                "preliminary_nonnegative_nonblank": is_substantive(code),
            })
    pd.DataFrame(rows).to_csv(outdir / "overall_value_counts.csv", index=False)

    # Country-wave generation counts and explicit eligibility/quality categories.
    rows = []
    for (country_code, wave_code), st in sorted(groups.items()):
        for category, count in sorted(st["generation_counts"].items()):
            rows.append({
                "country_alpha": country_code,
                "wave": wave_code,
                "generation_or_status": category,
                "respondent_count": count,
                "meets_all_four_generation_threshold": (country_code, wave_code) in qualifying,
                "minimum_per_generation_threshold": args.min_per_generation,
                "adult_rule": "X003 reported age >= 18",
            })
    pd.DataFrame(rows).to_csv(outdir / "generation_coverage.csv", index=False)

    # Reported-age and birth-year quality with separate, interpretable categories.
    rows = []
    for (country_code, wave_code), st in sorted(groups.items()):
        rows.append({
            "country_alpha": country_code,
            "wave": wave_code,
            "records": st["records"],
            "reported_age_blank_or_unparseable": st["age_missing"],
            "reported_age_negative_special_code": st["age_negative_special"],
            "reported_age_0_to_17": st["age_under_18"],
            "reported_age_over_110": st["age_over_110"],
            "birth_year_blank_or_negative_special": st["birth_missing_or_negative"],
            "birth_year_outside_1900_to_2022": st["birth_invalid"],
        })
    pd.DataFrame(rows).to_csv(outdir / "age_quality_by_country_wave.csv", index=False)

    # Variable coverage across all country-wave combinations.
    rows = []
    for (country_code, wave_code), st in sorted(groups.items()):
        for var in SELECTED_VARS:
            counts = st["all_var_counts"][var]
            valid = sum(n for code, n in counts.items() if is_substantive(code))
            blank = counts.get("<BLANK>", 0)
            rows.append({
                "country_alpha": country_code,
                "wave": wave_code,
                "variable": var,
                "records_in_country_wave": st["records"],
                "preliminary_valid_n": valid,
                "negative_special_code_n": st["records"] - valid - blank,
                "blank_n": blank,
                "preliminary_valid_percent": round(100 * valid / st["records"], 2) if st["records"] else 0,
                "all_four_generations_threshold_met": (country_code, wave_code) in qualifying,
            })
    pd.DataFrame(rows).to_csv(outdir / "country_wave_variable_coverage.csv", index=False)

    # Crucial: variable coverage restricted to adults in country-wave combinations
    # where each of the four generations meets the selected minimum.
    rows = []
    pooled = defaultdict(lambda: {"denominator": 0, "valid": 0, "blank": 0, "special": 0})
    for (country_code, wave_code), st in sorted(qualifying.items()):
        for var in SELECTED_VARS:
            counts = st["adult_var_counts"][var]
            denominator = st["adult_records"]
            valid = sum(n for code, n in counts.items() if is_substantive(code))
            blank = counts.get("<BLANK>", 0)
            special = denominator - valid - blank
            rows.append({
                "country_alpha": country_code,
                "wave": wave_code,
                "variable": var,
                "adult_records_in_four_generation_sample": denominator,
                "preliminary_valid_n": valid,
                "negative_special_code_n": special,
                "blank_n": blank,
                "preliminary_valid_percent_of_adults": round(100 * valid / denominator, 2) if denominator else 0,
                "baby_boomers_n": st["generation_counts"]["Baby Boomer"],
                "generation_x_n": st["generation_counts"]["Generation X"],
                "millennials_n": st["generation_counts"]["Millennial"],
                "gen_z_n": st["generation_counts"]["Gen Z"],
            })
            pooled[var]["denominator"] += denominator
            pooled[var]["valid"] += valid
            pooled[var]["blank"] += blank
            pooled[var]["special"] += special

    pd.DataFrame(rows).to_csv(
        outdir / "four_generation_country_wave_variable_coverage.csv", index=False
    )

    pooled_rows = []
    for var in SELECTED_VARS:
        x = pooled[var]
        denom = x["denominator"]
        pooled_rows.append({
            "variable": var,
            "qualifying_country_wave_combinations": len(qualifying),
            "adult_records_across_qualifying_combinations": denom,
            "preliminary_valid_n": x["valid"],
            "negative_special_code_n": x["special"],
            "blank_n": x["blank"],
            "preliminary_valid_percent": round(100 * x["valid"] / denom, 2) if denom else 0,
        })
    pd.DataFrame(pooled_rows).to_csv(
        outdir / "four_generation_pooled_variable_coverage.csv", index=False
    )

    # Figure 4.2: respondent counts by generation in the qualifying sample.
    # The counts are summed across country-wave combinations meeting the
    # minimum-per-generation threshold; they are not full-dataset totals.
    try:
        import matplotlib.pyplot as plt

        generation_order = [
            ("Baby Boomers", "Baby Boomer"),
            ("Generation X", "Generation X"),
            ("Millennials", "Millennial"),
            ("Generation Z", "Gen Z"),
        ]
        generation_totals = {
            label: sum(st["generation_counts"].get(key, 0) for st in qualifying.values())
            for label, key in generation_order
        }
        labels = [label for label, _ in generation_order]
        values = [generation_totals[label] for label in labels]

        fig, ax = plt.subplots(figsize=(10, 5.8))
        bars = ax.bar(labels, values, width=0.62)
        ax.set_title("Adult respondents by generation", fontsize=16, weight="bold", pad=16)
        ax.set_ylabel("Number of respondents")
        ax.set_xlabel("Generation")
        ax.set_ylim(0, max(values) * 1.18)
        ax.grid(axis="y", linestyle="--", alpha=0.3)
        ax.set_axisbelow(True)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.tick_params(axis="x", labelrotation=0)
        for bar, value in zip(bars, values):
            ax.annotate(f"{value:,}",
                        (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                        ha="center", va="bottom", xytext=(0, 5),
                        textcoords="offset points", fontsize=10)
        total_sample = sum(values)
        fig.text(0.5, 0.015,
                 f"n = {total_sample:,} respondent records across {len(qualifying)} qualifying country-wave combinations "
                 f"(minimum {args.min_per_generation} respondents per generation in each combination).",
                 ha="center", fontsize=8.5)
        fig.tight_layout(rect=(0, 0.06, 1, 1))
        figure_path = outdir / "02_generation_sample_counts.png"
        fig.savefig(figure_path, dpi=220, bbox_inches="tight")
        plt.close(fig)
        print(f"Figure saved: {figure_path}")
    except ImportError:
        print("matplotlib is not installed; skipping Figure 4.2 generation chart.")

    # Summary file.
    summary = [
        f"Source file: {source.name}",
        f"File size (GB): {source.stat().st_size / (1024**3):.3f}",
        f"Rows scanned: {total_rows:,}",
        f"Country-wave combinations: {len(groups):,}",
        f"Variables profiled: {len(SELECTED_VARS)}",
        f"Minimum respondents per generation: {args.min_per_generation}",
        f"Country-wave combinations meeting all-four-generation threshold: {len(qualifying):,}",
        f"Encoding: {encoding}",
        f"Delimiter: {repr(delimiter)}",
        f"Chunk size: {args.chunksize:,}",
        "",
        "Method notes:",
        "- Adult eligibility uses reported age X003 >= 18 only.",
        "- No calculated age from S020 - X002 is used.",
        "- Birth year X002 is used only to assign generation.",
        "- Generations: Baby Boomer 1946-1964; Generation X 1965-1980; Millennial 1981-1996; Gen Z 1997-2012.",
        "- Negative/blank ages are treated as unavailable, not under-18.",
        "- Negative/blank birth years are treated as unavailable, not as Other cohort.",
        "- Other cohort means a valid birth year outside the four defined generation ranges.",
        "- Preliminary variable validity treats nonnegative, nonblank values as valid.",
        "- This is a broad screening rule, not final variable-specific recoding; verify positive response codes against the WVS codebook.",
        "- Four-generation coverage threshold is a screening threshold, not a claim of representativeness.",
        "- Source CSV was not modified.",
        "",
        "New outputs:",
        "- four_generation_country_wave_variable_coverage.csv",
        "- four_generation_pooled_variable_coverage.csv",
    ]
    (outdir / "run_summary.txt").write_text("\n".join(summary), encoding="utf-8")

    print("\nFinished successfully.")
    print(f"Rows scanned: {total_rows:,}")
    print(f"Country-wave combinations: {len(groups):,}")
    print(f"All-four-generation combinations (minimum {args.min_per_generation} each): {len(qualifying):,}")
    print(f"Reports saved in: {outdir}")
    print("New key reports:")
    print("  four_generation_country_wave_variable_coverage.csv")
    print("  four_generation_pooled_variable_coverage.csv")

if __name__ == "__main__":
    main()
