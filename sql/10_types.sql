-- Faculty Task 8. Composite type and relational aircraft specialization.
DO $$ BEGIN CREATE TYPE fare_breakdown AS (base int,baggage int,discount int,total int);
EXCEPTION WHEN duplicate_object THEN NULL; END $$;
CREATE TABLE IF NOT EXISTS widebody (plane int PRIMARY KEY REFERENCES aircraft,aisles smallint DEFAULT 2 CHECK(aisles=2));
SELECT ROW(q.*)::fare_breakdown AS group_quote FROM quote_fare(4500,'Economy',3,1) q;
