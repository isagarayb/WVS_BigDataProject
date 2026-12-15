WITH country_results AS (
    SELECT
        country_alpha,
        survey_wave,
        sample_id,
        age_group,
        item_code,
        item_label,
        generation,

        SUM(weighted_responses) FILTER (
            WHERE response_code = 1
        ) AS weighted_very_important,

        SUM(weighted_responses)
            AS weighted_valid_responses,

        SUM(unweighted_responses)
            AS unweighted_valid_responses

    FROM wvs.v_weighted_partner_expectations

    WHERE response_code IN (1, 2, 3)
      AND generation IN ('Baby Boomers', 'Gen X')

    GROUP BY
        country_alpha,
        survey_wave,
        sample_id,
        age_group,
        item_code,
        item_label,
        generation
),

country_percentages AS (
    SELECT
        country_alpha,
        survey_wave,
        sample_id,
        age_group,
        item_code,
        item_label,
        generation,

        ROUND(
            100.0 * weighted_very_important
            / NULLIF(weighted_valid_responses, 0),
            2
        ) AS weighted_percentage,

        unweighted_valid_responses

    FROM country_results
)

SELECT
    country_alpha,
    survey_wave,
    sample_id,
    age_group,
    item_code,
    item_label,

    MAX(weighted_percentage) FILTER (
        WHERE generation = 'Baby Boomers'
    ) AS baby_boomers_percentage,

    MAX(weighted_percentage) FILTER (
        WHERE generation = 'Gen X'
    ) AS gen_x_percentage,

    ROUND(
        MAX(weighted_percentage) FILTER (
            WHERE generation = 'Gen X'
        ) -
        MAX(weighted_percentage) FILTER (
            WHERE generation = 'Baby Boomers'
        ),
        2
    ) AS difference_percentage_points,

    MAX(unweighted_valid_responses) FILTER (
        WHERE generation = 'Baby Boomers'
    ) AS baby_boomers_valid_responses,

    MAX(unweighted_valid_responses) FILTER (
        WHERE generation = 'Gen X'
    ) AS gen_x_valid_responses

FROM country_percentages

GROUP BY
    country_alpha,
    survey_wave,
    sample_id,
    age_group,
    item_code,
    item_label

HAVING
    COUNT(DISTINCT generation) = 2

ORDER BY
    country_alpha,
    survey_wave,
    sample_id,
    age_group,
    item_code;

