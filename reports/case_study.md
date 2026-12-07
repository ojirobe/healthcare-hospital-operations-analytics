# Case study: interpreting public emergency-department measures responsibly

## Situation

A hospital-operations analyst wants to understand national ED reporting patterns without turning public quality data into an unsupported league table.

## Approach

The workflow downloads two current CMS Care Compare files, records provenance and checksums, validates facility identifiers and suppression values, and joins only three documented operational measures to hospital characteristics. SQL produces coverage and aggregate reporting tables. Nonparametric tests quantify group differences, while a bounded model estimates reported ED time from broad facility characteristics.

## Evidence

Among 5,435 registered facilities, 4,077 report numeric OP_18b values. The reporting-facility median is 149 minutes. Median time rises from 120 minutes in the low-volume group to 193.5 minutes in the very-high-volume group. Volume-group differences have epsilon-squared 0.437. Reported ED time and left-before-seen percentage have Spearman rho 0.555 across 3,756 facilities.

## Modelling result

The held-out model achieves MAE 25.21 minutes versus 38.71 for a training-median baseline, with R² 0.527. Volume category and hospital type contribute most to performance. Facility identity, names, overall ratings, and related outcome values are excluded.

## Operational interpretation

The results support questions about reporting completeness and broad throughput patterns. They do not identify the cause of delays or justify facility rankings. Volume, case mix, staffing, referral networks, behavioral-health boarding, discharge constraints, and local resources can all affect observed measures.

## Recommendation

Use the dashboard as a descriptive screening tool. Any follow-up should return to CMS definitions and footnotes, incorporate local operational data, compare like-with-like facilities, and involve clinical and operational reviewers. Longitudinal monitoring should distinguish reporting changes from real process changes.

## Limitations

Only one cross-sectional CMS release is analyzed. The model is explanatory demonstration, not a forecast. Public measures may be suppressed or unavailable and can use differing reporting periods and eligibility rules. No patient-level outcomes or protected health information are present.

