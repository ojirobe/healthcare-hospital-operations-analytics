from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "data" / "processed" / "hospital_operations.csv"
REPORT_PATH = ROOT / "reports" / "first_analysis.md"
SUMMARY_PATH = ROOT / "reports" / "first_analysis.json"


def main() -> None:
    frame = pd.read_csv(DATA_PATH, dtype={"facility_id": "string"})
    ed_time = frame["ed_median_minutes"].dropna()
    left = frame["left_before_seen_pct"].dropna()
    volume = (
        frame.dropna(subset=["ed_volume_category"])
        .groupby("ed_volume_category")
        .agg(
            facilities=("facility_id", "size"),
            facilities_reporting_ed_time=("ed_median_minutes", "count"),
            median_ed_minutes=("ed_median_minutes", "median"),
            median_left_before_seen_pct=("left_before_seen_pct", "median"),
        )
        .reindex(["low", "medium", "high", "very high"])
        .reset_index()
    )
    state = (
        frame.groupby("state")
        .agg(facilities=("facility_id", "size"), reporting_ed_time=("ed_median_minutes", "count"), median_ed_minutes=("ed_median_minutes", "median"))
        .query("reporting_ed_time >= 20")
        .sort_values("median_ed_minutes", ascending=False)
        .reset_index()
    )
    summary = {
        "registered_hospitals": int(len(frame)),
        "states_and_territories": int(frame["state"].nunique()),
        "hospitals_with_emergency_services": int(frame["emergency_services"].eq("Yes").sum()),
        "hospitals_reporting_ed_median_time": int(ed_time.size),
        "ed_time_reporting_coverage_pct": round(float(100 * ed_time.size / len(frame)), 2),
        "national_median_ed_minutes_among_reporting_facilities": float(ed_time.median()),
        "national_ed_minutes_iqr": [float(ed_time.quantile(0.25)), float(ed_time.quantile(0.75))],
        "hospitals_reporting_left_before_seen": int(left.size),
        "median_left_before_seen_pct_among_reporting_facilities": float(left.median()),
    }
    report = [
        "# First executed hospital-operations analysis",
        "",
        f"- Medicare-registered facilities: **{summary['registered_hospitals']:,}**",
        f"- States and territories represented: **{summary['states_and_territories']}**",
        f"- Facilities reporting emergency services: **{summary['hospitals_with_emergency_services']:,}**",
        f"- Facilities with ED median-time data: **{summary['hospitals_reporting_ed_median_time']:,} ({summary['ed_time_reporting_coverage_pct']:.2f}%)**",
        f"- Median ED visit time among reporting facilities: **{summary['national_median_ed_minutes_among_reporting_facilities']:.0f} minutes**",
        f"- Interquartile range: **{summary['national_ed_minutes_iqr'][0]:.0f}–{summary['national_ed_minutes_iqr'][1]:.0f} minutes**",
        f"- Median left-before-seen rate among reporting facilities: **{summary['median_left_before_seen_pct_among_reporting_facilities']:.1f}%**",
        "",
        "## Emergency-department volume groups",
        "",
        volume.to_markdown(index=False),
        "",
        "## State/territory aggregates with at least 20 reporting facilities",
        "",
        state.to_markdown(index=False),
        "",
        "> Aggregates are descriptive. Reporting completeness, case mix, measure periods, exclusions, and local operating context differ. This is not a hospital ranking or clinical recommendation.",
    ]
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text("\n".join(report) + "\n", encoding="utf-8")
    SUMMARY_PATH.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    print("\nEmergency-department volume groups:\n", volume.to_string(index=False))


if __name__ == "__main__":
    main()

