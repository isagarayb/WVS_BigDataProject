
from pathlib import Path
import pandas as pd

# --------------------------------------------------
# 1. PATHS
# --------------------------------------------------

SCRIPT_DIR = Path(__file__).resolve().parent

INPUT_FILE = SCRIPT_DIR / "WVS_Analytical_Base.csv"
OUTPUT_FILE = SCRIPT_DIR / "analytical_variable_audit.csv"

# --------------------------------------------------
# 2. LOAD DATA
# --------------------------------------------------

df = pd.read_csv(INPUT_FILE, low_memory=False)

variables = ["A001", "F135A", "X007", "X011"]

# WVS special missing codes
special_missing_codes = [-1, -2, -3, -4, -5]

# --------------------------------------------------
# 3. AUDIT EACH VARIABLE
# --------------------------------------------------

audit_results = []

for variable in variables:

    values = pd.to_numeric(df[variable], errors="coerce")

    total = len(values)
    actual_missing = values.isna().sum()
    special_missing = values.isin(special_missing_codes).sum()

    valid = values[
        values.notna() &
        ~values.isin(special_missing_codes)
    ]

    audit_results.append({
        "variable": variable,
        "total_records": total,
        "actual_missing": actual_missing,
        "special_missing": special_missing,
        "valid_responses": len(valid),
        "valid_percentage": round(len(valid) / total * 100, 2),
        "distinct_valid_values": valid.nunique()
    })

    print(f"\n{'=' * 45}")
    print(f"VARIABLE: {variable}")
    print(f"{'=' * 45}")

    print(f"Total records: {total:,}")
    print(f"Actual missing: {actual_missing:,}")
    print(f"Special missing: {special_missing:,}")
    print(f"Valid responses: {len(valid):,}")

    print("\nValue counts:")
    print(values.value_counts(dropna=False).sort_index())

# --------------------------------------------------
# 4. SAVE AUDIT
# --------------------------------------------------

audit_df = pd.DataFrame(audit_results)

audit_df.to_csv(OUTPUT_FILE, index=False)

print("\nAUDIT SUMMARY")
print(audit_df.to_string(index=False))

print(f"\nAudit saved to: {OUTPUT_FILE}")
