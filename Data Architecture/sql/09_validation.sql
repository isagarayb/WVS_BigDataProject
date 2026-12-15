-- Foreign-key relationship
SELECT
    COUNT(*) AS partner_records,
    COUNT(r.s007) AS matched_respondents,
    COUNT(*) - COUNT(r.s007) AS unmatched_records
FROM wvs.partner_expectations p
LEFT JOIN wvs.respondents r
    ON p.s007 = r.s007;