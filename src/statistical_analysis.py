from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from scipy.stats import kruskal, spearmanr


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "hospital_operations.csv"
OUTPUT_PATH = ROOT / "reports" / "statistical_tests.json"


def epsilon_squared(h_statistic: float, group_count: int, sample_size: int) -> float:
    return max(0.0, float((h_statistic - group_count + 1) / (sample_size - group_count)))


def grouped_kruskal(frame: pd.DataFrame, group_column: str, minimum_group_size: int = 20) -> dict:
    usable = frame.dropna(subset=[group_column, "ed_median_minutes"])
    groups = {name: values["ed_median_minutes"] for name, values in usable.groupby(group_column) if len(values) >= minimum_group_size}
    test = kruskal(*groups.values())
    return {
        "statistic": float(test.statistic),
        "p_value": float(test.pvalue),
        "epsilon_squared": epsilon_squared(test.statistic, len(groups), sum(len(values) for values in groups.values())),
        "groups": {str(name): {"n": int(len(values)), "median_minutes": float(values.median())} for name, values in groups.items()},
        "minimum_group_size": minimum_group_size,
    }


def main() -> None:
    frame = pd.read_csv(DATA_PATH, dtype={"facility_id": "string"})
    paired = frame.dropna(subset=["ed_median_minutes", "left_before_seen_pct"])
    correlation = spearmanr(paired["ed_median_minutes"], paired["left_before_seen_pct"])
    results = {
        "ed_time_by_volume_kruskal_wallis": grouped_kruskal(frame, "ed_volume_category"),
        "ed_time_by_hospital_type_kruskal_wallis": grouped_kruskal(frame, "hospital_type"),
        "ed_time_vs_left_before_seen_spearman": {
            "paired_facilities": int(len(paired)),
            "rho": float(correlation.statistic),
            "p_value": float(correlation.pvalue),
        },
        "interpretation_limits": [
            "The data are cross-sectional facility reports, not causal evidence.",
            "P-values do not adjust for case mix, local demand, measure exclusions, or multiple operational comparisons.",
            "Missing and suppressed values are excluded rather than interpreted as zero.",
        ],
    }
    OUTPUT_PATH.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()

