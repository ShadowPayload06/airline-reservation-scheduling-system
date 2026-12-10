-- Enforce route continuity and minimum transfer time when linking legs.
CREATE TABLE IF NOT EXISTS connection_rule (first_leg int REFERENCES flight,second_leg int REFERENCES flight,PRIMARY KEY(first_leg,second_leg),CHECK(first_leg<>second_leg));
CREATE OR REPLACE FUNCTION check_connection() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN IF NOT EXISTS(SELECT FROM flight a JOIN flight b ON a.destination=b.origin AND b.destination<>a.origin
 WHERE a.id=NEW.first_leg AND b.id=NEW.second_leg AND b.departure BETWEEN a.arrival+interval '45 min' AND a.arrival+interval '4 hours')
 THEN RAISE EXCEPTION 'Invalid connection'; END IF; RETURN NEW; END $$;
CREATE OR REPLACE TRIGGER connection_guard BEFORE INSERT OR UPDATE ON connection_rule FOR EACH ROW EXECUTE FUNCTION check_connection();
CREATE OR REPLACE FUNCTION recheck_links() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN UPDATE connection_rule SET first_leg=first_leg WHERE NEW.id IN(first_leg,second_leg); RETURN NEW; END $$;
CREATE OR REPLACE TRIGGER check_links AFTER UPDATE OF origin,destination,arrival,departure ON flight FOR EACH ROW EXECUTE FUNCTION recheck_links();
CREATE OR REPLACE VIEW loyalty AS SELECT account_id,sum(total)/100 AS points FROM booking WHERE status='Confirmed' GROUP BY account_id;
CREATE OR REPLACE FUNCTION nearest_airport(y float8,x float8) RETURNS text LANGUAGE sql STABLE AS $$
 SELECT code FROM airport ORDER BY sin(radians(lat-y)/2)^2+cos(radians(y))*cos(radians(lat))*sin(radians(lon-x)/2)^2 LIMIT 1 $$;
SELECT nearest_airport(12.31,76.65);
