-- Synchronize assignment intervals with flights, including rescheduling.
CREATE OR REPLACE FUNCTION duty_slot() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN SELECT tstzrange(departure,arrival,'[)') INTO STRICT NEW.slot FROM flight WHERE id=NEW.flight_id FOR UPDATE; RETURN NEW; END $$;
CREATE OR REPLACE FUNCTION sync_roster() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN UPDATE duty SET slot=tstzrange(NEW.departure,NEW.arrival,'[)') WHERE flight_id=NEW.id; RETURN NEW; END $$;
CREATE OR REPLACE TRIGGER set_slot BEFORE INSERT OR UPDATE ON duty FOR EACH ROW EXECUTE FUNCTION duty_slot();
CREATE OR REPLACE TRIGGER reschedule AFTER UPDATE OF departure,arrival ON flight FOR EACH ROW EXECUTE FUNCTION sync_roster();
CREATE OR REPLACE FUNCTION issue_notice() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN INSERT INTO notice(ref,message) VALUES(NEW.ref,CASE WHEN TG_TABLE_NAME='refund' THEN 'Cancellation complete. Simulated refund issued.' ELSE 'Simulated payment received. Your seats are confirmed.' END); RETURN NEW; END $$;
CREATE OR REPLACE TRIGGER payment_notice AFTER INSERT ON payment FOR EACH ROW EXECUTE FUNCTION issue_notice();
CREATE OR REPLACE TRIGGER refund_notice AFTER INSERT ON refund FOR EACH ROW EXECUTE FUNCTION issue_notice();
-- Capture whitelisted business tables only. Strip account identifiers. Capture in the writer transaction.
CREATE OR REPLACE FUNCTION capture_change() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE aid text:=current_setting('airline.action',true); a jsonb; b jsonb; k text;
BEGIN
 IF aid IS NULL OR aid='' THEN RETURN NULL; END IF;
 IF TG_OP<>'INSERT' THEN a:=to_jsonb(OLD)-'account_id'; END IF;
 IF TG_OP<>'DELETE' THEN b:=to_jsonb(NEW)-'account_id'; END IF;
 k:=concat_ws('/',coalesce(b,a)->>'ref',coalesce(b,a)->>'id',coalesce(b,a)->>'label',coalesce(b,a)->>'flight_id',coalesce(b,a)->>'crew_id');
 INSERT INTO evidence(action_id,relation,row_key,old_row,new_row) VALUES(aid::uuid,TG_TABLE_NAME,k,a,b);
 RETURN NULL;
END $$;
DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['flight','duty','booking','seat','payment','refund','notice'] LOOP
 EXECUTE format('CREATE OR REPLACE TRIGGER capture AFTER INSERT OR UPDATE OR DELETE ON %I FOR EACH ROW EXECUTE FUNCTION capture_change()',t);
 END LOOP;
END $$;
CREATE TABLE IF NOT EXISTS fare_history (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,flight_id int REFERENCES flight,old_fare int,new_fare int,changed timestamptz DEFAULT now());
CREATE OR REPLACE FUNCTION log_fare() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN INSERT INTO fare_history(flight_id,old_fare,new_fare) VALUES(NEW.id,OLD.fare,NEW.fare); RETURN NEW; END $$;
CREATE OR REPLACE TRIGGER fare_change AFTER UPDATE OF fare ON flight FOR EACH ROW WHEN(OLD.fare<>NEW.fare) EXECUTE FUNCTION log_fare();
