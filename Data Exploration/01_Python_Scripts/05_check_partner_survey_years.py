#!/usr/bin/env python3
"""Extract exact survey years and response counts for WVS partner-expectation items.

Run:
 python wvs_partner_expectations_years.py "WVS_Time_Series_1981-2022_csv_v5_0.csv"

"""
import argparse, csv
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd

VARS = ["D027", "D028", "D029", "D030", "D031", "D043"]
GENS = {
    "Baby Boomer": (1946, 1964),
    "Generation X": (1965, 1980),
    "Millennial": (1981, 1996),
    "Gen Z": (1997, 2012),
}

def get_gen(b, a):
    if pd.isna(a) or a < 0 or a < 18 or pd.isna(b) or b < 1900 or b > 2022:
        return None
    y = int(b)
    for g, (lo, hi) in GENS.items():
        if lo <= y <= hi:
            return g
    return "Other cohort"

def main():
    p = argparse.ArgumentParser()
    p.add_argument("csv_path")
    p.add_argument("--chunksize", type=int, default=50000)
    args = p.parse_args()
    src = Path(args.csv_path).expanduser().resolve()
    if not src.is_file():
        raise FileNotFoundError(src)

    enc = "utf-8-sig"
    with open(src, "r", encoding=enc, newline="") as f:
        sample = f.read(100000)
    try:
        delim = csv.Sniffer().sniff(sample[:20000], delimiters=",;\t|").delimiter
    except csv.Error:
        delim = ","

    cols = ["COUNTRY_ALPHA", "S002VS", "S020", "X002", "X003"] + VARS
    header = pd.read_csv(src, sep=delim, encoding=enc, nrows=0).columns.tolist()
    missing = [c for c in cols if c not in header]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))

    # key: country, wave, year, generation, variable -> response-code counts
    agg = defaultdict(Counter)
    group_n = Counter()
    year_n = Counter()
    total = 0
    reader = pd.read_csv(src, sep=delim, encoding=enc, dtype=str,
                         usecols=cols, chunksize=args.chunksize,
                         keep_default_na=True, na_values=[" "], on_bad_lines="warn")
    for chunk in reader:
        total += len(chunk)
        for c in cols:
            chunk[c] = chunk[c].astype("string").str.strip()
        wave = pd.to_numeric(chunk["S002VS"], errors="coerce")
        age = pd.to_numeric(chunk["X003"], errors="coerce")
        birth = pd.to_numeric(chunk["X002"], errors="coerce")
        year = pd.to_numeric(chunk["S020"], errors="coerce")
        gen = [get_gen(b, a) for b, a in zip(birth.tolist(), age.tolist())]
        frame = pd.DataFrame({
            "country": chunk["COUNTRY_ALPHA"].fillna("<BLANK>").astype(str),
            "wave": wave,
            "year": year,
            "generation": gen,
        })
        # Only adults in Wave 2, and only records classified into the four cohorts.
        frame = frame[(frame.wave == 2) & frame.generation.isin(GENS)]
        for (country, w, yr, g), idx in frame.groupby(
            ["country", "wave", "year", "generation"], sort=False
        ).groups.items():
            key = (country, int(w), int(yr) if pd.notna(yr) else None, g)
            group_n[key] += len(idx)
            year_n[(country, int(w), int(yr) if pd.notna(yr) else None)] += len(idx)
            for v in VARS:
                vals = chunk.loc[idx, v].fillna("<BLANK>").astype(str)
                agg[key + (v,)].update(vals.value_counts().to_dict())

    rows = []
    for key, n in sorted(group_n.items(), key=lambda x: str(x[0])):
        country, wave, yr, gen = key
        for v in VARS:
            c = agg[key + (v,)]
            valid = sum(k for code, k in c.items()
                        if code != "<BLANK>" and not code.startswith("-"))
            rows.append({
                "country_alpha": country, "wave": wave, "survey_year": yr,
                "generation": gen, "adult_respondents": n, "variable": v,
                "nonnegative_nonblank_responses": valid,
                "preliminary_valid_percent": round(100*valid/n, 2) if n else 0,
                "negative_special_codes": sum(k for code, k in c.items() if code.startswith("-")),
                "blank_values": c.get("<BLANK>", 0),
            })

    out = src.parent / "wvs_partner_expectations_year_check"
    out.mkdir(exist_ok=True)
    df = pd.DataFrame(rows)
    df.to_csv(out / "wave2_country_year_generation_item_detail.csv", index=False)

    if not df.empty:
        country_year = df[["country_alpha", "wave", "survey_year"]].drop_duplicates()
        country_year.to_csv(out / "wave2_country_survey_years.csv", index=False)
        summ = df.groupby(["variable", "generation"], as_index=False).agg(
            adult_respondents=("adult_respondents", "sum"),
            preliminary_valid_responses=("nonnegative_nonblank_responses", "sum"),
            country_year_generation_groups=("country_alpha", "count"),
        )
        summ["preliminary_valid_percent"] = (
            100*summ["preliminary_valid_responses"]/summ["adult_respondents"]
        ).round(2)
        summ.to_csv(out / "wave2_generation_item_summary.csv", index=False)

    (out / "run_summary.txt").write_text(
        f"Source: {src.name}\nRows scanned: {total:,}\n"
        "Filter: WVS Wave 2 only; reported age X003 >= 18.\n"
        "Birth year X002 used only for generation assignment.\n"
        "No calculated age is used.\n"
        "Preliminary response rule: nonnegative and nonblank; confirm codebook before interpretation.\n"
        "WVS Wave 2 overall period in Variables Report V5.0: 1989-1993.\n",
        encoding="utf-8"
    )
    print("Complete. Output folder:", out)
   

if __name__ == "__main__":
    main()
