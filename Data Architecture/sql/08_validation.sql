-- Unique IDs and missing IDs
SELECT
    'respondents' AS table_name,
    COUNT(*) AS total_rows,
    COUNT(DISTINCT s007) AS unique_ids,
    COUNT(*) FILTER (WHERE s007 IS NULL) AS null_ids
FROM wvs.respondents

UNION ALL

SELECT
    'partner_expectations',
    COUNT(*),
    COUNT(DISTINCT s007),
    COUNT(*) FILTER (WHERE s007 IS NULL)
FROM wvs.partner_expectations;