-- 06_validate_data.sql
-- Validate the imported WVS database, including S018, S021 and S002VS.

-- 1. Check row counts in all four tables
SELECT 'stg_main' AS table_name, COUNT(*) AS row_count
FROM wvs.stg_main
UNION ALL
SELECT 'stg_partner_expectations', COUNT(*)
FROM wvs.stg_partner_expectations
UNION ALL
SELECT 'respondents', COUNT(*)
FROM wvs.respondents
UNION ALL
SELECT 'partner_expectations', COUNT(*)
FROM wvs.partner_expectations;


-- 2. Check respondent IDs: total, unique and missing
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT s007) AS unique_ids,
    COUNT(*) FILTER (WHERE s007 IS NULL) AS null_ids
FROM wvs.respondents;


-- 3. Check partner expectation IDs
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT s007) AS unique_ids,
    COUNT(*) FILTER (WHERE s007 IS NULL) AS null_ids
FROM wvs.partner_expectations;


-- 4. Check that every partner record matches a respondent
SELECT
    COUNT(*) AS partner_records,
    COUNT(r.s007) AS matched_respondents,
    COUNT(*) - COUNT(r.s007) AS unmatched_records
FROM wvs.partner_expectations p
LEFT JOIN wvs.respondents r
    ON p.s007 = r.s007;


-- 5. Count respondents by generation
SELECT
    generation,
    COUNT(*) AS respondents
FROM wvs.respondents
GROUP BY generation
ORDER BY generation;


-- 6. Count partner expectation respondents by generation
SELECT
    r.generation,
    COUNT(*) AS respondents
FROM wvs.partner_expectations p
JOIN wvs.respondents r
    ON p.s007 = r.s007
GROUP BY r.generation
ORDER BY r.generation;


-- 7. Check valid and missing responses for each partner item
SELECT
    item,
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (WHERE response IN (1, 2, 3)) AS valid_responses,
    COUNT(*) FILTER (
        WHERE response NOT IN (1, 2, 3) OR response IS NULL
    ) AS other_or_missing,
    COUNT(DISTINCT response) AS distinct_values
FROM wvs.partner_expectations p
CROSS JOIN LATERAL (
    VALUES
        ('D027', p.d027),
        ('D028', p.d028),
        ('D029', p.d029),
        ('D030', p.d030),
        ('D031', p.d031),
        ('D043', p.d043)
) AS v(item, response)
GROUP BY item
ORDER BY item;


-- 8. Check missing values in each partner expectation column
SELECT
    COUNT(*) FILTER (WHERE d027 IS NULL) AS d027_nulls,
    COUNT(*) FILTER (WHERE d028 IS NULL) AS d028_nulls,
    COUNT(*) FILTER (WHERE d029 IS NULL) AS d029_nulls,
    COUNT(*) FILTER (WHERE d030 IS NULL) AS d030_nulls,
    COUNT(*) FILTER (WHERE d031 IS NULL) AS d031_nulls,
    COUNT(*) FILTER (WHERE d043 IS NULL) AS d043_nulls
FROM wvs.partner_expectations;
