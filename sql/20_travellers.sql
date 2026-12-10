-- Run as the schema owner in airline_course_project. Use one transaction (psql -1).
DO $$ BEGIN
 IF current_database() <> 'airline_course_project' THEN
   RAISE EXCEPTION 'Select airline_course_project before upgrading';
 END IF;
END $$;
SELECT pg_advisory_xact_lock(2650400);
ALTER TABLE account ADD COLUMN IF NOT EXISTS first_name varchar(100),
 ADD COLUMN IF NOT EXISTS last_name varchar(100), ADD COLUMN IF NOT EXISTS gender varchar(16),
 ADD COLUMN IF NOT EXISTS dob date;
ALTER TABLE flight ADD COLUMN IF NOT EXISTS cancelled_at timestamptz;

CREATE TABLE IF NOT EXISTS trip_contact (
 trip_ref uuid PRIMARY KEY REFERENCES booking(ref),
 email varchar(180) NOT NULL CHECK (length(trim(email))>0)
);
CREATE TABLE IF NOT EXISTS trip_leg (
 ref uuid PRIMARY KEY REFERENCES booking(ref),
 trip_ref uuid NOT NULL REFERENCES trip_contact,
 leg_no smallint NOT NULL CHECK(leg_no BETWEEN 1 AND 4),
 UNIQUE(trip_ref,leg_no), UNIQUE(trip_ref,ref)
);
CREATE TABLE IF NOT EXISTS traveller (
 trip_ref uuid REFERENCES trip_contact, position smallint CHECK(position BETWEEN 1 AND 6),
 category text NOT NULL CHECK(category IN ('Adult','Child')),
 first_name varchar(100) NOT NULL CHECK(trim(first_name)<>''), last_name varchar(100) NOT NULL CHECK(trim(last_name)<>''),
 gender text NOT NULL CHECK(gender IN ('Male','Female','Other')), dob date NOT NULL,
 PRIMARY KEY(trip_ref,position)
);
CREATE TABLE IF NOT EXISTS traveller_seat (
 trip_ref uuid NOT NULL, position smallint NOT NULL, ref uuid NOT NULL, label text NOT NULL,
 PRIMARY KEY(ref,position), UNIQUE(ref,label),
 FOREIGN KEY(trip_ref,position) REFERENCES traveller,
 FOREIGN KEY(trip_ref,ref) REFERENCES trip_leg(trip_ref,ref),
 FOREIGN KEY(ref,label) REFERENCES seat(ref,label)
);
CREATE OR REPLACE FUNCTION ensure_flight_on_sale() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
 PERFORM id FROM flight WHERE id=NEW.flight_id AND cancelled_at IS NULL FOR UPDATE;
 IF NOT FOUND THEN RAISE EXCEPTION 'Flight is unavailable'; END IF;
 RETURN NEW;
END $$;
CREATE OR REPLACE TRIGGER flight_on_sale BEFORE INSERT ON booking
 FOR EACH ROW EXECUTE FUNCTION ensure_flight_on_sale();

GRANT SELECT,INSERT ON trip_contact,trip_leg,traveller,traveller_seat TO airline_course_runtime;
GRANT INSERT,UPDATE ON airport TO airline_course_runtime;
