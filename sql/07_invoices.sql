-- Faculty Task 7. A declined simulation raises an exception inside checkout.
CREATE OR REPLACE PROCEDURE settle(p_ref uuid,approved boolean) LANGUAGE plpgsql AS $$
BEGIN
 IF approved IS DISTINCT FROM true THEN RAISE EXCEPTION 'Simulated payment declined'; END IF;
 INSERT INTO payment(ref,amount) SELECT ref,total FROM booking WHERE ref=p_ref;
 IF NOT FOUND THEN RAISE EXCEPTION 'Booking missing'; END IF;
END $$;
CREATE OR REPLACE VIEW invoice AS
 SELECT b.ref,b.account_id,b.flight_id,b.cabin,b.base,b.baggage,b.discount,b.total,p.created AS paid_at,
 p.method,b.status,r.amount AS refunded FROM booking b JOIN payment p USING(ref) LEFT JOIN refund r USING(ref);
