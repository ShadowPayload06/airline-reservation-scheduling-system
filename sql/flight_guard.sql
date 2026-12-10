-- Preserve sold itineraries and physical seats when changing fleet assignments.
CREATE OR REPLACE FUNCTION sold_route_guard() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN IF (OLD.plane,OLD.origin,OLD.destination) IS DISTINCT FROM (NEW.plane,NEW.origin,NEW.destination)
 AND EXISTS(SELECT FROM booking WHERE flight_id=OLD.id AND status='Confirmed')
 THEN RAISE EXCEPTION 'A sold flight must retain its aircraft and route'; END IF; RETURN NEW; END $$;
CREATE OR REPLACE TRIGGER sold_guard BEFORE UPDATE ON flight FOR EACH ROW EXECUTE FUNCTION sold_route_guard();