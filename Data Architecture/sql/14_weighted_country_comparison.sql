SELECT
    country_alpha,
    survey_wave,
    sample_id,
    age_group,
    item_code,
    item_label,
    generation,

    ROUND(
        SUM(
            CASE
                WHEN response_code = 1 THEN weighted_responses
                ELSE 0
            END
        ),
        3
    ) AS weighted_very_important,

    ROUND(
        SUM(weighted_responses),
        3
    ) AS weighted_valid_responses,

    ROUND(
        100.0 * SUM(
            CASE
                WHEN response_code = 1 THEN weighted_responses
                ELSE 0
            END
        ) / NULLIF(SUM(weighted_responses), 0),
        2
    ) AS weighted_very_important_percentage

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

ORDER BY
    country_alpha,
    survey_wave,
    sample_id,
    age_group,
    item_code,
    generation;

