from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.inspection import permutation_importance
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "hospital_operations.csv"
METRICS_PATH = ROOT / "reports" / "model_metrics.json"
IMPORTANCE_PATH = ROOT / "reports" / "feature_importance.csv"
PREDICTIONS_PATH = ROOT / "reports" / "test_predictions.csv"
RANDOM_STATE = 42
FEATURES = ["state", "hospital_type", "hospital_ownership", "emergency_services", "ed_volume_category"]


def build_model(max_depth: int) -> Pipeline:
    preprocessing = ColumnTransformer(
        [("categories", OneHotEncoder(handle_unknown="ignore", sparse_output=False), FEATURES)],
        remainder="drop",
    )
    regressor = GradientBoostingRegressor(
        n_estimators=200,
        learning_rate=0.04,
        max_depth=max_depth,
        loss="huber",
        random_state=RANDOM_STATE,
    )
    return Pipeline([("preprocess", preprocessing), ("regressor", regressor)])


def main() -> None:
    frame = pd.read_csv(DATA_PATH, dtype={"facility_id": "string"}).dropna(subset=["ed_median_minutes"]).copy()
    frame[FEATURES] = frame[FEATURES].fillna("Not reported")
    X = frame[FEATURES]
    y = frame["ed_median_minutes"]
    X_train_full, X_test, y_train_full, y_test = train_test_split(
        X, y, test_size=0.20, random_state=RANDOM_STATE, stratify=frame["ed_volume_category"].fillna("Not reported")
    )
    X_train, X_validation, y_train, y_validation = train_test_split(
        X_train_full,
        y_train_full,
        test_size=0.25,
        random_state=RANDOM_STATE,
        stratify=X_train_full["ed_volume_category"],
    )
    candidates: list[tuple[int, float, Pipeline]] = []
    for depth in [2, 3, 4]:
        candidate = build_model(depth)
        candidate.fit(X_train, y_train)
        validation_prediction = candidate.predict(X_validation)
        candidates.append((depth, mean_absolute_error(y_validation, validation_prediction), candidate))
    selected_depth, validation_mae, _ = min(candidates, key=lambda item: item[1])
    model = build_model(selected_depth)
    model.fit(X_train_full, y_train_full)
    test_prediction = model.predict(X_test)
    baseline_prediction = np.repeat(float(y_train_full.median()), len(y_test))
    importance = permutation_importance(
        model, X_test, y_test, scoring="neg_mean_absolute_error", n_repeats=10, random_state=RANDOM_STATE
    )
    importance_frame = pd.DataFrame({
        "feature": FEATURES,
        "mae_increase_mean": importance.importances_mean,
        "mae_increase_std": importance.importances_std,
    }).sort_values("mae_increase_mean", ascending=False)
    metrics = {
        "objective": "Estimate facility-level reported ED median visit minutes from broad facility characteristics",
        "split_design": "60% train, 20% validation, 20% final test; fixed random split stratified by ED volume category",
        "temporal_limitation": "The source is a cross-sectional release with no longitudinal snapshots; performance does not estimate future drift.",
        "target": "OP_18b reported median ED visit minutes",
        "features": FEATURES,
        "excluded_from_features": ["facility_id", "facility_name", "overall_rating", "left_before_seen_pct"],
        "training_rows": int(len(X_train)),
        "validation_rows": int(len(X_validation)),
        "test_rows": int(len(X_test)),
        "selected_max_depth": int(selected_depth),
        "validation_mae_minutes": float(validation_mae),
        "test_mae_minutes": float(mean_absolute_error(y_test, test_prediction)),
        "test_rmse_minutes": float(np.sqrt(mean_squared_error(y_test, test_prediction))),
        "test_r2": float(r2_score(y_test, test_prediction)),
        "median_baseline_test_mae_minutes": float(mean_absolute_error(y_test, baseline_prediction)),
        "not_for_hospital_ranking_or_clinical_decisions": True,
    }
    predictions = X_test.reset_index(drop=True).copy()
    predictions["actual_ed_minutes"] = y_test.to_numpy()
    predictions["predicted_ed_minutes"] = test_prediction
    predictions["absolute_error_minutes"] = np.abs(y_test.to_numpy() - test_prediction)
    METRICS_PATH.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    importance_frame.to_csv(IMPORTANCE_PATH, index=False)
    predictions.to_csv(PREDICTIONS_PATH, index=False)
    print(json.dumps(metrics, indent=2))
    print("\nFeature importance:\n", importance_frame.to_string(index=False))


if __name__ == "__main__":
    main()

