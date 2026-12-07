from src.prepare_data import load_and_validate


def test_cms_facility_data_is_validated() -> None:
    hospitals, operations, quality = load_and_validate()
    assert len(hospitals) == quality["unique_general_facilities"]
    assert hospitals["facility_id"].is_unique
    assert quality["selected_duplicate_facility_measure_rows"] == 0
    assert quality["patient_level_records"] == 0
    assert operations["ed_median_minutes"].dropna().ge(0).all()
    assert operations["left_before_seen_pct"].dropna().between(0, 100).all()

