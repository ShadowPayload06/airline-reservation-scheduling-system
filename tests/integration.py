"""Execute after project setup. Provision a fresh isolated database per run; preserve it for inspection."""
import getpass
import json
import os
from pathlib import Path
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from psycopg import connect as pg,sql
from psycopg.conninfo import make_conninfo
import database
import setup as provision
from database import ROOT,checkout,cancel,read,connect,schedule

def verify():
    options=database.config()
    if "--lab" in sys.argv:
        from lab import start
        owner_args=start()
        owner=owner_args["user"]
    else:
        owner=input("Local PostgreSQL provisioning role [postgres]: ").strip() or "postgres"
    args=owner_args if "--lab" in sys.argv else dict(host=options.get("host","127.0.0.1"),port=options.get("port",5432),user=owner,password=getpass.getpass("Local database password: "))
    name="airline_test_"+uuid4().hex[:12]
    with pg(**args,dbname="postgres",autocommit=True) as db:
        db.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    # Use the actual runtime login for behavior checks. Build only this test database as owner.
    if not options: raise RuntimeError("Run setup.py first.")
    runtime=sql.Identifier(options["user"])
    bind=dict(options,dbname=name)
    os.environ["AIRLINE_DSN"]=make_conninfo(**bind)
    provision.LOCAL=ROOT/".local"/name
    provision.LOCAL.mkdir()
    with pg(**args,dbname=name,options="-c timezone=Asia/Kolkata") as db:
        for n in [1,5,6,7,10,11,12,13,14,15,16,17]:
            db.execute(next((ROOT/"sql").glob(f"{n:02d}_*.sql")).read_text(encoding="utf-8"))
        db.execute((ROOT/"sql/flight_guard.sql").read_text(encoding="utf-8"))
        provision.seed(db)
        for grant in ["SELECT ON ALL TABLES IN SCHEMA public","USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public",
                      "INSERT,UPDATE ON account,booking,seat,flight,aircraft,crew","INSERT,UPDATE,DELETE ON duty","UPDATE ON connection_rule",
                      "INSERT ON payment,refund,notice,evidence,action_log,fare_history"]:
            db.execute(sql.SQL("GRANT "+grant+" TO {}").format(runtime))
    import app as web
    client=web.app.test_client()
    users=read("SELECT id,email FROM account ORDER BY id")
    actor,other=users[0]["id"],users[1]["id"]
    flights=read("SELECT * FROM flight ORDER BY id")
    fid=flights[0]["id"]
    log={"database":name,"cases":[]}
    def passed(s):
        log["cases"].append(s)
        print("PASS",s,flush=True)
    def count(table,ref):
        return read("SELECT count(*) n FROM "+table+" WHERE ref=%s",(ref,))[0]["n"]
    def details(aid):
        return read("SELECT relation,row_key,old_row,new_row FROM evidence WHERE action_id=%s ORDER BY id",(aid,))
    with client.session_transaction() as sess:
        sess["uid"]=actor
        sess["csrf"]="test-csrf"
    approved=client.post("/api/checkout",headers={"X-CSRF-Token":"test-csrf"},json=dict(key=str(uuid4()),flight=fid,cabin="Economy",seats=["3A"],bags=1,approve=True,quoted=flights[0]["fare"]+600)).get_json()
    assert approved["ok"],approved
    ref=approved["reference"]
    aid=approved["actions"][0][1]
    snap=details(aid)
    assert {r["relation"] for r in snap}=={"booking","seat"}
    assert read("SELECT active FROM seat WHERE ref=%s",(ref,))[0]["active"]
    paid=details(approved["actions"][1][1])
    assert {r["relation"] for r in paid}=={"payment","notice"}
    assert next(r["new_row"]["amount"] for r in paid if r["relation"]=="payment")==read("SELECT amount FROM payment WHERE ref=%s",(ref,))[0]["amount"]
    passed("Checkout, invoice, trigger row images and owned workflow")
    own=client.get("/api/workflow?action="+aid).get_json()["detail"]
    assert own["request"]["reference"]==ref and own["related"]
    assert client.get("/api/ticket/"+ref+"/xml").status_code==200
    declined=checkout(actor,fid,"Economy",["3B"],0,False)
    assert not declined["ok"] and len(declined["actions"])==2
    failed_ref=read("SELECT request->>'reference' ref FROM action_log WHERE id=%s",(declined["actions"][0][1],))[0]["ref"]
    for table in ["booking","seat","payment","notice"]: assert count(table,failed_ref)==0
    assert all(r["old_row"]==r["new_row"] for r in details(declined["actions"][1][1]))
    passed("Decline preserves failure evidence and clears every business write")
    assert cancel(actor,ref)["ok"] and not cancel(actor,ref)["ok"]
    assert count("refund",ref)==1 and details(aid)==snap
    assert read("SELECT active FROM seat WHERE ref=%s",(ref,))[0]["active"] is False
    passed("Cancellation releases seats, issues one refund and preserves prior evidence")
    # Eight business seats, seven confirmed first. Two distinct passengers request the last one.
    for labels in [["1A","1B","1C","1D"],["2A","2B","2C"]]:
        assert checkout(actor,fid,"Business",labels,0,True)["ok"]
    barrier=Barrier(2)
    def race(who):
        barrier.wait(timeout=5)
        return checkout(who,fid,"Business",["2D"],0,True)
    with ThreadPoolExecutor(2) as pool:
        outcomes=list(pool.map(race,[actor,other]))
    assert sorted(r["ok"] for r in outcomes)==[False,True]
    assert read("SELECT count(*) AS n FROM seat WHERE flight_id=%s AND label='2D' AND active",(fid,))[0]["n"]==1
    passed("Two simultaneous users compete for the final cabin seat")
    f=flights[1]
    crewid=read("SELECT crew_id FROM duty WHERE flight_id=%s",(fid,))[0]["crew_id"]
    v=dict(id=f["id"],number=f["number"],origin=f["origin"],destination=f["destination"],plane=f["plane"],
           departure=flights[0]["departure"].isoformat(),arrival=flights[0]["arrival"].isoformat(),fare=f["fare"],crew=[crewid])
    assert not schedule(other,v)["ok"]
    assert not schedule(other,dict(v,plane=flights[0]["plane"],crew=[]))["ok"]
    assert read("SELECT departure FROM flight WHERE id=%s",(f["id"],))[0]["departure"]==f["departure"]
    assert schedule(other,dict(v,departure=f["departure"].isoformat(),arrival=f["arrival"].isoformat(),crew=[crewid]))["ok"]
    passed("Crew and aircraft overlap roll back; disjoint reschedule commits")
    with client.session_transaction() as sess: sess["uid"]=other
    assert client.get("/api/workflow?action="+aid).status_code==404
    with client.session_transaction() as sess: sess["uid"]=users[-1]["id"]
    assert client.get("/api/workflow").status_code==403
    assert web.app.test_client().get("/api/workflow").status_code==401
    passed("Action ownership, demo entitlement and unauthenticated denial")
    (ROOT/"docs/outputs/live-integration.json").write_text(json.dumps(log,indent=2))
    subprocess.run([sys.executable,str(ROOT/"tools/locking_lab.py")],check=True)
    frozen=subprocess.check_output([sys.executable,"-m","pip","freeze"],text=True)
    (ROOT/"requirements.txt").write_text(frozen,encoding="utf-8")
if __name__=="__main__": verify()
