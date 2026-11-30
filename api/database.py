"""SQLite database setup and safe query helpers."""

from __future__ import annotations

import csv
import re
import sqlite3
from pathlib import Path
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SCHEMA_PATH = PROJECT_ROOT / "ground-truths" / "database_schema.sql"
DEFAULT_DB_PATH = Path(__file__).resolve().parent / "portfolio_database.db"

TABLES = (
    "sectors",
    "securities",
    "benchmarks",
    "portfolios",
    "holdings",
    "transactions",
    "historical_prices",
    "portfolio_performance",
    "risk_metrics",
)

_FORBIDDEN_SQL = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|truncate|attach|detach|pragma|vacuum|reindex)\b",
    re.IGNORECASE,
)


def initialize_database(db_path: Path | str = DEFAULT_DB_PATH) -> Path:
    """Create the database from the canonical schema and load missing CSV tables."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as connection:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))

        for table in TABLES:
            count = connection.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            if count:
                continue

            csv_path = DATA_DIR / f"{table}.csv"
            with csv_path.open(newline="", encoding="utf-8") as source:
                reader = csv.DictReader(source)
                columns = reader.fieldnames or []
                placeholders = ", ".join("?" for _ in columns)
                column_sql = ", ".join(columns)
                rows = [
                    tuple(None if row[column] == "" else row[column] for column in columns)
                    for row in reader
                ]
                connection.executemany(
                    f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
                    rows,
                )
        connection.commit()

    return path


def connect(db_path: Path | str = DEFAULT_DB_PATH) -> sqlite3.Connection:
    """Return a row-aware SQLite connection, initializing the DB if needed."""
    path = initialize_database(db_path)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def validate_read_only_sql(sql: str) -> str:
    """Accept one read-only SELECT statement and reject mutation or multi-statements."""
    cleaned = sql.strip().removeprefix("```sql").removeprefix("```").removesuffix("```").strip()
    cleaned = cleaned.rstrip(";").strip()
    if not cleaned or not re.match(r"^(select|with)\b", cleaned, re.IGNORECASE):
        raise ValueError("Only SELECT queries are allowed.")
    if ";" in cleaned or _FORBIDDEN_SQL.search(cleaned):
        raise ValueError("The generated query was rejected by the read-only SQL policy.")
    return cleaned


def run_read_only_query(
    sql: str,
    db_path: Path | str = DEFAULT_DB_PATH,
    max_rows: int = 200,
) -> dict[str, Any]:
    """Execute validated SQL and return JSON-serializable tabular results."""
    query = validate_read_only_sql(sql)
    with connect(db_path) as connection:
        connection.execute("PRAGMA query_only = ON")
        cursor = connection.execute(query)
        columns = [description[0] for description in cursor.description or []]
        fetched = cursor.fetchmany(max_rows + 1)

    rows = [dict(row) for row in fetched[:max_rows]]
    return {
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "truncated": len(fetched) > max_rows,
    }
