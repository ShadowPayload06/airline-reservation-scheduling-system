-- Faculty Task 1. Run inside the dedicated database as its coursework owner.
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE TABLE IF NOT EXISTS airport (
 code varchar(3) PRIMARY KEY CHECK(code ~ '^[A-Z]{3}$'), city text NOT NULL,
 name text NOT NULL, lat float8 NOT NULL, lon float8 NOT NULL);
CREATE TABLE IF NOT EXISTS account (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, email text UNIQUE NOT NULL,
 display_name text NOT NULL, password_hash text NOT NULL,
 role text NOT NULL DEFAULT 'passenger' CHECK(role IN ('passenger','staff','admin')),
 can_demo boolean NOT NULL DEFAULT false, enabled boolean NOT NULL DEFAULT true);
CREATE TABLE IF NOT EXISTS aircraft (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, registration text NOT NULL UNIQUE,
 model text NOT NULL, seat_rows smallint NOT NULL CHECK(seat_rows BETWEEN 3 AND 40),
 amenities text[] NOT NULL DEFAULT '{}', details jsonb NOT NULL DEFAULT '{}'
 CHECK(jsonb_typeof(details)='object'));
CREATE TABLE IF NOT EXISTS crew (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, callsign text UNIQUE NOT NULL,
 supervisor integer REFERENCES crew, CHECK(supervisor IS DISTINCT FROM id));
CREATE TABLE IF NOT EXISTS flight (
 id integer GENERATED ALWAYS AS IDENTITY PRIMARY KEY, number text NOT NULL,
 origin varchar(3) NOT NULL REFERENCES airport, destination varchar(3) NOT NULL REFERENCES airport,
 plane integer NOT NULL REFERENCES aircraft, departure timestamptz NOT NULL, arrival timestamptz NOT NULL,
 fare integer NOT NULL CHECK(fare>0), CHECK(origin<>destination), CHECK(arrival>departure),
 UNIQUE(number,departure),
 CONSTRAINT aircraft_time EXCLUDE USING gist (plane WITH =, tstzrange(departure,arrival,'[)') WITH &&));
CREATE TABLE IF NOT EXISTS duty (
 flight_id integer REFERENCES flight, crew_id integer REFERENCES crew,
 slot tstzrange NOT NULL, PRIMARY KEY(flight_id,crew_id),
 CONSTRAINT crew_time EXCLUDE USING gist(crew_id WITH =,slot WITH &&));
CREATE TABLE IF NOT EXISTS booking (
 ref uuid PRIMARY KEY, account_id bigint NOT NULL REFERENCES account, flight_id integer NOT NULL REFERENCES flight,
 cabin text NOT NULL CHECK(cabin IN ('Economy','Business')), bags int NOT NULL CHECK(bags BETWEEN 0 AND 4),
 base int NOT NULL CHECK(base>0), baggage int NOT NULL CHECK(baggage>=0), discount int NOT NULL CHECK(discount>=0),
 total int GENERATED ALWAYS AS (base+baggage-discount) STORED CHECK(total>0),
 status text NOT NULL DEFAULT 'Confirmed' CHECK(status IN ('Confirmed','Cancelled')),
 created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS seat (
 ref uuid REFERENCES booking, flight_id int NOT NULL REFERENCES flight, label text NOT NULL,
 active boolean NOT NULL DEFAULT true, PRIMARY KEY(ref,label));
CREATE UNIQUE INDEX IF NOT EXISTS one_active_seat ON seat(flight_id,label) WHERE active;
CREATE TABLE IF NOT EXISTS payment (
 ref uuid PRIMARY KEY REFERENCES booking, amount int NOT NULL CHECK(amount>0),
 method text NOT NULL DEFAULT 'Simulated', created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS refund (
 ref uuid PRIMARY KEY REFERENCES payment, amount int NOT NULL CHECK(amount>0),
 status text NOT NULL DEFAULT 'Simulated refund issued', created timestamptz NOT NULL DEFAULT now());
CREATE TABLE IF NOT EXISTS notice (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, ref uuid NOT NULL REFERENCES booking, message text NOT NULL);
CREATE TABLE IF NOT EXISTS action_log (
 id uuid PRIMARY KEY, actor bigint REFERENCES account, kind text NOT NULL,
 request jsonb NOT NULL, outcome text NOT NULL CHECK(outcome IN ('Committed','Rolled back')),
 reason text NOT NULL, recorded timestamptz NOT NULL DEFAULT clock_timestamp());
CREATE TABLE IF NOT EXISTS evidence (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY, action_id uuid NOT NULL REFERENCES action_log,
 relation text NOT NULL, row_key text NOT NULL, old_row jsonb, new_row jsonb);
-- setup.py grants privileges on this database to a dedicated runtime login.
-- The passenger, staff and admin roles in account are application roles.
