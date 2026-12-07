from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st
from packaging.version import Version


ROOT = Path(__file__).resolve().parents[1]


def wide_plotly(figure) -> None:
    if Version(st.__version__) >= Version("1.51.0"):
        st.plotly_chart(figure, width="stretch")
    else:
        st.plotly_chart(figure, use_container_width=True)


def wide_dataframe(frame: pd.DataFrame) -> None:
    if Version(st.__version__) >= Version("1.51.0"):
        st.dataframe(frame, hide_index=True, width="stretch")
    else:
        st.dataframe(frame, hide_index=True, use_container_width=True)


def ensure_outputs() -> None:
    required = [
        ROOT / "data" / "processed" / "hospital_operations.csv",
        ROOT / "reports" / "statistical_tests.json",
        ROOT / "reports" / "model_metrics.json",
        ROOT / "reports" / "feature_importance.csv",
        ROOT / "reports" / "sql_results" / "state_aggregates.csv",
    ]
    if all(path.exists() for path in required):
        return
    for script in ["acquire_data.py", "prepare_data.py", "first_analysis.py", "run_sql_analysis.py", "statistical_analysis.py", "train_model.py"]:
        subprocess.run([sys.executable, str(ROOT / "src" / script)], check=True, cwd=ROOT)


@st.cache_data
def load_outputs() -> dict:
    ensure_outputs()
    return {
        "operations": pd.read_csv(ROOT / "data" / "processed" / "hospital_operations.csv", dtype={"facility_id": "string"}),
        "quality": json.loads((ROOT / "data" / "processed" / "data_quality.json").read_text()),
        "summary": json.loads((ROOT / "reports" / "first_analysis.json").read_text()),
        "statistics": json.loads((ROOT / "reports" / "statistical_tests.json").read_text()),
        "model": json.loads((ROOT / "reports" / "model_metrics.json").read_text()),
        "importance": pd.read_csv(ROOT / "reports" / "feature_importance.csv"),
        "volume": pd.read_csv(ROOT / "reports" / "sql_results" / "volume_aggregates.csv"),
        "states": pd.read_csv(ROOT / "reports" / "sql_results" / "state_aggregates.csv"),
        "types": pd.read_csv(ROOT / "reports" / "sql_results" / "type_aggregates.csv"),
        "ownership": pd.read_csv(ROOT / "reports" / "sql_results" / "ownership_aggregates.csv"),
    }


st.set_page_config(page_title="Hospital Operations Analytics", page_icon="🏥", layout="wide")
data = load_outputs()
operations = data["operations"]

st.sidebar.header("Aggregate analysis controls")
state_options = sorted(operations["state"].dropna().unique())
selected_states = st.sidebar.multiselect("States and territories", state_options, default=state_options)
volume_order = ["low", "medium", "high", "very high"]
available_volume = [value for value in volume_order if value in set(operations["ed_volume_category"].dropna())]
selected_volume = st.sidebar.multiselect("CMS ED volume category", available_volume, default=available_volume)
filtered = operations[
    operations["state"].isin(selected_states)
    & (operations["ed_volume_category"].isin(selected_volume) | operations["ed_volume_category"].isna())
]
st.sidebar.caption("Filters update aggregate descriptions only. Facility-level rankings are intentionally not provided.")

st.title("Healthcare & Hospital Operations Analytics")
st.caption("CMS facility-level operational reporting. Descriptive analytics—not clinical guidance or a hospital ranking.")

if filtered.empty:
    st.warning("Select at least one geographic and volume group.")
    st.stop()

reporting_time = filtered["ed_median_minutes"].dropna()
left_before_seen = filtered["left_before_seen_pct"].dropna()
cards = st.columns(5)
cards[0].metric("Registered facilities", f"{len(filtered):,}")
cards[1].metric("ED-time reporting", f"{len(reporting_time) / len(filtered):.1%}")
cards[2].metric("Median ED time", f"{reporting_time.median():.0f} min" if len(reporting_time) else "N/A")
cards[3].metric("Median left before seen", f"{left_before_seen.median():.1f}%" if len(left_before_seen) else "N/A")
cards[4].metric("Emergency services", f"{filtered['emergency_services'].eq('Yes').sum():,}")

overview, throughput, reporting, evidence, methodology = st.tabs(
    ["National overview", "Throughput patterns", "Reporting quality", "Evidence & model", "Data & methodology"]
)

with overview:
    type_summary = (
        filtered.groupby("hospital_type", as_index=False)
        .agg(facilities=("facility_id", "size"), reporting_ed_time=("ed_median_minutes", "count"))
        .sort_values("facilities", ascending=False)
    )
    wide_plotly(px.bar(type_summary, x="hospital_type", y="facilities", text_auto=True, title="Facilities by hospital type", labels={"hospital_type": "Hospital type"}))
    volume_summary = filtered.groupby("ed_volume_category", as_index=False).agg(facilities=("facility_id", "size"), median_ed_minutes=("ed_median_minutes", "median"))
    volume_summary["ed_volume_category"] = pd.Categorical(volume_summary["ed_volume_category"], volume_order, ordered=True)
    volume_summary = volume_summary.sort_values("ed_volume_category")
    wide_plotly(px.bar(volume_summary, x="ed_volume_category", y="median_ed_minutes", text_auto=".0f", title="Median reported ED visit time by volume group", labels={"ed_volume_category": "CMS volume category", "median_ed_minutes": "Median minutes"}))

with throughput:
    paired = filtered.dropna(subset=["ed_median_minutes", "left_before_seen_pct", "ed_volume_category"])
    wide_plotly(px.scatter(paired, x="ed_median_minutes", y="left_before_seen_pct", color="ed_volume_category", opacity=0.45, title="Reported ED time and left-before-seen percentage", labels={"ed_median_minutes": "Reported median ED minutes", "left_before_seen_pct": "Left before seen (%)", "ed_volume_category": "Volume"}))
    state_summary = (
        filtered.groupby("state", as_index=False)
        .agg(reporting_facilities=("ed_median_minutes", "count"), median_ed_minutes=("ed_median_minutes", "median"))
        .query("reporting_facilities >= 20")
        .sort_values("median_ed_minutes", ascending=False)
    )
    st.write("State aggregates below require at least 20 reporting facilities and remain unadjusted for case mix or local demand.")
    wide_dataframe(state_summary)

with reporting:
    coverage = (
        filtered.groupby("state", as_index=False)
        .agg(registered_facilities=("facility_id", "size"), reporting_ed_time=("ed_median_minutes", "count"))
    )
    coverage["coverage_pct"] = 100 * coverage["reporting_ed_time"] / coverage["registered_facilities"]
    coverage = coverage.query("registered_facilities >= 10").sort_values("coverage_pct")
    wide_plotly(px.bar(coverage, x="state", y="coverage_pct", title="ED-time reporting coverage by geography", labels={"coverage_pct": "Coverage (%)", "state": "State or territory"}))
    st.info("Missing and suppressed CMS values are displayed as unavailable and are never converted to zero.")

with evidence:
    statistics = data["statistics"]
    model = data["model"]
    metric_cards = st.columns(5)
    metric_cards[0].metric("Volume effect size", f"{statistics['ed_time_by_volume_kruskal_wallis']['epsilon_squared']:.3f}")
    metric_cards[1].metric("ED time / LWBS rho", f"{statistics['ed_time_vs_left_before_seen_spearman']['rho']:.3f}")
    metric_cards[2].metric("Model MAE", f"{model['test_mae_minutes']:.1f} min")
    metric_cards[3].metric("Baseline MAE", f"{model['median_baseline_test_mae_minutes']:.1f} min")
    metric_cards[4].metric("Model R²", f"{model['test_r2']:.3f}")
    importance = data["importance"].sort_values("mae_increase_mean")
    wide_plotly(px.bar(importance, x="mae_increase_mean", y="feature", orientation="h", error_x="mae_increase_std", title="Held-out permutation importance", labels={"mae_increase_mean": "Increase in MAE when permuted (minutes)"}))
    st.warning("The model estimates a reported operational measure from broad facility characteristics. It is not valid for hospital ranking, clinical decisions, staffing targets, or forecasting future performance.")

with methodology:
    st.markdown("""
    ### Reproducibility and responsible interpretation
    - Files are resolved dynamically from CMS metadata APIs and recorded with SHA-256 checksums.
    - The project uses public hospital-level records and contains no patient-level data or PHI.
    - `Not Available` and suppressed scores become missing values, not zeros.
    - OP_18b is a reported median ED visit-time measure; reporting periods, exclusions, and denominators follow CMS specifications.
    - Geographic and facility-type comparisons are unadjusted for case mix, local demand, staffing, referral patterns, or community resources.
    - Statistical associations are not causal effects.
    - The random model split cannot measure future-period drift because only one cross-sectional release is used.
    - Facility identifiers, names, overall ratings, and left-before-seen values are excluded from model features.
    """)
    wide_dataframe(pd.DataFrame([data["quality"]]))

