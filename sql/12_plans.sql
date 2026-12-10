-- Compare the same service day. Range predicates can use this composite B-tree.
CREATE INDEX IF NOT EXISTS route_depart ON flight(origin,destination,departure);
EXPLAIN (ANALYZE,BUFFERS) SELECT id FROM flight WHERE origin='BLR' AND destination='DEL' AND departure::date=current_date+7;
EXPLAIN (ANALYZE,BUFFERS) SELECT id FROM flight WHERE origin='BLR' AND destination='DEL' AND departure>=current_date+7 AND departure<current_date+8;
-- Small tables may correctly use sequential scans even after indexing.
