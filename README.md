# Healthcare & Hospital Operations Analytics

**Live dashboard:** [healthcare-hospital-operations-analytics-ojirobe.streamlit.app](https://healthcare-hospital-operations-analytics-ojirobe.streamlit.app/)

Project 5 of a five-project analytics portfolio. This repository implements a reproducible hospital-operations workflow using official CMS Care Compare data, SQL, statistical testing, a carefully bounded predictive model, an aggregate Streamlit dashboard, and automated tests.

> Public facility-level analysis only. This project contains no patient records or protected health information. It is not clinical guidance, a hospital ranking, or a basis for care, staffing, reimbursement, or regulatory decisions.

## Business questions

1. How complete is hospital reporting for selected emergency-department measures?
2. How does reported median ED visit time vary across CMS volume groups, facility types, and geographies?
3. How strongly is ED visit time associated with the percentage leaving before being seen?
4. Can broad facility characteristics explain part of the variation in reported ED time without using facility identity or related outcome measures?
5. Which limitations prevent these public measures from supporting causal conclusions or simplified rankings?

## Official CMS sources

- [Hospital General Information](https://data.cms.gov/provider-data/dataset/xubh-q36u), dataset `xubh-q36u`.
- [Timely and Effective Care – Hospital](https://data.cms.gov/provider-data/dataset/yv7e-xc69), dataset `yv7e-xc69`.

The acquisition pipeline resolves the current CSV links from CMS metadata APIs and records release dates, retrieval time, file sizes, and SHA-256 checksums. The selected operational measures are:

- `EDV`: CMS emergency-department volume category.
- `OP_18b`: reported median time spent in the ED before leaving, excluding transfers and psychiatric/mental-health patients.
- `OP_22`: reported percentage leaving before being seen.

See [data/SOURCES.md](data/SOURCES.md) for attribution and responsible-use limitations.

## Validated data

- 5,435 Medicare-registered hospital facilities across 56 states and territories.
- 161,313 timely/effective-care rows across 4,655 reporting facilities.
- 4,077 facilities with numeric OP_18b ED-time values: 75.01% of registered facilities.
- 3,806 facilities with numeric OP_22 left-before-seen values.
- No duplicate selected facility/measure pairs.
- `Not Available` and suppressed values are missing, never zero.
- Zero patient-level records.

## Executed operational findings

The national median OP_18b value among reporting facilities is 149 minutes, with an interquartile range of 119–188 minutes.

| CMS ED volume group | Reporting facilities | Median ED minutes | Median left-before-seen |
|---|---:|---:|---:|
| Low | 1,597 | 120.0 | 1.0% |
| Medium | 908 | 164.5 | 2.0% |
| High | 549 | 190.0 | 2.0% |
| Very high | 702 | 193.5 | 2.0% |

These unadjusted aggregates reflect both operational conditions and structural differences. They do not establish that volume causes longer visits.

## Statistical evidence

- ED time across volume groups: Kruskal–Wallis `p < 0.001`, epsilon-squared `0.437`.
- ED time across hospital types with at least 20 reporting facilities: `p < 0.001`, epsilon-squared `0.356`.
- ED time versus left-before-seen rate: Spearman rho `0.555`, `n = 3,756`, `p < 0.001`.

The analyses do not adjust for case mix, local demand, staffing, referral patterns, community resources, measure exclusions, or multiple comparisons. Statistical association is not causal evidence.

## Bounded modelling exercise

The modelling objective is to estimate reported OP_18b minutes from broad facility characteristics—not to predict care for a patient or rank hospitals. Features are state, hospital type, ownership, emergency-service indicator, and CMS ED volume category.

Facility ID, facility name, overall rating, and left-before-seen values are explicitly excluded. A fixed 60/20/20 train/validation/test design selects tree depth on validation data and reports final metrics once on the test partition.

| Held-out metric | Result |
|---|---:|
| Model MAE | 25.21 minutes |
| Median-baseline MAE | 38.71 minutes |
| RMSE | 33.65 minutes |
| R² | 0.527 |

Permutation importance identifies ED volume category and hospital type as the strongest predictive inputs. Importance measures model reliance, not causal influence. Because only one cross-sectional release is used, the split does not estimate future-period drift.

## Project structure

```text
app.py                       Streamlit entry point
dashboards/app.py            Aggregate operations dashboard
data/SOURCES.md              CMS attribution and limitations
src/acquire_data.py          Dynamic CMS downloads and checksums
src/prepare_data.py          Validation, normalization, and SQLite
src/first_analysis.py        First executed operations analysis
src/run_sql_analysis.py      Reusable SQL reporting
src/statistical_analysis.py  Nonparametric tests and effect sizes
src/train_model.py           Bounded regression and explainability
sql/operations_analysis.sql  Operational SQL queries
tests/                       Data, modelling, privacy, and app tests
reports/                     Executed aggregate evidence
```

## Reproduce

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt

python src/acquire_data.py
python src/prepare_data.py
python src/first_analysis.py
python src/run_sql_analysis.py
python src/statistical_analysis.py
python src/train_model.py

pytest -q
streamlit run app.py
```

## Responsible interpretation

- Do not convert missing or suppressed measures to zero.
- Do not infer individual patient experience from facility aggregates.
- Do not interpret unadjusted geographic differences as quality rankings.
- Do not use the model for clinical, staffing, reimbursement, accreditation, or regulatory decisions.
- Review CMS measure definitions, reporting periods, denominators, exclusions, and footnotes before operational use.
- A real operational program would require longitudinal releases, case-mix adjustment, local validation, governance, and clinical and operational review.

