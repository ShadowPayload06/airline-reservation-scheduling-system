"""Run from an extracted checkout with a fresh venv and a private test database."""
import json,sys
from pathlib import Path
from uuid import uuid4
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
import app
from database import read,cancel
def smoke():
    with app.app.test_client() as c:
        assert c.get("/").status_code==200 and c.get("/database-demo").status_code==200
        assert c.get("/api/workflow").status_code==401
        h=c.get("/api/home").json["default"]
        query=dict(origin=h["origin"],destination=h["destination"],date=h["day"],cabin="Economy",travellers=1)
        f=c.get("/api/search",query_string=query).json["rows"][0]
        user=read("SELECT id FROM account WHERE role='passenger' AND can_demo ORDER BY id LIMIT 1")[0]['id']
        with c.session_transaction() as ses:ses["uid"]=user;ses["csrf"]="test"
        headers={"X-CSRF-Token":"test"}
        occupied=c.get("/api/flights/"+str(f["id"])).json["occupied"]
        seat=next(str(i)+s for i in range(3,8) for s in "ABCD" if str(i)+s not in occupied)
        body=dict(key=str(uuid4()),mode="one-way",cabin="Economy",approve=True,legs=[dict(flight=f["id"],seats=[seat],bags=0,quoted=f["total"])])
        result=c.post("/api/checkout",json=body,headers=headers).json
        assert result["ok"],result
        assert c.post("/api/checkout",json=body,headers=headers).json==result
        assert c.get("/api/workflow?action="+result["actions"][-1][1]).json["detail"]["outcome"]=="Committed"
        assert c.post("/api/cancel",json=dict(reference=result["reference"]),headers=headers).json["ok"]
        print("PASS extracted app: both pages, database search, atomic checkout, retry, owned workflow and refund.")
if __name__=="__main__":smoke()
