-- Run separately. A savepoint isolates the recoverable statement in one session.
BEGIN;
SET LOCAL lock_timeout='2s';
SELECT id FROM flight ORDER BY id LIMIT 1 FOR UPDATE;
SAVEPOINT correction;
SELECT pg_advisory_xact_lock(2650409);
ROLLBACK TO SAVEPOINT correction;
SELECT locktype,mode,granted FROM pg_locks WHERE pid=pg_backend_pid();
ROLLBACK;
-- tools/locking_lab.py exercises a real two-session deadlock on dedicated advisory keys.
