"""One atomic checkout per itinerary. Persist the retry receipt in the existing action journal."""
from uuid import uuid4
from database import connect, action, reason
from psycopg.types.json import Jsonb
import psycopg

class RequestMismatch(ValueError):
    pass

def settle_trip(actor, key, mode, cabin, legs, approve, people, email, signature):
    payload=dict(traveller_signature=signature,mode=mode,cabin=cabin,legs=legs,simulation="approve" if approve else "decline")
    with connect() as db:
        # Same passenger and retry key always meet at this lock, even on two Flask threads.
        db.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))",(f"{actor}/{key}",))
        prior=db.execute("""SELECT id,kind,outcome,reason,request FROM action_log
            WHERE actor=%s AND request->>'checkout_key'=%s ORDER BY recorded,id""",(actor,key)).fetchall()
        if prior:
            saved=prior[0]["request"]
            if any(saved.get(k)!=v for k,v in payload.items()):
                raise RequestMismatch("This checkout was already submitted with different choices.")
            return receipt(prior,saved)
        refs=[str(uuid4()) for _ in legs]
        req=dict(payload,checkout_key=key,reference=refs[0],references=refs)
        locked=db.execute("""SELECT id,origin,destination,departure,arrival,fare FROM flight
              WHERE id=ANY(%s::int[]) ORDER BY id FOR UPDATE""",([leg["flight"] for leg in legs],)).fetchall()
        flights={f["id"]:f for f in locked}
        before=observations(db,legs,refs)
        ids=[]
        try:
            with db.transaction():
                ids.append(("Booking",action(db,actor,"Booking",req)))
                previous=None
                for leg_no,(leg,ref) in enumerate(zip(legs,refs),1):
                    f=flights.get(leg["flight"])
                    if f is None: reject(db,"Flight unavailable")
                    if previous and f["departure"]<=previous["arrival"]: reject(db,"Choose a later connecting or return flight")
                    if mode=="round-trip" and previous and (f["origin"],f["destination"])!=(previous["destination"],previous["origin"]):
                        reject(db,"Return flight must reverse the outbound route")
                    q=db.execute("SELECT total FROM quote_fare(%s::int,%s,%s::int,%s::int)",(f["fare"],cabin,len(leg["seats"]),leg["bags"])).fetchone()
                    if q["total"]!=leg["quoted"]: reject(db,"Fare changed. Review the new quote.")
                    db.execute("CALL reserve(%s::uuid,%s::bigint,%s::int,%s,%s::text[],%s::int)",(ref,actor,f["id"],cabin,leg["seats"],leg["bags"]))
                    travel_day=f["departure"].date()
                    if leg_no==1:
                        db.execute("INSERT INTO trip_contact(trip_ref,email) VALUES(%s,%s)",(ref,email))
                    db.execute("INSERT INTO trip_leg(ref,trip_ref,leg_no) VALUES(%s,%s,%s)",(ref,refs[0],leg_no))
                    for position,(person,label) in enumerate(zip(people,leg["seats"]),1):
                        dob=person["dob"]
                        age=travel_day.year-dob.year-((travel_day.month,travel_day.day)<(dob.month,dob.day))
                        if age<2 or (person["category"]=="Adult")!=(age>=12):
                            reject(db,f"Traveller {position} does not meet the age category on flight {leg_no}.")
                        if leg_no==1:
                            db.execute("""INSERT INTO traveller(trip_ref,position,category,first_name,last_name,gender,dob)
                               VALUES(%s,%s,%s,%s,%s,%s,%s)""",(ref,position,person["category"],person["first_name"],
                               person["last_name"],person["gender"],dob))
                        db.execute("INSERT INTO traveller_seat(trip_ref,position,ref,label) VALUES(%s,%s,%s,%s)",
                                   (refs[0],position,ref,label))
                    previous=f
                ids.append(("Payment",action(db,actor,"Payment",req)))
                for ref in refs:
                    db.execute("CALL settle(%s::uuid,%s)",(ref,approve))
        except psycopg.Error as exc:
            why=reason(exc)
            after=observations(db,legs,refs)
            for kind,aid in ids:
                db.execute("INSERT INTO action_log(id,actor,kind,request,outcome,reason) VALUES(%s,%s,%s,%s,'Rolled back',%s)",(aid,actor,kind,Jsonb(req),why))
                for table_key,value in before.items():
                    new=after[table_key]
                    db.execute("INSERT INTO evidence(action_id,relation,row_key,old_row,new_row) VALUES(%s,%s,%s,%s,%s)",
                        (aid,*table_key,Jsonb(value) if value is not None else None,Jsonb(new) if new is not None else None))
            return dict(ok=False,reason=why,actions=ids,reference=None,references=[])
        return dict(ok=True,reason="Transaction committed.",actions=ids,reference=refs[0],references=refs)

def reject(db,message):
    # Propagate a business exception through the same savepoint path as a constraint failure.
    from psycopg import sql
    db.execute(sql.SQL("DO $$ BEGIN RAISE EXCEPTION USING MESSAGE = {}; END $$").format(sql.Literal(message)))

def observations(db,legs,refs):
    obs={}
    for leg,ref in zip(legs,refs):
        for table in ["booking","payment","notice"]:
            row=db.execute("SELECT to_jsonb(t)-'account_id' v FROM "+table+" t WHERE ref=%s",(ref,)).fetchone()
            obs[table,ref]=row["v"] if row else None
        for label in leg["seats"]:
            row=db.execute("SELECT to_jsonb(s)-'ref' v FROM seat s WHERE flight_id=%s AND label=%s AND active",(leg["flight"],label)).fetchone()
            obs["seat",f"{leg['flight']}/{label}"]=row["v"] if row else None
    return obs

def receipt(rows,req):
    ok=rows[0]["outcome"]=="Committed"
    return dict(ok=ok,reason="Transaction committed." if ok else rows[0]["reason"],
                actions=[(r["kind"],str(r["id"])) for r in rows],
                reference=req["reference"] if ok else None,references=req["references"] if ok else [])
