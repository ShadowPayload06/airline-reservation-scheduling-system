-- Faculty Task 5. GROUP BY makes this revenue view read-only in PostgreSQL.
CREATE OR REPLACE VIEW revenue AS SELECT f.id,f.number,f.origin,f.destination,
 count(p.ref) AS paid_bookings,coalesce(sum(p.amount),0)-coalesce(sum(r.amount),0) AS net_inr
 FROM flight f LEFT JOIN booking b ON b.flight_id=f.id LEFT JOIN payment p ON p.ref=b.ref
 LEFT JOIN refund r ON r.ref=b.ref GROUP BY f.id;
SELECT table_name,is_updatable FROM information_schema.views WHERE table_schema='public' AND table_name='revenue';
