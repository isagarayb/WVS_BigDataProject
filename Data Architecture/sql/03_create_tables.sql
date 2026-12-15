-- World Values Survey - Database Table Creation
-- Database: wvs_relationships
-- Schema: wvs

-- Create the schema if it does not already exist
CREATE SCHEMA IF NOT EXISTS wvs;


-- 1. STAGING TABLE: MAIN CSV
-- All columns are TEXT during initial import

CREATE TABLE IF NOT EXISTS wvs.stg_main (
    country_alpha TEXT,
    s007 TEXT,
    s020 TEXT,
    s024 TEXT,
    s025 TEXT,
    a001 TEXT,
    d027 TEXT,
    d028 TEXT,
    d029 TEXT,
    d030 TEXT,
    d031 TEXT,
    d043 TEXT,
    f135a TEXT,
    x001 TEXT,
    x002 TEXT,
    x003 TEXT,
    x007 TEXT,
    x011 TEXT,
    generation TEXT,
    s018 TEXT,
    s021 TEXT,
    s002vs TEXT
);

-- Add new columns if the staging table already exists
ALTER TABLE wvs.stg_main
ADD COLUMN IF NOT EXISTS s018 TEXT;

ALTER TABLE wvs.stg_main
ADD COLUMN IF NOT EXISTS s021 TEXT;

ALTER TABLE wvs.stg_main
ADD COLUMN IF NOT EXISTS s002vs TEXT;


-- 2. STAGING TABLE: PARTNER EXPECTATIONS CSV

CREATE TABLE IF NOT EXISTS wvs.stg_partner_expectations (
    country_alpha TEXT,
    s007 TEXT,
    s020 TEXT,
    s024 TEXT,
    s025 TEXT,
    a001 TEXT,
    d027 TEXT,
    d028 TEXT,
    d029 TEXT,
    d030 TEXT,
    d031 TEXT,
    d043 TEXT,
    f135a TEXT,
    x001 TEXT,
    x002 TEXT,
    x003 TEXT,
    x007 TEXT,
    x011 TEXT,
    generation TEXT
);


-- 3. FINAL TABLE: RESPONDENTS
-- One row per respondent

CREATE TABLE IF NOT EXISTS wvs.respondents (
    s007 TEXT PRIMARY KEY,
    country_alpha VARCHAR(3),
    s020 INTEGER,
    s024 INTEGER,
    s025 INTEGER,
    a001 SMALLINT,
    f135a SMALLINT,
    x001 SMALLINT,
    x002 INTEGER,
    x003 INTEGER,
    x007 SMALLINT,
    x011 NUMERIC(5,1),
    generation VARCHAR(20),
    s018 NUMERIC(12,6),
    s021 TEXT,
    s002vs INTEGER
);

-- Add new columns if the respondents table already exists
ALTER TABLE wvs.respondents
ADD COLUMN IF NOT EXISTS s018 NUMERIC(12,6);

ALTER TABLE wvs.respondents
ADD COLUMN IF NOT EXISTS s021 TEXT;

ALTER TABLE wvs.respondents
ADD COLUMN IF NOT EXISTS s002vs INTEGER;


-- 4. FINAL TABLE: PARTNER EXPECTATIONS
-- One row per respondent with partner data

CREATE TABLE IF NOT EXISTS wvs.partner_expectations (
    s007 TEXT PRIMARY KEY,
    d027 SMALLINT,
    d028 SMALLINT,
    d029 SMALLINT,
    d030 SMALLINT,
    d031 SMALLINT,
    d043 SMALLINT,

    CONSTRAINT fk_partner_respondent
        FOREIGN KEY (s007)
        REFERENCES wvs.respondents (s007)
);
