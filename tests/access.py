"""Expected access boundaries, form validation, session flags and literal input handling."""
import os,sys,json,secrets
from pathlib import Path
from uuid import uuid4
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root))
os.environ.setdefault("AIRLINE_STATE_DIR",str(root/"tmp/lab-state"))
from app import app
from database import read
from lab import start

def test():
    assert read("SHOW port")[0]["port"]==str(start()["port"])
    c=app.test_client();metadata=c.get("/api/session")
    cookie=metadata.headers.get("Set-Cookie","")
    assert "HttpOnly" in cookie and "SameSite=Strict" in cookie
    assert "frame-ancestors 'none'" in metadata.headers["Content-Security-Policy"]
    token=metadata.json["csrf"];pw=secrets.token_urlsafe(20);email=uuid4().hex+"@airline.test"
    label="D'Souza & Co <Group>"
    payload=dict(name=label,email=email,password=pw,role="admin",can_demo=True)
    def post(url,body,key):return c.post("/api/"+url,json=body,headers={"X-CSRF-Token":key})
    assert c.post("/api/auth/register",json=payload).status_code==403
    reg=post("auth/register",payload,token)
    assert reg.status_code==200 and reg.json["user"]["display_name"]==label
    assert reg.json["user"]["role"]=="passenger" and not reg.json["user"]["can_demo"]
    assert reg.json["csrf"]!=token
    token=reg.json["csrf"]
    assert post("profile",{"name":"Passenger QA"},token).json["ok"]
    assert c.get("/api/bookings").json=={"rows":[]}
    victim=str(read("SELECT ref FROM payment ORDER BY created LIMIT 1")[0]['ref'])
    assert c.get("/api/ticket/"+victim+"/json").status_code==404
    before=read("SELECT status,total FROM booking WHERE ref=%s",(victim,))
    attempt=post("cancel",dict(reference=victim),token);assert not attempt.json["ok"]
    assert before==read("SELECT status,total FROM booking WHERE ref=%s",(victim,))
    for path in ["admin","operations","workflow","modules/1"]:assert c.get("/api/"+path).status_code==403
    assert post("schedule",{},token).status_code==403
    assert c.get("/api/search?origin=BLR&destination=DEL&date=bad").status_code==400
    assert c.get("/api/search?sort=unknown").status_code==400
    assert post("checkout",dict(approve=True,legs=[]),token).status_code==400
    assert post("auth/logout",{},token).json["ok"];assert c.get("/api/bookings").status_code==401
    token=c.get("/api/session").json["csrf"]
    assert post("auth/login",dict(email=email,password="incorrect"),token).status_code==401
    assert post("auth/login",dict(email=email,password=pw),token).status_code==200
    result={"passed":["Register, sign in, save profile and sign out.","Registration fixes role and demo entitlement on the server.",
         "CSRF required; authentication rotates token; HttpOnly and SameSite=Strict cookie.",
         "A passenger cannot list another user's bookings, export their ticket, cancel their booking, open admin/staff routes or read the demo workflow.",
         "Invalid dates, sort keys and itinerary inputs rejected.","Parameterized SQL stores punctuation and angle brackets as literal text.",
         "Same-origin content policy and framing restriction returned."]}
    (root/"docs/outputs/access.json").write_text(json.dumps(result,indent=2));print(*result["passed"],sep="\n")
if __name__=="__main__":test()
