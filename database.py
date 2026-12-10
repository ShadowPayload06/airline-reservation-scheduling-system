"""PostgreSQL access, transaction boundaries and action capture."""
import json
import os
from pathlib import Path
from uuid import uuid4

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

ROOT = Path(__file__).resolve().parent
LOCAL = Path(os.environ.get("AIRLINE_STATE_DIR", ROOT / ".local"))


def config():
    path = LOCAL / "connection.json"
    return json.loads(path.read_text()) if path.exists() else {}


def connect():
    options = config()
    dsn = os.environ.get("AIRLINE_DSN")
    return psycopg.connect(dsn or "", **({} if dsn else options), connect_timeout=4,
                           options="-c timezone=Asia/Kolkata -c statement_timeout=15000",
                           row_factory=dict_row)


def read(sql, params=()):
    with connect() as db:
        return db.execute(sql, params).fetchall()


def action(db, actor, kind, request):
    aid = uuid4()
    db.execute("INSERT INTO action_log(id,actor,kind,request,outcome,reason) VALUES(%s,%s,%s,%s,'Committed',%s)",
               (aid, actor, kind, Jsonb(request), "All checks passed in the transaction."))
    db.execute("SELECT set_config('airline.action',%s,true)", (str(aid),))
    return str(aid)


def reason(exc):
    names = {"one_active_seat": "A selected seat is already reserved.", "aircraft_time": "Aircraft assignments overlap.",
             "crew_time": "Crew assignments overlap.", "refund_pkey": "A refund already exists."}
    if exc.diag.constraint_name in names:
        return names[exc.diag.constraint_name]
    if exc.sqlstate == "P0001":
        return exc.diag.message_primary
    return {"23505": "A unique key already exists.", "23503": "The referenced record is unavailable.",
            "23514": "A check constraint rejected the values.", "P0002": "The requested record was not found.",
            "40001": "A concurrent transaction changed this record. Retry the request.",
            "40P01": "PostgreSQL resolved a deadlock. Retry the request."}.get(exc.sqlstate, "Database check failed (" + str(exc.sqlstate) + ").")


def transact(actor, request, steps, observe):
    """Outer transaction owns the evidence. Only the inner business unit rolls back."""
    ids = []
    with connect() as db:
        before = observe(db)
        try:
            with db.transaction():
                for kind, run in steps:
                    ids.append((kind, action(db, actor, kind, request)))
                    run(db)
        except psycopg.Error as exc:
            why = reason(exc)
            after = observe(db)
            for kind, aid in ids:
                db.execute("INSERT INTO action_log VALUES (%s,%s,%s,%s,'Rolled back',%s,DEFAULT)",
                           (aid, actor, kind, Jsonb(request), why))
                for key in dict.fromkeys([*before, *after]):
                    db.execute("INSERT INTO evidence(action_id,relation,row_key,old_row,new_row) VALUES(%s,%s,%s,%s,%s)",
                               (aid, *key, Jsonb(before[key]) if key in before and before[key] is not None else None,
                                Jsonb(after[key]) if key in after and after[key] is not None else None))
            return {"ok": False, "reason": why, "actions": ids}
    return {"ok": True, "reason": "Transaction committed.", "actions": ids}


def checkout(actor, flight, cabin, seats, bags, approve, quoted=None):
    ref = str(uuid4())
    req = dict(reference=ref, flight=flight, cabin=cabin, seats=seats, bags=bags, simulation="approve" if approve else "decline")

    def observe(db):
        db.execute("SELECT id FROM flight WHERE id=%s FOR UPDATE", (flight,))
        state = {("booking",ref): None, ("payment",ref): None}
        for label in seats:
            row = db.execute("SELECT to_jsonb(s)-'ref' AS value FROM seat s WHERE flight_id=%s AND label=%s AND active", (flight,label)).fetchone()
            state["seat",f"{flight}/{label}"] = row["value"] if row else None
        return state

    def reserve(db):
        if quoted is not None:
            current=db.execute("SELECT q.total FROM flight f CROSS JOIN LATERAL quote_fare(f.fare,%s,%s::int,%s::int) q WHERE f.id=%s",(cabin,len(seats),bags,flight)).fetchone()
            if current and current["total"] != quoted:
                db.execute("DO $$ BEGIN RAISE EXCEPTION 'Fare changed. Review the new quote before paying'; END $$")
        db.execute("CALL reserve(%s::uuid,%s::bigint,%s::int,%s,%s::text[],%s::int)", (ref,actor,flight,cabin,seats,bags))

    steps = [("Booking", reserve),
             ("Payment", lambda db: db.execute("CALL settle(%s::uuid,%s)", (ref,approve)))]
    result = transact(actor,req,steps,observe)
    return dict(result,reference=ref if result["ok"] else None)


def cancel(actor, ref, owner=None):
    owner=actor if owner is None else owner
    match=read("""SELECT request->'references' refs FROM action_log
        WHERE actor=%s AND kind='Booking' AND outcome='Committed' AND request->'references' ? %s LIMIT 1""",(owner,ref))
    refs=match[0]["refs"] if match else [ref]
    def observe(db):
        state={}
        for ticket in sorted(refs):
            row=db.execute("SELECT status,total FROM booking WHERE ref=%s AND account_id=%s FOR UPDATE",(ticket,owner)).fetchone()
            state["booking",ticket]=row
            if row:
                state["refund",ticket]=db.execute("SELECT amount,status FROM refund WHERE ref=%s",(ticket,)).fetchone()
        return state
    def release(db):
        states=db.execute("SELECT ref,status FROM booking WHERE account_id=%s AND ref=ANY(%s::uuid[]) ORDER BY ref FOR UPDATE",(owner,refs)).fetchall()
        remaining=[r for r in states if r["status"]=="Confirmed"]
        if not remaining or len(states)!=len(refs):
            db.execute("DO $$ BEGIN RAISE EXCEPTION 'Cancellation unavailable'; END $$")
        for ticket in (r["ref"] for r in remaining):
            db.execute("CALL cancel_booking(%s::uuid,%s::bigint)",(ticket,owner))
    return transact(actor,{"reference":refs[0],"references":refs},[("Cancellation",release)],observe)


def schedule(actor, values):
    fid = values.get("id")
    def observe(db):
        # Serialize staff edits, including capture of the prior row and conflicting assignments.
        db.execute("LOCK TABLE flight IN SHARE ROW EXCLUSIVE MODE")
        rows = db.execute("""SELECT id,to_jsonb(f) AS v FROM flight f WHERE id=%s OR
           (plane=%s AND tstzrange(departure,arrival,'[)') && tstzrange(%s,%s,'[)'))""",
           (fid,values["plane"],values["departure"],values["arrival"])).fetchall()
        result = {("flight",str(r["id"])):r["v"] for r in rows}
        duties = db.execute("""SELECT flight_id,crew_id,to_jsonb(d) AS v FROM duty d WHERE flight_id=%s OR
           (crew_id=ANY(%s::int[]) AND slot && tstzrange(%s,%s,'[)'))""",
           (fid,values["crew"],values["departure"],values["arrival"])).fetchall()
        for d in duties:
            result["duty",f"{d['flight_id']}/{d['crew_id']}"] = d["v"]
        if not result:
            result["flight",str(fid or "new flight")] = None
        return result

    def change(db):
        args = tuple(values[k] for k in ("number","origin","destination","plane","departure","arrival","fare"))
        if fid:
            db.execute("DELETE FROM duty WHERE flight_id=%s",(fid,))
            row = db.execute("""UPDATE flight SET number=%s,origin=%s,destination=%s,plane=%s,departure=%s,arrival=%s,fare=%s
                WHERE id=%s AND to_jsonb(flight)->>'cancelled_at' IS NULL RETURNING id""",(*args,fid)).fetchone()
            if not row:
                db.execute("DO $$ BEGIN RAISE EXCEPTION 'Flight missing'; END $$")
        else:
            row = db.execute("""INSERT INTO flight(number,origin,destination,plane,departure,arrival,fare)
                VALUES(%s,%s,%s,%s,%s,%s,%s) RETURNING id""",args).fetchone()
        for person in values["crew"]:
            db.execute("INSERT INTO duty(flight_id,crew_id) VALUES(%s,%s)",(row["id"],person))
    return transact(actor,values,[("Scheduling",change)],observe)

def withdraw_flight(actor, flight_id):
    def observe(db):
        row=db.execute("SELECT id,number,cancelled_at::text FROM flight WHERE id=%s FOR UPDATE",(flight_id,)).fetchone()
        return {("flight",str(flight_id)):row}
    def withdraw(db):
        changed=db.execute("""UPDATE flight SET cancelled_at=clock_timestamp() WHERE id=%s
            AND departure>clock_timestamp() AND cancelled_at IS NULL RETURNING id""",(flight_id,)).fetchone()
        if not changed:
            db.execute("DO $$ BEGIN RAISE EXCEPTION 'Only a future scheduled flight can be cancelled'; END $$")
        tickets=db.execute("""SELECT ref,account_id FROM booking WHERE flight_id=%s AND status='Confirmed'
                             ORDER BY ref FOR UPDATE""",(flight_id,)).fetchall()
        for ticket in tickets:
            db.execute("CALL cancel_booking(%s::uuid,%s::bigint)",(ticket["ref"],ticket["account_id"]))
            db.execute("INSERT INTO notice(ref,message) VALUES(%s,%s)",(ticket["ref"],"The airline cancelled this flight. Other itinerary legs keep their recorded status."))
    return transact(actor,{"flight":flight_id},[("Flight cancellation",withdraw)],observe)
