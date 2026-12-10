"""Exercise the final checkout path under simultaneous retries and a second-leg failure."""
import json,os,sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
os.environ.setdefault("AIRLINE_STATE_DIR",str(root/"tmp/lab-state"))
from database import read,cancel
from journeys import settle_trip,RequestMismatch
from lab import start

def run():
    assert read("SHOW port")[0]["port"]==str(start()["port"]),"Run this test on the isolated lab."
    actor=read("SELECT id FROM account WHERE role='admin' ORDER BY id LIMIT 1")[0]["id"]
    def choose(number):
        f=read("SELECT id,fare FROM flight WHERE number=%s AND departure>now() ORDER BY departure LIMIT 1",(number,))[0]
        labels={r["label"] for r in read("SELECT label FROM seat WHERE flight_id=%s AND active",(f["id"],))}
        label=next(f"{i}{c}" for i in range(7,2,-1) for c in "DCBA" if f"{i}{c}" not in labels)
        return dict(flight=f["id"],seats=[label],bags=0,quoted=f["fare"])
    first,second=choose("AL 201"),choose("AL 207")
    gate=Barrier(2)
    key=str(uuid4())
    def buy(_):
        gate.wait(timeout=5)
        return settle_trip(actor,key,"one-way","Economy",[second],True)
    with ThreadPoolExecutor(2) as pool:
        responses=list(pool.map(buy,range(2)))
    assert responses[0]==responses[1] and responses[0]["ok"]
    ref=responses[0]["reference"]
    assert read("SELECT count(*) n FROM payment WHERE ref=%s",(ref,))[0]["n"]==1
    try: settle_trip(actor,key,"one-way","Economy",[second],False)
    except RequestMismatch: pass
    else: raise AssertionError("Different payload reused a paid key")
    fail=settle_trip(actor,str(uuid4()),"round-trip","Economy",[first,second],True)
    assert not fail["ok"] and fail["reason"]=="A selected seat is already reserved."
    req=read("SELECT request FROM action_log WHERE id=%s",(fail["actions"][0][1],))[0]["request"]
    for table in ["seat","booking","notice","payment"]:
        assert not read("SELECT 1 FROM "+table+" WHERE ref=ANY(%s::uuid[])",(req["references"],))
    assert cancel(actor,ref)["ok"]
    output={"verified":["Two concurrent retries returned identical action IDs and one payment.",
                        "Changing a paid key's payload was rejected.",
                        "A taken seat on leg two rolled back every leg, seat, payment and notice."]}
    (root/"docs/outputs/retries.json").write_text(json.dumps(output,indent=2))
    print(*output["verified"],sep="\n")
if __name__=="__main__": run()
