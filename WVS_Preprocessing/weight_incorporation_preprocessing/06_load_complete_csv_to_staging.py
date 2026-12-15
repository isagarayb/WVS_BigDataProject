from pathlib import Path
import getpass
import csv
import psycopg

# Locate the WVS_Preprocessing folder
base_folder = Path(__file__).resolve().parents[1]

# Find the CSV in the data_processed folder
csv_file = (
    base_folder
    / "data_processed"
    / "WVS_Main_Four_Generations_Complete.csv"
)

expected_rows = 363149

# CSV column order
columns = [
    "country_alpha", "s007", "s020", "s024", "s025",
    "a001", "d027", "d028", "d029", "d030", "d031",
    "d043", "f135a", "x001", "x002", "x003", "x007",
    "x011", "generation", "s018", "s021", "s002vs"
]

if not csv_file.exists():
    raise FileNotFoundError(f"CSV not found: {csv_file}")

# Check the CSV header and row count before changing the database
with open(csv_file, "r", encoding="utf-8-sig", newline="") as f:
    reader = csv.reader(f)
    header = next(reader)
    row_count = sum(1 for _ in reader)

expected_header = [
    "COUNTRY_ALPHA", "S007", "S020", "S024", "S025",
    "A001", "D027", "D028", "D029", "D030", "D031",
    "D043", "F135A", "X001", "X002", "X003", "X007",
    "X011", "Generation", "S018", "S021", "S002VS"
]

if header != expected_header:
    raise ValueError(f"Unexpected CSV columns: {header}")

if row_count != expected_rows:
    raise ValueError(f"Expected {expected_rows} rows, found {row_count}")

print(f"CSV verified: {row_count:,} rows and 22 columns.")

password = getpass.getpass("PostgreSQL password for postgres: ")

copy_sql = f"""
COPY wvs.stg_main ({", ".join(columns)})
FROM STDIN WITH (FORMAT CSV, HEADER TRUE, ENCODING 'UTF8')
"""

# Load inside a transaction: any failed check rolls back the replacement
with psycopg.connect(
    host="localhost",
    port=5432,
    dbname="wvs_relationships",
    user="postgres",
    password=password
) as conn:
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE wvs.stg_main")

        with cur.copy(copy_sql) as copy:
            with open(csv_file, "rb") as f:
                while chunk := f.read(1024 * 1024):
                    copy.write(chunk)

        cur.execute("""
            SELECT
                COUNT(*),
                COUNT(s018),
                COUNT(s021),
                COUNT(s002vs),
                COUNT(DISTINCT s007)
            FROM wvs.stg_main
        """)

        total, weights, samples, waves, unique_ids = cur.fetchone()

        print("\nImport verification:")
        print(f"Total rows:       {total:,}")
        print(f"Rows with S018:   {weights:,}")
        print(f"Rows with S021:   {samples:,}")
        print(f"Rows with S002VS: {waves:,}")
        print(f"Unique S007 IDs:  {unique_ids:,}")

        if (
            total != expected_rows
            or weights != expected_rows
            or samples != expected_rows
            or waves != expected_rows
            or unique_ids != expected_rows
        ):
            raise RuntimeError(
                "Validation failed. The transaction will be rolled back."
            )

print("\nSUCCESS: staging table updated and verified.")
