# Data sources and attribution

## CMS Hospital General Information

- Publisher: Centers for Medicare & Medicaid Services (CMS)
- Dataset identifier: `xubh-q36u`
- Landing page: https://data.cms.gov/provider-data/dataset/xubh-q36u
- Metadata API: https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/xubh-q36u
- Description: Medicare-registered hospitals, addresses, facility characteristics, and overall hospital ratings.

## CMS Timely and Effective Care – Hospital

- Publisher: Centers for Medicare & Medicaid Services (CMS)
- Dataset identifier: `yv7e-xc69`
- Landing page: https://data.cms.gov/provider-data/dataset/yv7e-xc69
- Metadata API: https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/yv7e-xc69
- Description: provider-level measures covering emergency-department care and other timely/effective-care topics.

`src/acquire_data.py` reads the CMS metadata APIs each time, resolves the current official CSV URLs, downloads both files, and records retrieval timestamps and SHA-256 checksums.

## Responsible-use limitations

- These are public hospital-level data, not patient-level clinical records.
- CMS measures have different reporting periods, denominators, exclusions, and suppression rules.
- Missing or suppressed values must not be treated as zero performance.
- Observational comparisons do not establish that facility characteristics cause outcomes.
- The project must not present a simplified “best hospital” ranking or clinical recommendation.
- Patients and clinicians should use authoritative CMS detail pages and clinical context for real care decisions.

