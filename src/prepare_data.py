from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
GENERAL_PATH = RAW_DIR / "hospital_general_information.csv"
CARE_PATH = RAW_DIR / "timely_effective_care_hospital.csv"
HOSPITALS_PATH = PROCESSED_DIR / "hospitals.csv"
OPERATIONS_PATH = PROCESSED_DIR / "hospital_operations.csv"
QUALITY_PATH = PROCESSED_DIR / "data_quality.json"
DATABASE_PATH = PROCESSED_DIR / "hospital_operations.db"

GENERAL_REQUIRED = {
    "Facility ID", "Facility Name", "State", "Hospital Type", "Hospital Ownership",
    "Emergency Services", "Hospital overall rating",
}
CARE_REQUIRED = {
    "Facility ID", "Measure ID", "Measure Name", "Score", "Sample", "Footnote", "Start Date", "End Date",
}
MEASURE_MAP = {
    "EDV": "ed_volume_category",
    "OP_18b": "ed_median_minutes",
    "OP_22": "left_before_seen_pct",
}


def normalize_facility_id(series: pd.Series) -> pd.Series:
    return series.astype("string").str.strip().str.zfill(6)


def load_and_validate() -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    general = pd.read_csv(GENERAL_PATH, dtype={"Facility ID": "string", "ZIP Code": "string"}, low_memory=False)
    care = pd.read_csv(CARE_PATH, dtype={"Facility ID": "string"}, low_memory=False)
    if missing := sorted(GENERAL_REQUIRED - set(general.columns)):
        raise ValueError(f"General-information schema is missing: {missing}")
    if missing := sorted(CARE_REQUIRED - set(care.columns)):
        raise ValueError(f"Timely-care schema is missing: {missing}")
    general["Facility ID"] = normalize_facility_id(general["Facility ID"])
    care["Facility ID"] = normalize_facility_id(care["Facility ID"])
    if general["Facility ID"].duplicated().any():
        raise ValueError("Hospital General Information must have one row per Facility ID")

    hospitals = general.rename(columns={
        "Facility ID": "facility_id",
        "Facility Name": "facility_name",
        "City/Town": "city",
        "State": "state",
        "ZIP Code": "zip_code",
        "County/Parish": "county",
        "Hospital Type": "hospital_type",
        "Hospital Ownership": "hospital_ownership",
        "Emergency Services": "emergency_services",
        "Hospital overall rating": "overall_rating_raw",
    })
    hospital_columns = [
        "facility_id", "facility_name", "city", "state", "zip_code", "county",
        "hospital_type", "hospital_ownership", "emergency_services", "overall_rating_raw",
    ]
    hospitals = hospitals[hospital_columns].copy()
    hospitals["overall_rating"] = pd.to_numeric(hospitals["overall_rating_raw"], errors="coerce")

    selected = care[care["Measure ID"].isin(MEASURE_MAP)].copy()
    duplicate_measure_rows = int(selected.duplicated(["Facility ID", "Measure ID"]).sum())
    if duplicate_measure_rows:
        raise ValueError(f"Selected facility/measure pairs must be unique; found {duplicate_measure_rows}")
    scores = selected.pivot(index="Facility ID", columns="Measure ID", values="Score").rename(columns=MEASURE_MAP)
    operations = hospitals.merge(scores, how="left", left_on="facility_id", right_index=True)
    operations["ed_volume_category"] = operations["ed_volume_category"].replace("Not Available", pd.NA).str.lower()
    operations["ed_median_minutes"] = pd.to_numeric(operations["ed_median_minutes"], errors="coerce")
    operations["left_before_seen_pct"] = pd.to_numeric(operations["left_before_seen_pct"], errors="coerce")
    valid_volume = {"low", "medium", "high", "very high"}
    observed_volume = set(operations["ed_volume_category"].dropna().unique())
    if not observed_volume <= valid_volume:
        raise ValueError(f"Unexpected emergency-volume categories: {sorted(observed_volume - valid_volume)}")

    quality = {
        "general_information_rows": int(len(general)),
        "unique_general_facilities": int(general["Facility ID"].nunique()),
        "timely_effective_care_rows": int(len(care)),
        "timely_effective_care_facilities": int(care["Facility ID"].nunique()),
        "selected_measure_rows": int(len(selected)),
        "selected_duplicate_facility_measure_rows": duplicate_measure_rows,
        "facilities_with_ed_volume": int(operations["ed_volume_category"].notna().sum()),
        "facilities_with_ed_time": int(operations["ed_median_minutes"].notna().sum()),
        "facilities_with_left_before_seen": int(operations["left_before_seen_pct"].notna().sum()),
        "facilities_with_overall_rating": int(operations["overall_rating"].notna().sum()),
        "patient_level_records": 0,
    }
    return hospitals, operations, quality


def main() -> None:
    hospitals, operations, quality = load_and_validate()
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    hospitals.to_csv(HOSPITALS_PATH, index=False)
    operations.to_csv(OPERATIONS_PATH, index=False)
    with sqlite3.connect(DATABASE_PATH) as connection:
        hospitals.to_sql("hospitals", connection, if_exists="replace", index=False)
        operations.to_sql("hospital_operations", connection, if_exists="replace", index=False)
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_hospital_id ON hospitals(facility_id)")
        connection.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_operations_id ON hospital_operations(facility_id)")
        connection.execute("CREATE INDEX IF NOT EXISTS idx_operations_state ON hospital_operations(state)")
    QUALITY_PATH.write_text(json.dumps(quality, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(quality, indent=2))


if __name__ == "__main__":
    main()

