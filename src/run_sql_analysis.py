from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATABASE_PATH = ROOT / "data" / "processed" / "hospital_operations.db"
QUERY_PATH = ROOT / "sql" / "operations_analysis.sql"
OUTPUT_DIR = ROOT / "reports" / "sql_results"
OUTPUT_NAMES = ["national_coverage", "volume_extract", "state_aggregates", "type_aggregates", "ownership_aggregates"]


def median_summary(frame: pd.DataFrame, group_column: str) -> pd.DataFrame:
    return (
        frame.groupby(group_column, dropna=False)
        .agg(
            facilities=("facility_id", "size"),
            reporting_ed_time=("ed_median_minutes", "count"),
            median_ed_minutes=("ed_median_minutes", "median"),
            median_left_before_seen_pct=("left_before_seen_pct", "median"),
        )
        .reset_index()
    )


def main() -> None:
    statements = [statement.strip() for statement in QUERY_PATH.read_text().split(";") if statement.strip()]
    if len(statements) != len(OUTPUT_NAMES):
        raise ValueError("SQL statement count does not match configured output names")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(DATABASE_PATH) as connection:
        for name, statement in zip(OUTPUT_NAMES, statements):
            result = pd.read_sql_query(statement, connection)
            if name == "volume_extract":
                median_summary(result, "ed_volume_category").to_csv(OUTPUT_DIR / "volume_aggregates.csv", index=False)
            result.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
            print(f"\n{name}\n{result.head(20).to_string(index=False)}")


if __name__ == "__main__":
    main()

