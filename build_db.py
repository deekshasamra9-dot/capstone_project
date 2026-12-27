
import sqlite3
import pandas as pd
from pathlib import Path

# Project folders
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
CLEAN_DIR = DATA_DIR / "clean"
OUTPUT_DIR = BASE_DIR / "outputs"

OUTPUT_DIR.mkdir(exist_ok=True)

# Database location
DB_PATH = BASE_DIR / "care.db"
SCHEMA_PATH = BASE_DIR / "schema.sql"

# CSV files
FILES = {
    "plans": DATA_DIR / "plans.csv",
    "subscribers": CLEAN_DIR / "subscribers.csv",
    "agents": DATA_DIR / "agents.csv",
    "tickets": CLEAN_DIR / "tickets.csv",
    "monthly_usage": CLEAN_DIR / "monthly_usage.csv"
}

# Read schema
schema = SCHEMA_PATH.read_text(encoding="utf-8")

# Remove old database if it exists
if DB_PATH.exists():
    DB_PATH.unlink()

# Create database
connection = sqlite3.connect(DB_PATH)
connection.execute("PRAGMA foreign_keys = ON")

try:
    connection.executescript(schema)

    # Load CSV files in foreign-key order
    load_order = [
        "plans",
        "subscribers",
        "agents",
        "tickets",
        "monthly_usage"
    ]

    counts = []

    for table in load_order:
        file_path = FILES[table]

        df = pd.read_csv(file_path)

        # Convert Boolean columns to SQLite integers
        for column in df.columns:
            if df[column].dtype == "object":
                values = set(
                    df[column].dropna().astype(str).str.lower()
                )

                if values and values.issubset(
                    {"true", "false", "yes", "no"}
                ):
                    df[column] = (
                        df[column]
                        .astype(str)
                        .str.lower()
                        .map({
                            "true": 1,
                            "false": 0,
                            "yes": 1,
                            "no": 0
                        })
                    )

        df.to_sql(
            table,
            connection,
            if_exists="append",
            index=False
        )

        row_count = connection.execute(
            f"SELECT COUNT(*) FROM {table}"
        ).fetchone()[0]

        counts.append({
            "table_name": table,
            "row_count": row_count
        })

        print(f"{table}: {row_count} rows loaded")

    # Check foreign-key integrity
    violations = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    if violations:
        print("Foreign key violations:", violations)
    else:
        print("Foreign key check passed!")

    # Save database counts
    pd.DataFrame(counts).to_csv(
        OUTPUT_DIR / "db_counts.csv",
        index=False
    )

    print("\nDatabase created successfully!")
    print("Database location:", DB_PATH)

except Exception as error:
    print("ERROR:", error)
    raise

finally:
    connection.close()
