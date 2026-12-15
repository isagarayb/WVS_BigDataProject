-- Generation Distributioin
SELECT
    'Main dataset' AS dataset,
    generation,
    COUNT(*) AS respondents
FROM wvs.respondents
GROUP BY generation

UNION ALL

SELECT
    'Partner expectations',
    r.generation,
    COUNT(*)
FROM wvs.partner_expectations p
JOIN wvs.respondents r
    ON p.s007 = r.s007
GROUP BY r.generation

ORDER BY dataset, generation;