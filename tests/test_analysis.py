import pandas as pd

from src.statistical_analysis import epsilon_squared
from src.train_model import FEATURES


def test_epsilon_squared_is_bounded() -> None:
    assert 0 <= epsilon_squared(25.0, 4, 100) <= 1


def test_model_excludes_identifiers_and_related_outcomes() -> None:
    forbidden = {"facility_id", "facility_name", "overall_rating", "left_before_seen_pct"}
    assert forbidden.isdisjoint(FEATURES)


def test_generated_predictions_contain_no_facility_identity() -> None:
    predictions = pd.read_csv("reports/test_predictions.csv")
    assert "facility_id" not in predictions.columns
    assert "facility_name" not in predictions.columns
    assert predictions["actual_ed_minutes"].ge(0).all()

