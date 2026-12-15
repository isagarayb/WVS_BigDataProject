SELECT
    generation,
    age_group,
    COUNT(DISTINCT country_alpha) AS countries,
    COUNT(DISTINCT survey_wave) AS survey_waves,
    SUM(unweighted_responses) AS respondents
FROM wvs.v_weighted_partner_expectations
WHERE item_code = 'D027'
  AND response_code IN (1, 2, 3)
  AND generation IN ('Baby Boomers', 'Gen X')
GROUP BY
    generation,
    age_group
ORDER BY
    age_group,
    generation;