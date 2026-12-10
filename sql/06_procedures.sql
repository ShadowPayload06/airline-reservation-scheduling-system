-- Faculty Task 6. PostgreSQL PL/pgSQL. Amounts are whole INR.
CREATE OR REPLACE FUNCTION flight_status(d timestamptz,a timestamptz) RETURNS text
LANGUAGE sql STABLE AS $$ SELECT CASE WHEN now()<d THEN 'Scheduled' WHEN now()<a THEN 'In flight' ELSE 'Arrived' END $$;
CREATE OR REPLACE FUNCTION quote_fare(f int,c text,n int,b int)
RETURNS TABLE(base int,baggage int,discount int,total int) LANGUAGE sql IMMUTABLE AS $$
 WITH q AS (SELECT f*n*(CASE WHEN c='Business' THEN 2 ELSE 1 END) AS x,b*600 AS y)
 SELECT x,y,CASE WHEN n>=3 THEN x/20 ELSE 0 END,x+y-CASE WHEN n>=3 THEN x/20 ELSE 0 END FROM q $$;
CREATE OR REPLACE PROCEDURE reserve(p_ref uuid,p_user bigint,p_flight int,p_cabin text,p_seats text[],p_bags int)
LANGUAGE plpgsql AS $$
DECLARE f flight; nr int; n int:=cardinality(p_seats); q record;
BEGIN
 SELECT * INTO STRICT f FROM flight WHERE id=p_flight FOR UPDATE;
 SELECT seat_rows INTO nr FROM aircraft WHERE id=f.plane;
 IF f.departure<=clock_timestamp() OR n IS NULL OR n NOT BETWEEN 1 AND 6 OR p_bags NOT BETWEEN 0 AND 4
 OR p_cabin NOT IN ('Economy','Business') THEN RAISE EXCEPTION 'Invalid request or departure has passed'; END IF;
 IF EXISTS(SELECT FROM unnest(p_seats) s WHERE s IS NULL OR s !~ '^[1-9][0-9]?[A-D]$') THEN RAISE EXCEPTION 'Invalid seat label'; END IF;
 IF EXISTS(SELECT FROM unnest(p_seats) s WHERE left(s,-1)::int>nr OR (left(s,-1)::int<=2)<>(p_cabin='Business'))
 THEN RAISE EXCEPTION 'Seat outside selected cabin'; END IF;
 SELECT * INTO q FROM quote_fare(f.fare,p_cabin,n,p_bags);
 INSERT INTO booking(ref,account_id,flight_id,cabin,bags,base,baggage,discount)
 VALUES(p_ref,p_user,p_flight,p_cabin,p_bags,q.base,q.baggage,q.discount);
 INSERT INTO seat SELECT p_ref,p_flight,s,true FROM unnest(p_seats) s;
END $$;
CREATE OR REPLACE PROCEDURE cancel_booking(p_ref uuid,p_user bigint) LANGUAGE plpgsql AS $$
DECLARE b booking;
BEGIN
 SELECT * INTO STRICT b FROM booking WHERE ref=p_ref AND account_id=p_user FOR UPDATE;
 IF b.status<>'Confirmed' OR (SELECT departure FROM flight WHERE id=b.flight_id)<=clock_timestamp()
 THEN RAISE EXCEPTION 'Cancellation unavailable'; END IF;
 UPDATE booking SET status='Cancelled' WHERE ref=p_ref;
 UPDATE seat SET active=false WHERE ref=p_ref;
 INSERT INTO refund(ref,amount) SELECT ref,amount FROM payment WHERE ref=p_ref;
 IF NOT FOUND THEN RAISE EXCEPTION 'No settled payment'; END IF;
END $$;
