-- Faculty Task 9. Inheritance is a teaching example. Aircraft IDs in live bookings use aircraft.
CREATE TABLE IF NOT EXISTS cabin_catalog (name text,amenities text[]);
CREATE TABLE IF NOT EXISTS premium_catalog (lounge boolean DEFAULT true) INHERITS(cabin_catalog);
INSERT INTO cabin_catalog SELECT 'Standard',ARRAY['Water'] WHERE NOT EXISTS(SELECT FROM ONLY cabin_catalog WHERE name='Standard');
INSERT INTO premium_catalog SELECT 'Premium',ARRAY['Meal','Priority'],true WHERE NOT EXISTS(SELECT FROM premium_catalog WHERE name='Premium');
SELECT tableoid::regclass,name FROM cabin_catalog;
SELECT * FROM ONLY cabin_catalog;
SELECT * FROM cabin_catalog WHERE amenities @> ARRAY['Meal'];
