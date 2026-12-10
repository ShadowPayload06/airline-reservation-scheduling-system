-- Run separately on a fresh connection. tests/integration.py supplies the competing transactions.
BEGIN ISOLATION LEVEL SERIALIZABLE READ ONLY;
SELECT current_setting('transaction_isolation'),count(*) FROM seat WHERE active;
COMMIT;
-- Last-seat graph under the checkout flight-row lock: T1 -> T2.
-- T1 commits the seat. T2 observes the new active key and its attempted insert fails.
-- Under SERIALIZABLE, SQLSTATE 40001 can instead require retrying the whole transaction.
