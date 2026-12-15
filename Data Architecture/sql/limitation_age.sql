SELECT
    generation,
    age_group,
    COUNT(DISTINCT country_alpha) AS countries,
    COUNT(DISTINCT survey_wave) AS survey_waves,
    SUM(unweighted_respondents) AS respondents
FROM wvs.v_weighted_respondent_profile
WHERE generation IN ('Baby Boomers', 'Gen X')
GROUP BY generation, age_group
ORDER BY age_group, generation;