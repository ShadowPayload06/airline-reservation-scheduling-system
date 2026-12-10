"""Interactive, explicit provisioning. Start_Airline.bat never calls this file."""
import getpass
import json
import secrets
import subprocess
import sys
from datetime import datetime,timedelta
from uuid import NAMESPACE_DNS, uuid5
import psycopg
from psycopg import sql
from werkzeug.security import generate_password_hash
from database import ROOT,LOCAL,connect

AIRPORTS=[("BLR","Bengaluru","Kempegowda International",13.20,77.71),("DEL","New Delhi","Indira Gandhi International",28.56,77.10),
 ("BOM","Mumbai","Chhatrapati Shivaji Maharaj International",19.09,72.87),("MAA","Chennai","Chennai International",12.99,80.17),
 ("HYD","Hyderabad","Rajiv Gandhi International",17.24,78.43),("COK","Kochi","Cochin International",10.15,76.40),
 ("MYQ","Mysuru","Mysore Airport",12.23,76.65),("GOI","Goa","Dabolim Airport",15.38,73.83),
 ("CCU","Kolkata","Netaji Subhas Chandra Bose International",22.65,88.45),("PNQ","Pune","Pune Airport",18.58,73.92)]

def seed(db):
    for data in AIRPORTS:
        db.execute("INSERT INTO airport VALUES(%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",data)
    for i in range(10):
        db.execute("""INSERT INTO aircraft(registration,model,seat_rows,amenities,details)
          VALUES(%s,%s,8,ARRAY['Water','Reading light'],'{"service":"domestic"}') ON CONFLICT DO NOTHING""",
          (f"VT-AL{chr(65+i)}",["ATR 72","Airbus A320","Embraer E190"][i%3]))
        boss = db.execute("SELECT min(id) FROM crew").fetchone()[0] if i else None
        db.execute("INSERT INTO crew(callsign,supervisor) VALUES(%s,%s) ON CONFLICT DO NOTHING",(f"Team {i+1:02d}",boss))
        label=["demo","staff","admin"][i] if i<3 else f"guest{i}"
        mail=f"{label}@airline.test"
        if not db.execute("SELECT 1 FROM account WHERE email=%s",(mail,)).fetchone():
            pw=secrets.token_urlsafe(14)
            db.execute("INSERT INTO account(email,display_name,password_hash,role,can_demo) VALUES(%s,%s,%s,%s,%s)",
                    (mail,label.title(),generate_password_hash(pw),["passenger","staff","admin"][i] if i<3 else "passenger",i<3))
            if i<3:
                with (LOCAL/"demo-logins.txt").open("a",encoding="utf-8") as out:
                    out.write(f"{mail}  {pw}\n")
    if db.execute("SELECT 1 FROM flight WHERE departure>now() LIMIT 1").fetchone():
        return
    day=db.execute("SELECT (current_date+7)::timestamp").fetchone()[0]
    planes=[r[0] for r in db.execute("SELECT id FROM aircraft ORDER BY id LIMIT 10")]
    crew=[r[0] for r in db.execute("SELECT id FROM crew ORDER BY id LIMIT 10")]
    routes=[("BLR","DEL",6,45,165,4850),("BLR","DEL",10,20,155,5290),("BLR","DEL",16,10,175,4590),
            ("DEL","BLR",12,0,170,4950),("DEL","CCU",11,10,125,3600),("MYQ","HYD",8,0,90,3200),
            ("HYD","MAA",11,0,80,3500),("BOM","COK",9,30,130,4100),("GOI","PNQ",14,0,65,2900),("MAA","BLR",17,0,55,2400)]
    users=[r[0] for r in db.execute("SELECT id FROM account ORDER BY id LIMIT 10")]
    for i,(origin,dest,h,m,mins,fare) in enumerate(routes):
        dep=day.replace(hour=h,minute=m)
        fid=db.execute("""INSERT INTO flight(number,origin,destination,plane,departure,arrival,fare)
          VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id""",(f"AL {201+i*2}",origin,dest,planes[i],dep,dep+timedelta(minutes=mins),fare)).fetchone()[0]
        db.execute("INSERT INTO duty(flight_id,crew_id) VALUES(%s,%s)",(fid,crew[i]))
        ref=uuid5(NAMESPACE_DNS,f"airline.local/{fid}/seed")
        db.execute("CALL reserve(%s,%s::bigint,%s::int,'Economy',ARRAY['8D'],0)",(ref,users[i],fid))
        db.execute("CALL settle(%s,true)",(ref,))
        if i%2:
            db.execute("CALL cancel_booking(%s,%s::bigint)",(ref,users[i]))

def main():
    LOCAL.mkdir(exist_ok=True)
    path=LOCAL/"connection.json"
    prior=json.loads(path.read_text()) if path.exists() else {}
    host=input(f"PostgreSQL host [{prior.get('host','127.0.0.1')}]: ").strip() or prior.get("host","127.0.0.1")
    port=int(input(f"Port [{prior.get('port',5432)}]: ") or prior.get("port",5432))
    admin=input("Provisioning role [postgres]: ").strip() or "postgres"
    common=dict(host=host,port=port,user=admin,password=getpass.getpass("PostgreSQL password (local entry): "),connect_timeout=5)
    dbname="airline_course_project"
    login="airline_course_runtime"
    password=prior.get("password") or secrets.token_urlsafe(32)
    with psycopg.connect(**common,dbname="postgres",autocommit=True) as db:
        exists=db.execute("SELECT 1 FROM pg_database WHERE datname=%s",(dbname,)).fetchone()
        if exists and not prior:
            raise RuntimeError("Existing database has no matching project configuration. Choose a clean instance or restore its original .local directory.")
        if not prior and db.execute("SELECT 1 FROM pg_roles WHERE rolname=%s",(login,)).fetchone():
            raise RuntimeError("Runtime role already exists without matching configuration. Existing role preserved.")
        if not exists:
            db.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(dbname)))
        if not prior:
            db.execute(sql.SQL("CREATE ROLE {} LOGIN PASSWORD {}").format(sql.Identifier(login),sql.Literal(password)))
            path.write_text(json.dumps(dict(host=host,port=port,user=login,password=password,dbname=dbname)),encoding="utf-8")
    with psycopg.connect(**common,dbname=dbname,options="-c timezone=Asia/Kolkata") as db:
        db.execute("SELECT pg_advisory_xact_lock(2650400)")
        for n in [1,5,6,7,10,11,12,13,14,15,16,17]:
            db.execute(next((ROOT/"sql").glob(f"{n:02d}_*.sql")).read_text(encoding="utf-8"))
        db.execute((ROOT/"sql"/"20_travellers.sql").read_text(encoding="utf-8"))
        db.execute((ROOT/"sql"/"flight_guard.sql").read_text(encoding="utf-8"))
        seed(db)
        db.execute((ROOT/"sql/service_dates.sql").read_text(encoding="utf-8"))
        db.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        db.execute("GRANT USAGE ON SCHEMA public TO airline_course_runtime")
        db.execute("GRANT SELECT ON ALL TABLES IN SCHEMA public TO airline_course_runtime")
        db.execute("GRANT INSERT,UPDATE ON account,booking,seat,flight,aircraft,crew TO airline_course_runtime")
        db.execute("GRANT INSERT,UPDATE,DELETE ON duty TO airline_course_runtime")
        db.execute("GRANT UPDATE ON connection_rule TO airline_course_runtime")
        db.execute("GRANT INSERT ON payment,refund,notice,action_log,evidence,fare_history TO airline_course_runtime")
        db.execute("GRANT USAGE,SELECT ON ALL SEQUENCES IN SCHEMA public TO airline_course_runtime")
    with connect() as db:
        row=db.execute("SELECT current_database() AS database,current_user AS role,version() AS version").fetchone()
        (ROOT/"docs/outputs/connection.json").write_text(json.dumps(row,indent=2))
    print("Connected to",dbname,". Demo logins are in .local/demo-logins.txt. Run Start_Airline.bat.")
if __name__=="__main__":
    main()
