-- Verify project database and schema

SELECT current_database();

SELECT schema_name
FROM information_schema.schemata
WHERE schema_name = 'wvs';