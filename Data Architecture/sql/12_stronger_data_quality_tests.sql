-- WVS Relationship Project
-- Stronger data-quality test suite
-- Database: wvs_relationships
-- Schema: wvs
--
-- READ-ONLY: this script does not alter or delete database data.
-- Run in VS Code / SQLTools against wvs_relationships.
--
-- Expected baseline for the current project extract:
--   respondents:         363,149
--   partner_expectations: 10,272
--
-- If the source dataset is intentionally refreshed, update these baseline
-- counts before using the row-count checks.

WITH checks AS (

    -- 1. Expected row counts
    SELECT
        '01 - Respondent row count' AS test_name,
        CASE WHEN (SELECT COUNT(*) FROM wvs.respondents) = 363149
             THEN 'PASS' ELSE 'FAIL' END AS status,
        (SELECT COUNT(*)::text FROM wvs.respondents) AS observed_value,
        'Expected 363149' AS expected_value

    UNION ALL
    SELECT
        '02 - Partner expectation row count',
        CASE WHEN (SELECT COUNT(*) FROM wvs.partner_expectations) = 10272
             THEN 'PASS' ELSE 'FAIL' END,
        (SELECT COUNT(*)::text FROM wvs.partner_expectations),
        'Expected 10272'

    -- 2. Primary-key completeness and uniqueness
    UNION ALL
    SELECT
        '03 - Respondent IDs are not NULL',
        CASE WHEN COUNT(*) FILTER (WHERE s007 IS NULL) = 0
             THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*) FILTER (WHERE s007 IS NULL)::text,
        'Expected 0 NULL IDs'
    FROM wvs.respondents

    UNION ALL
    SELECT
        '04 - Respondent IDs are unique',
        CASE WHEN COUNT(*) = COUNT(DISTINCT s007)
             THEN 'PASS' ELSE 'FAIL' END,
        (COUNT(*) - COUNT(DISTINCT s007))::text,
        'Expected 0 duplicate IDs'
    FROM wvs.respondents

    -- 3. Referential integrity
    UNION ALL
    SELECT
        '05 - Partner records have a matching respondent',
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*)::text,
        'Expected 0 orphan partner records'
    FROM wvs.partner_expectations p
    LEFT JOIN wvs.respondents r ON r.s007 = p.s007
    WHERE r.s007 IS NULL

    UNION ALL
    SELECT
        '06 - Partner table contains no duplicate respondent IDs',
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*)::text,
        'Expected 0 duplicate IDs'
    FROM (
        SELECT s007
        FROM wvs.partner_expectations
        GROUP BY s007
        HAVING COUNT(*) > 1
    ) duplicates

    -- 4. Required analytical metadata
    UNION ALL
    SELECT
        '07 - S018 survey weight is populated',
        CASE WHEN COUNT(*) FILTER (WHERE s018 IS NULL OR s018 <= 0) = 0
             THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*) FILTER (WHERE s018 IS NULL OR s018 <= 0)::text,
        'Expected 0 NULL or non-positive weights'
    FROM wvs.respondents

    UNION ALL
    SELECT
        '08 - S021 sample identifier is populated',
        CASE WHEN COUNT(*) FILTER (WHERE s021 IS NULL OR BTRIM(s021) = '') = 0
             THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*) FILTER (WHERE s021 IS NULL OR BTRIM(s021) = '')::text,
        'Expected 0 missing sample identifiers'
    FROM wvs.respondents

    UNION ALL
    SELECT
        '09 - S002VS survey wave is populated',
        CASE WHEN COUNT(*) FILTER (WHERE s002vs IS NULL) = 0
             THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*) FILTER (WHERE s002vs IS NULL)::text,
        'Expected 0 missing wave identifiers'
    FROM wvs.respondents

    -- 5. Demographic consistency
    UNION ALL
    SELECT
        '10 - Respondents meet adult-age filter',
        CASE WHEN COUNT(*) FILTER (WHERE x003 IS NULL OR x003 < 18 OR x003 > 120) = 0
             THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*) FILTER (WHERE x003 IS NULL OR x003 < 18 OR x003 > 120)::text,
        'Expected 0 missing or implausible ages (18-120)'
    FROM wvs.respondents

    UNION ALL
    SELECT
        '11 - Generation agrees with birth-year classification',
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*)::text,
        'Expected 0 mismatches'
    FROM wvs.respondents
    WHERE x002 BETWEEN 1946 AND 2012
      AND generation IS DISTINCT FROM
          CASE
              WHEN x002 BETWEEN 1946 AND 1964 THEN 'Baby Boomers'
              WHEN x002 BETWEEN 1965 AND 1980 THEN 'Gen X'
              WHEN x002 BETWEEN 1981 AND 1996 THEN 'Millennials'
              WHEN x002 BETWEEN 1997 AND 2012 THEN 'Gen Z'
              ELSE 'Outside defined generations'
          END

    -- 6. Partner-expectation population and response-code checks
    UNION ALL
    SELECT
        '12 - Partner expectation records belong to Baby Boomers or Gen X',
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*)::text,
        'Expected 0 records from other generations'
    FROM wvs.partner_expectations p
    JOIN wvs.respondents r ON r.s007 = p.s007
    WHERE r.generation NOT IN ('Baby Boomers', 'Gen X')
       OR r.generation IS NULL

    UNION ALL
    SELECT
        '13 - Partner responses use documented codes or WVS missing codes',
        CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END,
        COUNT(*)::text,
        'Expected 0 unexpected response codes'
    FROM wvs.partner_expectations p
    CROSS JOIN LATERAL (
        VALUES (p.d027), (p.d028), (p.d029),
               (p.d030), (p.d031), (p.d043)
    ) AS answers(response_code)
    WHERE answers.response_code IS NOT NULL
      AND answers.response_code NOT IN (1, 2, 3, -1, -2, -3, -4, -5)
)
SELECT test_name, status, observed_value, expected_value
FROM checks
ORDER BY test_name;


-- SUPPLEMENTARY DIAGNOSTICS (not PASS/FAIL tests)
-- These describe the current data and help document the test results.

-- A. Counts by generation
SELECT generation, COUNT(*) AS respondent_count
FROM wvs.respondents
GROUP BY generation
ORDER BY generation;

-- B. Counts by survey wave
SELECT s002vs AS survey_wave, COUNT(*) AS respondent_count
FROM wvs.respondents
GROUP BY s002vs
ORDER BY s002vs;

-- C. Sample identifiers by survey wave
SELECT s002vs AS survey_wave,
       COUNT(DISTINCT s021) AS distinct_sample_ids
FROM wvs.respondents
GROUP BY s002vs
ORDER BY s002vs;

-- D. Valid partner-response counts by question.
-- Codes 1, 2 and 3 are treated as substantive responses;
-- -1 to -5 are WVS special missing-value codes.
SELECT question_code, COUNT(*) AS valid_response_count
FROM (
    SELECT 'D027' AS question_code, d027 AS response_code FROM wvs.partner_expectations
    UNION ALL SELECT 'D028', d028 FROM wvs.partner_expectations
    UNION ALL SELECT 'D029', d029 FROM wvs.partner_expectations
    UNION ALL SELECT 'D030', d030 FROM wvs.partner_expectations
    UNION ALL SELECT 'D031', d031 FROM wvs.partner_expectations
    UNION ALL SELECT 'D043', d043 FROM wvs.partner_expectations
) q
WHERE response_code IN (1, 2, 3)
GROUP BY question_code
ORDER BY question_code;
