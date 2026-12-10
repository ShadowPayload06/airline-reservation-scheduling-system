-- Dedicated benchmark schema. Run explicitly, outside application setup.
BEGIN;
CREATE SCHEMA IF NOT EXISTS airline_bench;
CREATE TABLE IF NOT EXISTS airline_bench.sales(day date,route int,amount int) PARTITION BY RANGE(day);
CREATE TABLE IF NOT EXISTS airline_bench.year26 PARTITION OF airline_bench.sales FOR VALUES FROM ('2026-01-01') TO ('2027-01-01') PARTITION BY HASH(route);
DO $$ BEGIN FOR i IN 0..3 LOOP EXECUTE format('CREATE TABLE IF NOT EXISTS airline_bench.sh%s PARTITION OF airline_bench.year26 FOR VALUES WITH (modulus 4,remainder %s)',i,i); END LOOP; END $$;
LOCK airline_bench.sales IN SHARE ROW EXCLUSIVE MODE;
INSERT INTO airline_bench.sales SELECT date '2026-01-01'+(i%365),i%20,1000+i%4000 FROM generate_series(1,240000) i WHERE NOT EXISTS(SELECT FROM airline_bench.sales LIMIT 1);
ANALYZE airline_bench.sales;
SET LOCAL max_parallel_workers_per_gather=0;
EXPLAIN (ANALYZE,BUFFERS) SELECT route,sum(amount) FROM airline_bench.sales GROUP BY route;
SET LOCAL max_parallel_workers_per_gather=4;
SET LOCAL min_parallel_table_scan_size=0;
SET LOCAL parallel_setup_cost=0;
SET LOCAL parallel_tuple_cost=0;
EXPLAIN (ANALYZE,BUFFERS) SELECT route,sum(amount) FROM airline_bench.sales GROUP BY route;
COMMIT;
