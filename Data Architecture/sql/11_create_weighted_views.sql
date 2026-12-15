-- 11_create_weighted_views.sql
-- World Values Survey - Relationship Research Project
--
-- Purpose:
-- Create reusable weighted analytical views.
--
-- Weight: S018 (Equilibrated weight-1000)
-- Wave: S002VS
-- Sample identifier: S021
-- Respondent age: X003
--
-- The views preserve country, wave and sample distinctions.
-- S018 weighted totals are analytical weights, not population
-- counts. Results are calculated within each sample.


-- VIEW 1: Weighted respondent profile
-- Groups respondents by country, wave, sample, generation
-- and age group.

CREATE OR REPLACE VIEW wvs.v_weighted_respondent_profile AS

SELECT
    r.country_alpha,
    r.s002vs AS survey_wave,
    r.s021 AS sample_id,
    r.generation,

    CASE
        WHEN r.x003 BETWEEN 18 AND 29 THEN '18-29'
        WHEN r.x003 BETWEEN 30 AND 44 THEN '30-44'
        WHEN r.x003 BETWEEN 45 AND 59 THEN '45-59'
        WHEN r.x003 >= 60 THEN '60+'
    END AS age_group,

    COUNT(*) AS unweighted_respondents,

    ROUND(SUM(r.s018), 3) AS weighted_respondents,

    ROUND(
        SUM(r.x003::numeric * r.s018)
        / NULLIF(SUM(r.s018), 0),
        2
    ) AS weighted_average_age

FROM wvs.respondents AS r

WHERE
    r.x003 >= 18
    AND r.s018 > 0
    AND r.s002vs IS NOT NULL
    AND r.s021 IS NOT NULL
    AND r.generation IS NOT NULL

GROUP BY
    r.country_alpha,
    r.s002vs,
    r.s021,
    r.generation,
    CASE
        WHEN r.x003 BETWEEN 18 AND 29 THEN '18-29'
        WHEN r.x003 BETWEEN 30 AND 44 THEN '30-44'
        WHEN r.x003 BETWEEN 45 AND 59 THEN '45-59'
        WHEN r.x003 >= 60 THEN '60+'
    END;


-- VIEW 2: Weighted partner-expectation distribution
-- Converts the six partner-expectation variables into
-- a long format and calculates weighted response percentages.
--
-- Only substantive response codes 1, 2 and 3 are included.
-- Special missing codes are excluded from the denominator.

CREATE OR REPLACE VIEW wvs.v_weighted_partner_expectations AS

WITH respondent_items AS (

    SELECT
        r.country_alpha,
        r.s002vs AS survey_wave,
        r.s021 AS sample_id,
        r.generation,

        CASE
            WHEN r.x003 BETWEEN 18 AND 29 THEN '18-29'
            WHEN r.x003 BETWEEN 30 AND 44 THEN '30-44'
            WHEN r.x003 BETWEEN 45 AND 59 THEN '45-59'
            WHEN r.x003 >= 60 THEN '60+'
        END AS age_group,

        r.s018 AS survey_weight,

        item.item_code,
        item.item_label,
        item.response_code

    FROM wvs.respondents AS r

    INNER JOIN wvs.partner_expectations AS p
        ON r.s007 = p.s007

    CROSS JOIN LATERAL (
        VALUES
            ('D027', 'Faithfulness', p.d027),
            ('D028', 'Adequate income', p.d028),
            ('D029', 'Same social background', p.d029),
            ('D030', 'Respect and appreciation', p.d030),
            ('D031', 'Religious beliefs', p.d031),
            ('D043', 'Common tastes and interests', p.d043)
    ) AS item(item_code, item_label, response_code)

    WHERE
        r.x003 >= 18
        AND r.s018 > 0
        AND r.s002vs IS NOT NULL
        AND r.s021 IS NOT NULL
        AND r.generation IS NOT NULL
        AND item.response_code IN (1, 2, 3)
),

weighted_counts AS (

    SELECT
        country_alpha,
        survey_wave,
        sample_id,
        generation,
        age_group,
        item_code,
        item_label,
        response_code,

        COUNT(*) AS unweighted_responses,

        SUM(survey_weight) AS weighted_responses

    FROM respondent_items

    GROUP BY
        country_alpha,
        survey_wave,
        sample_id,
        generation,
        age_group,
        item_code,
        item_label,
        response_code
)

SELECT
    country_alpha,
    survey_wave,
    sample_id,
    generation,
    age_group,
    item_code,
    item_label,
    response_code,

    unweighted_responses,

    ROUND(weighted_responses, 3) AS weighted_responses,

    ROUND(
        100.0 * weighted_responses
        / NULLIF(
            SUM(weighted_responses) OVER (
                PARTITION BY
                    country_alpha,
                    survey_wave,
                    sample_id,
                    generation,
                    age_group,
                    item_code
            ),
            0
        ),
        2
    ) AS weighted_percentage

FROM weighted_counts;

-- VIEW 3: Weighted generation comparison
--
-- Purpose:
-- Compare the representation of each generation across
-- countries, survey waves, samples and age groups.
--
-- Weighted percentages show each generation's share of the
-- weighted respondents within its country/sample/age group.

CREATE OR REPLACE VIEW wvs.v_weighted_generation_comparison AS

WITH generation_counts AS (

    SELECT
        r.country_alpha,
        r.s002vs AS survey_wave,
        r.s021 AS sample_id,
        r.generation,

        CASE
            WHEN r.x003 BETWEEN 18 AND 29 THEN '18-29'
            WHEN r.x003 BETWEEN 30 AND 44 THEN '30-44'
            WHEN r.x003 BETWEEN 45 AND 59 THEN '45-59'
            WHEN r.x003 >= 60 THEN '60+'
        END AS age_group,

        COUNT(*) AS unweighted_respondents,
        SUM(r.s018) AS weighted_respondents

    FROM wvs.respondents AS r

    WHERE
        r.x003 >= 18
        AND r.s018 > 0
        AND r.s002vs IS NOT NULL
        AND r.s021 IS NOT NULL
        AND r.generation IS NOT NULL

    GROUP BY
        r.country_alpha,
        r.s002vs,
        r.s021,
        r.generation,
        CASE
            WHEN r.x003 BETWEEN 18 AND 29 THEN '18-29'
            WHEN r.x003 BETWEEN 30 AND 44 THEN '30-44'
            WHEN r.x003 BETWEEN 45 AND 59 THEN '45-59'
            WHEN r.x003 >= 60 THEN '60+'
        END
)

SELECT
    country_alpha,
    survey_wave,
    sample_id,
    generation,
    age_group,
    unweighted_respondents,

    ROUND(weighted_respondents, 3) AS weighted_respondents,

    ROUND(
        100.0 * weighted_respondents
        / NULLIF(
            SUM(weighted_respondents) OVER (
                PARTITION BY
                    country_alpha,
                    survey_wave,
                    sample_id,
                    age_group
            ),
            0
        ),
        2
    ) AS weighted_generation_percentage

FROM generation_counts;

-- VIEW 4: Partner expectations - response code 1 comparison
--
-- Purpose:
-- Compare the weighted percentage of valid responses coded 1
-- across generations, countries, survey waves and age groups.
--
-- This is a focused subset of View 2.
-- It does not assume a meaning for response code 1 beyond
-- the original WVS coding.

CREATE OR REPLACE VIEW wvs.v_weighted_partner_code1_comparison AS

SELECT
    country_alpha,
    survey_wave,
    sample_id,
    generation,
    age_group,
    item_code,
    item_label,

    unweighted_responses AS unweighted_code1_responses,
    weighted_responses AS weighted_code1_responses,

    weighted_percentage AS weighted_code1_percentage

FROM wvs.v_weighted_partner_expectations

WHERE response_code = 1;