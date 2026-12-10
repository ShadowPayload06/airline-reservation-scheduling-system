-- psql parameters: region_host, region_port, region_db, region_user and region_password.
-- Prepare a separate regional database with sql/region_fixture.sql first.
-- Enter the credential locally. Do not paste a password into the demo page.
CREATE EXTENSION IF NOT EXISTS postgres_fdw;
CREATE SCHEMA IF NOT EXISTS airline_region;
CREATE SERVER IF NOT EXISTS airline_south FOREIGN DATA WRAPPER postgres_fdw OPTIONS(host :'region_host',port :'region_port',dbname :'region_db');
CREATE USER MAPPING IF NOT EXISTS FOR CURRENT_USER SERVER airline_south OPTIONS(user :'region_user',password :'region_password');
CREATE FOREIGN TABLE IF NOT EXISTS airline_region.departures(code text,daily int) SERVER airline_south OPTIONS(schema_name 'public',table_name 'regional_departures');
SELECT a.city,r.daily FROM airport a JOIN airline_region.departures r ON r.code=a.code;
