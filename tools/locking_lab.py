"""Run against the configured project DB. Uses isolated advisory keys only."""
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from database import connect
import psycopg

gate = Barrier(2)
def worker(a,b):
    try:
        with connect() as db:
            db.execute("SELECT pg_advisory_xact_lock(%s)",(a,))
            gate.wait(timeout=5)
            db.execute("SELECT pg_advisory_xact_lock(%s)",(b,))
        return "committed"
    except psycopg.errors.DeadlockDetected as exc:
        return exc.sqlstate
with ThreadPoolExecutor(2) as pool:
    jobs = [pool.submit(worker,2650401,2650402),pool.submit(worker,2650402,2650401)]
    outcomes = sorted(j.result() for j in jobs)
    print(outcomes)
    assert outcomes == ["40P01","committed"]
