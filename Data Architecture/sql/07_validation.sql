-- Final table row count validation
SELECT
    'respondents' AS table_name,
    COUNT(*) AS row_count
FROM wvs.respondents

UNION ALL

SELECT
    'partner_expectations',
    COUNT(*)
FROM wvs.partner_expectations;