-- National facility coverage and selected measure availability.
SELECT
    COUNT(*) AS registered_facilities,
    SUM(CASE WHEN emergency_services = 'Yes' THEN 1 ELSE 0 END) AS facilities_with_emergency_services,
    SUM(CASE WHEN ed_median_minutes IS NOT NULL THEN 1 ELSE 0 END) AS facilities_reporting_ed_time,
    ROUND(100.0 * AVG(CASE WHEN ed_median_minutes IS NOT NULL THEN 1.0 ELSE 0.0 END), 2) AS ed_time_coverage_pct,
    SUM(CASE WHEN left_before_seen_pct IS NOT NULL THEN 1 ELSE 0 END) AS facilities_reporting_left_before_seen
FROM hospital_operations;

-- Emergency-department volume groups. Medians are computed in Python after this extract.
SELECT
    ed_volume_category,
    facility_id,
    state,
    hospital_type,
    hospital_ownership,
    ed_median_minutes,
    left_before_seen_pct
FROM hospital_operations
WHERE ed_volume_category IS NOT NULL;

-- State and territory reporting aggregates, excluding small reporting groups.
SELECT
    state,
    COUNT(*) AS registered_facilities,
    SUM(CASE WHEN ed_median_minutes IS NOT NULL THEN 1 ELSE 0 END) AS reporting_ed_time,
    ROUND(100.0 * AVG(CASE WHEN ed_median_minutes IS NOT NULL THEN 1.0 ELSE 0.0 END), 2) AS reporting_coverage_pct,
    ROUND(AVG(ed_median_minutes), 2) AS average_ed_minutes,
    ROUND(AVG(left_before_seen_pct), 2) AS average_left_before_seen_pct
FROM hospital_operations
GROUP BY state
HAVING SUM(CASE WHEN ed_median_minutes IS NOT NULL THEN 1 ELSE 0 END) >= 20
ORDER BY average_ed_minutes DESC;

-- Facility-type aggregates with sufficient reporting volume.
SELECT
    hospital_type,
    COUNT(*) AS registered_facilities,
    SUM(CASE WHEN ed_median_minutes IS NOT NULL THEN 1 ELSE 0 END) AS reporting_ed_time,
    ROUND(AVG(ed_median_minutes), 2) AS average_ed_minutes,
    ROUND(AVG(left_before_seen_pct), 2) AS average_left_before_seen_pct
FROM hospital_operations
GROUP BY hospital_type
HAVING SUM(CASE WHEN ed_median_minutes IS NOT NULL THEN 1 ELSE 0 END) >= 20
ORDER BY reporting_ed_time DESC;

-- Ownership aggregates with sufficient reporting volume.
SELECT
    hospital_ownership,
    COUNT(*) AS registered_facilities,
    SUM(CASE WHEN ed_median_minutes IS NOT NULL THEN 1 ELSE 0 END) AS reporting_ed_time,
    ROUND(AVG(ed_median_minutes), 2) AS average_ed_minutes,
    ROUND(AVG(left_before_seen_pct), 2) AS average_left_before_seen_pct
FROM hospital_operations
GROUP BY hospital_ownership
HAVING SUM(CASE WHEN ed_median_minutes IS NOT NULL THEN 1 ELSE 0 END) >= 20
ORDER BY reporting_ed_time DESC;

