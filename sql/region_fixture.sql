-- Execute only in the separate regional database used by the FDW lab.
CREATE TABLE IF NOT EXISTS regional_departures(code text PRIMARY KEY,daily int NOT NULL);
INSERT INTO regional_departures VALUES('BLR',8),('MYQ',3) ON CONFLICT DO NOTHING;
