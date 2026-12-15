-- 05_import_data.sql
-- Transfer data from staging tables into final tables.
-- Uses s007 to identify each respondent.

BEGIN;

-- 1. Load respondent records
INSERT INTO wvs.respondents (
    s007,
    country_alpha,
    s020,
    s024,
    s025,
    a001,
    f135a,
    x001,
    x002,
    x003,
    x007,
    x011,
    generation,
    s018,
    s021,
    s002vs
)
SELECT
    s007,
    country_alpha,
    NULLIF(TRIM(s020), '')::integer,
    NULLIF(TRIM(s024), '')::integer,
    NULLIF(TRIM(s025), '')::integer,
    NULLIF(TRIM(a001), '')::numeric::smallint,
    NULLIF(TRIM(f135a), '')::numeric::smallint,
    NULLIF(TRIM(x001), '')::numeric::smallint,
    NULLIF(TRIM(x002), '')::integer,
    NULLIF(TRIM(x003), '')::integer,
    NULLIF(TRIM(x007), '')::numeric::smallint,
    NULLIF(TRIM(x011), '')::numeric(5,1),
    generation,
    NULLIF(TRIM(s018), '')::numeric(12,6),
    NULLIF(TRIM(s021), ''),
    NULLIF(TRIM(s002vs), '')::integer
FROM wvs.stg_main

ON CONFLICT (s007) DO UPDATE SET
    country_alpha = EXCLUDED.country_alpha,
    s020 = EXCLUDED.s020,
    s024 = EXCLUDED.s024,
    s025 = EXCLUDED.s025,
    a001 = EXCLUDED.a001,
    f135a = EXCLUDED.f135a,
    x001 = EXCLUDED.x001,
    x002 = EXCLUDED.x002,
    x003 = EXCLUDED.x003,
    x007 = EXCLUDED.x007,
    x011 = EXCLUDED.x011,
    generation = EXCLUDED.generation,
    s018 = EXCLUDED.s018,
    s021 = EXCLUDED.s021,
    s002vs = EXCLUDED.s002vs;


-- 2. Load partner expectation records
INSERT INTO wvs.partner_expectations (
    s007,
    d027,
    d028,
    d029,
    d030,
    d031,
    d043
)
SELECT
    s007,
    NULLIF(TRIM(d027), '')::numeric::smallint,
    NULLIF(TRIM(d028), '')::numeric::smallint,
    NULLIF(TRIM(d029), '')::numeric::smallint,
    NULLIF(TRIM(d030), '')::numeric::smallint,
    NULLIF(TRIM(d031), '')::numeric::smallint,
    NULLIF(TRIM(d043), '')::numeric::smallint
FROM wvs.stg_partner_expectations

ON CONFLICT (s007) DO UPDATE SET
    d027 = EXCLUDED.d027,
    d028 = EXCLUDED.d028,
    d029 = EXCLUDED.d029,
    d030 = EXCLUDED.d030,
    d031 = EXCLUDED.d031,
    d043 = EXCLUDED.d043;

COMMIT;
