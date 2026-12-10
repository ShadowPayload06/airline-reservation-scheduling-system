"""Create a past itinerary only in the independent test cluster, for the completed-trip UI check."""
import json,os,sys
from datetime import timedelta
from pathlib import Path
from uuid import uuid4
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.setdefault("AIRLINE_STATE_DIR",str(root/"tmp/lab-state"))
from lab import start
from database import connect,read
from journeys import settle_trip
def prepare():
    assert read("SHOW port")[0]["port"]==str(start()["port"])
    with connect() as db:
        n=db.execute("SELECT count(*) n FROM flight WHERE number LIKE 'QA-H%%'").fetchone()["n"]
        row=db.execute("""INSERT INTO flight(number,origin,destination,plane,departure,arrival,fare)
            SELECT %s,'BLR','DEL',min(id),current_date+%s::int+interval '6 hours',current_date+%s::int+interval '8 hours',3000
            FROM aircraft RETURNING id""",("QA-H"+str(n),300+n,300+n)).fetchone()
        actor=db.execute("SELECT id FROM account WHERE email='demo@airline.test'").fetchone()["id"]
    result=settle_trip(actor,str(uuid4()),"one-way","Economy",[dict(flight=row["id"],seats=["3A"],bags=0,quoted=3000)],True)
    assert result["ok"]
    with connect() as db:
        db.execute("UPDATE flight SET departure=departure-(%s::int*interval '1 day'),arrival=arrival-(%s::int*interval '1 day') WHERE id=%s",(450+n*2,450+n*2,row["id"]))
    print("Created a completed-trip fixture on the isolated PostgreSQL database.")
if __name__=="__main__":prepare()
