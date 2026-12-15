#!/usr/bin/env python3
"""
Memory-friendly profiler for a large World Values Survey CSV.

Usage:
    python profile_wvs.py "/path/to/WVS_Time_Series.csv"

Optional:
    python profile_wvs.py "/path/to/WVS_Time_Series.csv" --chunksize 50000

Outputs are written beside the input file in a folder named wvs_profile:
    overview.txt          row/column counts and file details
    column_profile.csv    missingness, inferred type, examples, distinct count
    value_counts.csv     most common values for low-cardinality columns
    sample_rows.csv      up to 1,000 example rows

The script reads the CSV in chunks; it does not load the whole 1.38 GB file
into memory. It reads all fields as text so identifiers and special codes
such as -4 are not silently converted.
"""

import argparse
import csv
import json
import math
import os
from collections import Counter
from pathlib import Path

import pandas as pd


def detect_format(path):
    """Guess text encoding and delimiter from a small sample."""
    encodings = ("utf-8-sig", "utf-8", "cp1252", "latin-1")
    sample = None
    chosen_encoding = None
    for enc in encodings:
        try:
            with open(path, "r", encoding=enc, newline="") as f:
                sample = f.read(100_000)
            chosen_encoding = enc
            break
        except UnicodeDecodeError:
            continue
    if sample is None:
        raise RuntimeError("Could not decode the file with common encodings.")

    try:
        dialect = csv.Sniffer().sniff(sample[:20_000], delimiters=",;\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        # Most WVS CSV downloads are comma- or semicolon-separated.
        delimiter = "," if sample.count(",") >= sample.count(";") else ";"
    return chosen_encoding, delimiter


def main():
    parser = argparse.ArgumentParser(description="Profile a large WVS CSV in chunks.")
    parser.add_argument("csv_path", help="Full path to the WVS CSV file")
    parser.add_argument("--chunksize", type=int, default=50_000,
                        help="Rows per chunk (default: 50000; lower this if memory is limited)")
    parser.add_argument("--sample-rows", type=int, default=1000,
                        help="Maximum number of example rows to save")
    parser.add_argument("--max-category-values", type=int, default=200,
                        help="Only save value frequencies for columns with at most this many distinct values")
    args = parser.parse_args()

    source = Path(args.csv_path).expanduser().resolve()
    if not source.is_file():
        raise FileNotFoundError(f"File not found: {source}")

    output_dir = source.parent / "wvs_profile"
    output_dir.mkdir(exist_ok=True)

    encoding, delimiter = detect_format(source)
    print(f"File: {source}")
    print(f"Size: {source.stat().st_size / (1024**3):.2f} GB")
    print(f"Detected encoding: {encoding}; delimiter: {repr(delimiter)}")
    print("Profiling in chunks. This may take a while...")

    # Read a small first chunk to establish the column names.
    reader = pd.read_csv(
        source, sep=delimiter, encoding=encoding, dtype=str,
        chunksize=args.chunksize, keep_default_na=True,
        na_values=["", " "], on_bad_lines="warn"
    )

    total_rows = 0
    columns = None
    missing = Counter()
    distinct = {}
    examples = {}
    counters = {}
    category_tracking = {}
    sample_parts = []
    sample_saved = 0

    for chunk_number, chunk in enumerate(reader, start=1):
        if columns is None:
            columns = list(chunk.columns)
            distinct = {c: set() for c in columns}
            examples = {c: [] for c in columns}
            counters = {c: Counter() for c in columns}
            category_tracking = {c: True for c in columns}

        total_rows += len(chunk)

        for col in columns:
            series = chunk[col]
            missing[col] += int(series.isna().sum())

            # Keep up to 1,000 distinct examples to avoid unbounded memory use.
            vals = series.dropna().astype(str)
            if len(examples[col]) < 8:
                for value in vals.head(8 - len(examples[col])).tolist():
                    if value not in examples[col]:
                        examples[col].append(value)

            if len(distinct[col]) <= 1000:
                distinct[col].update(vals.unique().tolist())

            # Keep exact frequencies only while the column remains low-cardinality.
            if category_tracking[col]:
                counters[col].update(vals.value_counts().to_dict())
                if len(counters[col]) > args.max_category_values:
                    category_tracking[col] = False
                    counters[col].clear()

        if sample_saved < args.sample_rows:
            take = min(args.sample_rows - sample_saved, len(chunk))
            if take > 0:
                sample_parts.append(chunk.head(take))
                sample_saved += take

        if chunk_number % 10 == 0:
            print(f"  Processed {total_rows:,} rows...")

    if columns is None:
        raise RuntimeError("The CSV appears to be empty.")

    profile_rows = []
    value_rows = []
    for col in columns:
        dset = distinct[col]
        # Basic type hint from observed values; keep it as a hint, not a conversion.
        observed = list(dset)
        if observed:
            numeric_count = 0
            for value in observed[:1000]:
                try:
                    float(value)
                    numeric_count += 1
                except (ValueError, TypeError):
                    pass
            if numeric_count == len(observed[:1000]):
                type_hint = "numeric-looking (stored as text)"
            else:
                type_hint = "text/categorical"
        else:
            type_hint = "all missing in scan"

        if len(dset) > 1000:
            distinct_label = "more than 1,000"
        else:
            distinct_label = str(len(dset))

        profile_rows.append({
            "column_name": col,
            "type_hint": type_hint,
            "missing_count": missing[col],
            "missing_percent": round(100 * missing[col] / total_rows, 2) if total_rows else 0,
            "distinct_values": distinct_label,
            "example_values": " | ".join(examples[col])
        })

        if category_tracking[col]:
            for value, count in counters[col].most_common(30):
                value_rows.append({
                    "column_name": col,
                    "value": value,
                    "count": count,
                    "percent_of_all_rows": round(100 * count / total_rows, 3) if total_rows else 0
                })

    pd.DataFrame(profile_rows).to_csv(output_dir / "column_profile.csv", index=False)
    pd.DataFrame(value_rows).to_csv(output_dir / "value_counts.csv", index=False)
    if sample_parts:
        pd.concat(sample_parts, ignore_index=True).to_csv(output_dir / "sample_rows.csv", index=False)

    overview = [
        f"Source file: {source}",
        f"File size (GB): {source.stat().st_size / (1024**3):.3f}",
        f"Rows scanned: {total_rows:,}",
        f"Columns: {len(columns):,}",
        f"Encoding: {encoding}",
        f"Delimiter: {repr(delimiter)}",
        f"Chunk size: {args.chunksize:,}",
        "",
        "Column names:",
        *columns
    ]
    (output_dir / "overview.txt").write_text("\n".join(overview), encoding="utf-8")

    print("\nFinished.")
    print(f"Rows: {total_rows:,}; columns: {len(columns):,}")
    print(f"Reports saved to: {output_dir}")
   


if __name__ == "__main__":
    main()
