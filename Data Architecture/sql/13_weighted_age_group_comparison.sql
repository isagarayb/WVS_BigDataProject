SELECT
    survey_wave,
    age_group,
    item_code,
    item_label,
    generation,

    SUM(weighted_responses) FILTER (
        WHERE response_code = 1
    ) AS weighted_very_important,

    SUM(weighted_responses) AS weighted_valid_responses,

    ROUND(
        100.0 *
        SUM(weighted_responses) FILTER (
            WHERE response_code = 1
        ) /
        NULLIF(SUM(weighted_responses), 0),
        2
    ) AS weighted_very_important_percentage

FROM wvs.v_weighted_partner_expectations

WHERE response_code IN (1, 2, 3)
  AND generation IN ('Baby Boomers', 'Gen X')
  AND age_group = '18-29'

GROUP BY
    survey_wave,
    age_group,
    item_code,
    item_label,
    generation

ORDER BY
    survey_wave,
    age_group,
    item_code,
    generation;

