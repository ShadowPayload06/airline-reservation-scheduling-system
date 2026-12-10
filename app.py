"""AIRLINE, a loopback-only Flask application. All browser SQL choices are fixed."""
import hmac
import json
import os
import re
import secrets
from datetime import date,datetime,timedelta,timezone
from functools import wraps
from uuid import UUID
import psycopg
from flask import Flask,abort,g,jsonify,request,session,send_from_directory,Response
from flask.json.provider import DefaultJSONProvider
from werkzeug.security import check_password_hash,generate_password_hash
from catalog import modules,EXPLANATIONS
from database import ROOT,LOCAL,connect,read,checkout,cancel,schedule,reason,withdraw_flight
from launcher import APP_ID
from inventory import offers
from journeys import settle_trip, RequestMismatch

IST=timezone(timedelta(hours=5,minutes=30))
class AirlineJSON(DefaultJSONProvider):
    @staticmethod
    def default(value):
        if isinstance(value,datetime):
            return value.astimezone(IST).isoformat()
        if isinstance(value,date):
            return value.isoformat()
        return DefaultJSONProvider.default(value)
app=Flask(__name__)
app.json=AirlineJSON(app)
LOCAL.mkdir(exist_ok=True)
keyfile=LOCAL/"session.key"
try:
    with keyfile.open("xb") as f:
        f.write(secrets.token_bytes(40))
except FileExistsError:
    pass
app.config.update(SECRET_KEY=keyfile.read_bytes(),SESSION_COOKIE_HTTPONLY=True,SESSION_COOKIE_SAMESITE="Strict",
                  SESSION_COOKIE_NAME="airline_session",MAX_CONTENT_LENGTH=32768,TRUSTED_HOSTS=["127.0.0.1","localhost"])

def invalid(msg):
    abort(400,description=msg)
def num(v,lo,hi):
    if isinstance(v,bool) or not str(v).isdigit() or not lo<=int(v)<=hi:
        invalid("A number is outside its allowed range.")
    return int(v)
def short(v,maximum=80):
    if not isinstance(v,str) or not v.strip() or len(v)>maximum:
        invalid("Enter a valid text value.")
    return v.strip()
def code(v):
    val=short(v,3).upper()
    if not re.fullmatch("[A-Z]{3}",val):
        invalid("Choose a three-letter airport code.")
    return val
def uid(v):
    try:
        return str(UUID(str(v)))
    except ValueError:
        invalid("Invalid reference.")
def user():
    if "user" not in g:
        rows=read("SELECT id,display_name,email,role,can_demo,first_name,last_name,gender,dob FROM account WHERE id=%s AND enabled",(session.get("uid"),)) if session.get("uid") else []
        g.user=rows[0] if rows else None
    return g.user
def access(*roles,demo=False):
    def decorate(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            u=user()
            if not u: abort(401,description="Sign in to continue.")
            if (roles and u["role"] not in roles) or (demo and not u["can_demo"]):
                abort(403,description="This account does not have access to this page.")
            return fn(*args,**kwargs)
        return wrapped
    return decorate
@app.before_request
def protect():
    if request.method=="POST":
        token=session.get("csrf")
        if not token or not hmac.compare_digest(token,request.headers.get("X-CSRF-Token","")):
            abort(403,description="Reload the page to renew this session.")
        if not isinstance(request.get_json(silent=True),dict):
            invalid("A JSON object is required.")
@app.after_request
def headers(response):
    response.headers["Cache-Control"]="no-store" if not request.path.startswith("/static/") else "no-cache"
    response.headers["X-Content-Type-Options"]="nosniff"
    response.headers["Referrer-Policy"]="same-origin"
    response.headers["Content-Security-Policy"]="default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
    return response
from werkzeug.exceptions import HTTPException
@app.errorhandler(HTTPException)
def http_error(exc):
    return jsonify(error=exc.description),exc.code
@app.errorhandler(psycopg.Error)
def db_error(exc):
    return jsonify(error=reason(exc) if exc.sqlstate else "PostgreSQL connection unavailable."),409 if exc.sqlstate else 503
@app.get("/")
@app.get("/database-demo")
def shell():
    return send_from_directory(ROOT/"static","index.html")
@app.get("/api/health")
def health():
    read("SELECT id FROM flight LIMIT 1")
    return jsonify(project=APP_ID)
@app.get("/api/session")
def current():
    session.setdefault("csrf",secrets.token_urlsafe(24))
    return jsonify(user=user(),csrf=session["csrf"])
@app.post("/api/auth/<mode>")
def auth(mode):
    p=request.json
    if mode=="logout":
        session.clear()
        return jsonify(ok=True)
    mail=short(p.get("email"),180).lower()
    pw=p.get("password")
    if not isinstance(pw,str) or len(pw)>200 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",mail):
        invalid("Enter a valid email and password.")
    if mode=="register":
        if len(pw)<8:
            invalid("Use at least eight characters for the password.")

        if pw != p.get("confirm_password"):
            invalid("Passwords do not match.")
        first_name = short(p.get("first_name"), 100)
        last_name = short(p.get("last_name"), 100)
        gender = p.get("gender")
        dob = p.get("dob")

        if not first_name or not last_name:
            invalid("Enter your full name.")

        if gender not in ("Male", "Female", "Other"):
            invalid("Select a valid gender.")

        try:
            from datetime import date
            birth_date = date.fromisoformat(dob)
        except (ValueError, TypeError):
            invalid("Enter a valid date of birth.")

        if birth_date > date.today():
            invalid("Date of birth cannot be in the future.")

        display_name = first_name + " " + last_name

        with connect() as db:
            person = db.execute(
                """INSERT INTO account
                (email, display_name, password_hash,
                 first_name, last_name, gender, dob)
                VALUES (%s,%s,%s,%s,%s,%s,%s)
                RETURNING id""",
                (mail, display_name,
                 generate_password_hash(pw),
                 first_name, last_name,
                 gender, birth_date)
            ).fetchone()
    elif mode=="login":
        selected_role = p.get("role")

        if selected_role not in ("passenger", "staff", "admin"):
            invalid("Choose a valid login category.")

        rows = read(
            "SELECT id, password_hash, role FROM account WHERE email=%s AND enabled",
            (mail,)
        )

        if not rows or not check_password_hash(rows[0]["password_hash"], pw):
            abort(401, description="Email or password did not match.")

        if rows[0]["role"] != selected_role:
            abort(403, description="Please select the correct login category.")

        person = rows[0]
    else:
        abort(404)
    session.clear()
    session["uid"]=person["id"]
    return current()
def personal_info(values):
    first=short(values.get("first_name"),100)
    last=short(values.get("last_name"),100)
    gender=values.get("gender")
    if gender not in ("Male","Female","Other"): invalid("Choose a gender.")
    try:
        birth=date.fromisoformat(values.get("dob",""))
    except (ValueError,TypeError):
        invalid("Enter a valid date of birth.")
    if birth>datetime.now(IST).date(): invalid("Date of birth cannot be in the future.")
    return dict(first_name=first,last_name=last,gender=gender,dob=birth)

@app.post("/api/profile")
@access()
def profile():
    p=personal_info(request.json)
    with connect() as db:
        db.execute("""UPDATE account SET display_name=%s,first_name=%s,last_name=%s,gender=%s,dob=%s
                      WHERE id=%s""",(p["first_name"]+" "+p["last_name"],p["first_name"],p["last_name"],p["gender"],p["dob"],user()["id"]))
    return jsonify(ok=True)

@app.post("/api/profile/password")
@access()
def change_password():
    p=request.json
    new=p.get("new_password")
    if not isinstance(new,str) or not 8<=len(new)<=200 or new!=p.get("confirm_password"):
        invalid("Enter matching new passwords between 8 and 200 characters.")
    current=p.get("current_password")
    if not isinstance(current,str) or len(current)>200: invalid("Enter the current password.")
    actor=user()["id"]
    with connect() as db:
        account=db.execute("SELECT password_hash FROM account WHERE id=%s AND enabled FOR UPDATE",(actor,)).fetchone()
        if not account or not check_password_hash(account["password_hash"],current):
            abort(403,description="Current password is incorrect.")
        db.execute("UPDATE account SET password_hash=%s WHERE id=%s",(generate_password_hash(new),actor))
    session.clear()
    session["uid"]=actor
    return jsonify(ok=True)

@app.get("/api/home")
def home():
    airports=read("SELECT * FROM airport ORDER BY city")
    rows=read("""SELECT origin,destination,departure::date AS day FROM flight f WHERE departure>now() AND to_jsonb(f)->>'cancelled_at' IS NULL
         ORDER BY (origin='BLR' AND destination='DEL') DESC,departure LIMIT 1""")
    return jsonify(airports=airports,default=rows[0] if rows else None)
def cabin_value(v):
    if v not in ("Economy","Business"): invalid("Choose a cabin.")
    return v
@app.get("/api/search")
def search():
    a=request.args
    n=num(a.get("travellers",1),1,6)
    cab=cabin_value(a.get("cabin","Economy"))
    sort={"fare":"total","departure":"departure","duration":"minutes"}.get(a.get("sort","departure"))
    if not sort: invalid("Choose a sort order.")
    try: day=date.fromisoformat(a.get("date",""))
    except ValueError: invalid("Choose a valid departure date.")
    return jsonify(rows=offers(code(a.get("origin")),code(a.get("destination")),day,cab,n,a.get("sort","departure")))
@app.get("/api/discover")
def discover():
    a=request.args
    rows=offers(code(a["origin"]) if a.get("origin") else None,
                code(a["destination"]) if a.get("destination") else None,None,
                cabin_value(a.get("cabin","Economy")),num(a.get("travellers",1),1,6))
    return jsonify(rows=[{k:r[k] for k in ("origin","destination","day","total","departure","arrival","id")} for r in rows])
@app.get("/api/flights/<int:fid>")
def seating(fid):
    rows=read("SELECT f.*,a.model,a.seat_rows FROM flight f JOIN aircraft a ON a.id=f.plane WHERE f.id=%s AND f.departure>now() AND to_jsonb(f)->>'cancelled_at' IS NULL",(fid,))
    if not rows: abort(404,description="Flight unavailable.")
    occupied=read("SELECT label FROM seat WHERE flight_id=%s AND active",(fid,))
    return jsonify(flight=rows[0],occupied=[s["label"] for s in occupied])
@app.get("/api/quote/<int:fid>")
def quote(fid):
    a=request.args
    rows=read("""SELECT q.* FROM flight f CROSS JOIN LATERAL quote_fare(f.fare,%s,%s::int,%s::int) q WHERE id=%s AND departure>now() AND to_jsonb(f)->>'cancelled_at' IS NULL""",
              (cabin_value(a.get("cabin")),num(a.get("travellers"),1,6),num(a.get("bags"),0,4),fid))
    if not rows: abort(404)
    return jsonify(rows[0])
@app.post("/api/checkout")
@access()
def purchase():
    p=request.json
    mode=p.get("mode","one-way")
    raw=p.get("legs",[p])
    limits={"one-way":(1,1),"round-trip":(2,2),"multi-city":(2,4)}
    if not isinstance(mode,str) or mode not in limits or not isinstance(raw,list) or not limits[mode][0]<=len(raw)<=limits[mode][1]:
        invalid("Choose a valid number of flights for this trip.")
    if type(p.get("approve")) is not bool: invalid("Choose a simulated payment outcome.")
    legs=[]
    for leg in raw:
        if not isinstance(leg,dict): invalid("Invalid flight selection.")
        seats=leg.get("seats")
        if not isinstance(seats,list) or not 1<=len(seats)<=6 or any(not isinstance(s,str) or not re.fullmatch("[1-9][0-9]?[A-D]",s) for s in seats) or len(set(seats))!=len(seats):
            invalid("Choose one distinct seat for each traveller.")
        legs.append(dict(flight=num(leg.get("flight"),1,2147483647),seats=seats,
                    bags=num(leg.get("bags"),0,4),quoted=num(leg.get("quoted"),1,100000000)))
    if len({l["flight"] for l in legs})!=len(legs) or len({len(l["seats"]) for l in legs})!=1:
        invalid("Choose distinct flights for the same number of travellers.")
    if not read("SELECT to_regclass('public.traveller_seat') AS ready")[0]["ready"]:
        abort(503,description="Checkout requires the project owner to apply sql/20_travellers.sql.")
    raw_people=p.get("passengers")
    if not isinstance(raw_people,list) or len(raw_people)!=len(legs[0]["seats"]):
        invalid("Enter one traveller for every selected seat.")
    people=[]
    for person in raw_people:
        if not isinstance(person,dict) or person.get("category") not in ("Adult","Child"):
            invalid("Select a valid passenger category.")
        info=personal_info(person)
        people.append(dict(info,category=person["category"]))
    if not any(person["category"]=="Adult" for person in people):
        invalid("At least one adult must travel.")
    email=short(p.get("contact"),180).lower()
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+",email):
        invalid("Enter a valid booking contact email.")
    signature=hmac.digest(app.secret_key,json.dumps([email,people],sort_keys=True,default=str).encode(),"sha256").hex()
    try:
        return jsonify(settle_trip(user()["id"],uid(p.get("key")),mode,cabin_value(p.get("cabin")),legs,p["approve"],people,email,signature))
    except RequestMismatch as exc:
        abort(409,description=str(exc))
@app.get("/api/bookings")
@access()
def bookings():
    actor=user()["id"]
    rows=read("""SELECT i.*,coalesce(j.request->>'reference',i.ref::text) AS trip_ref,
       coalesce(j.request->>'mode','one-way') AS trip_mode,f.number,f.origin,f.destination,f.departure,f.arrival,
       ARRAY(SELECT label FROM seat s WHERE s.ref=i.ref ORDER BY label) AS seats,
       ARRAY(SELECT message FROM notice n WHERE n.ref=i.ref ORDER BY id) AS notices
       FROM invoice i JOIN flight f ON f.id=i.flight_id LEFT JOIN LATERAL (SELECT request FROM action_log WHERE actor=i.account_id AND kind='Booking'
       AND outcome='Committed' AND request->'references' ? i.ref::text LIMIT 1) j ON true
       WHERE i.account_id=%s ORDER BY paid_at DESC,departure""",(actor,))
    by_ref={r["ref"]:r for r in rows}
    for r in rows: r["passengers"]=[]
    if rows and read("SELECT to_regclass('public.traveller_seat') AS table_name")[0]["table_name"]:
        manifest=read("""SELECT a.ref,t.first_name,t.last_name,t.category,a.label AS seat,l.trip_ref
           FROM booking b JOIN traveller_seat a ON a.ref=b.ref
           JOIN traveller t USING(trip_ref,position) JOIN trip_leg l ON l.ref=b.ref
           WHERE b.account_id=%s ORDER BY a.ref,t.position""",(actor,))
        for person in manifest:
            row=by_ref.get(person.pop("ref"))
            if row:
                row["trip_ref"]=person.pop("trip_ref")
                row["passengers"].append(person)
    return jsonify(rows=rows)
@app.post("/api/cancel")
@access()
def cancel_route():
    return jsonify(cancel(user()["id"],uid(request.json.get("reference"))))
@app.get("/api/ticket/<uuid:ref>/<fmt>")
@access()
def ticket(ref,fmt):
    view={"xml":"ticket_xml","json":"ticket_json"}.get(fmt)
    if not view: abort(404)
    rows=read("SELECT document FROM "+view+" WHERE ref=%s AND account_id=%s",(ref,user()["id"]))
    if not rows: abort(404)
    data=rows[0]["document"]
    if fmt=="json":
        data=dict(data,validity="Not valid for travel")
    else:
        from xml.etree import ElementTree as ET
        element=ET.fromstring(data)
        element.set("validity","Not valid for travel")
        data=ET.tostring(element,encoding="unicode")
    return Response(json.dumps(data,indent=2) if fmt=="json" else data,mimetype="application/"+fmt,
                    headers={"Content-Disposition":f'attachment; filename="ticket-{ref}.{fmt}"'})
@app.get("/api/workflow")
@access(demo=True)
def workflow():
    actor=user()["id"]
    rows=read("SELECT id,kind,outcome,recorded FROM action_log WHERE actor=%s ORDER BY recorded DESC,id DESC LIMIT 40",(actor,))
    choice=request.args.get("action")
    selected=uid(choice) if choice else (rows[0]["id"] if rows else None)
    detail=None
    if selected:
        hits=read("SELECT id,kind,request,outcome,reason,recorded FROM action_log WHERE id=%s AND actor=%s",(selected,actor))
        if not hits: abort(404,description="Action unavailable for this account.")
        detail=hits[0]
        detail["evidence"]=read("SELECT relation,row_key,old_row,new_row FROM evidence WHERE action_id=%s ORDER BY id",(selected,))
        detail["steps"],detail["sql"],detail["keys"]=EXPLANATIONS[detail["kind"]]
        detail["related"]=[]
        if detail["kind"] in ("Booking","Payment"):
            detail["related"]=read("""SELECT l.id,l.kind,e.relation,e.row_key,e.old_row,e.new_row FROM action_log l
               JOIN evidence e ON e.action_id=l.id WHERE l.actor=%s AND l.id<>%s AND l.kind IN ('Booking','Payment')
               AND l.request->>'reference'=%s ORDER BY e.id""",(actor,selected,detail["request"]["reference"]))
    return jsonify(actions=rows,detail=detail,modules=modules())
@app.get("/api/modules/<int:n>")
@access(demo=True)
def module(n):
    if not 1<=n<=19: abort(404)
    item=modules()[n-1]
    return jsonify(sql=(ROOT/"sql"/item["file"]).read_text(encoding="utf-8"),**item)
@app.get("/api/operations")
@access("staff","admin")
def operations():
    return jsonify(planes=read("SELECT id,registration,model,seat_rows FROM aircraft ORDER BY id"),
       crew=read("SELECT * FROM crew ORDER BY id"),flights=read("""SELECT f.*,CASE WHEN to_jsonb(f)->>'cancelled_at' IS NOT NULL THEN 'Cancelled' ELSE flight_status(f.departure,f.arrival) END AS status,ARRAY(SELECT crew_id FROM duty WHERE flight_id=f.id ORDER BY crew_id) AS crew FROM flight f ORDER BY departure"""))
@app.post("/api/schedule")
@access("staff","admin")
def timetable():
    p=request.json
    v=dict(number=short(p.get("number"),12),origin=code(p.get("origin")),destination=code(p.get("destination")),
           plane=num(p.get("plane"),1,2147483647),fare=num(p.get("fare"),1,1000000))
    if p.get("id"): v["id"]=num(p["id"],1,2147483647)
    for field in ["departure","arrival"]:
        try:
            dt=datetime.fromisoformat(short(p.get(field),35))
            v[field]=dt.replace(tzinfo=IST).isoformat() if dt.tzinfo is None else dt.isoformat()
        except ValueError: invalid("Enter a valid local date and time.")
    if datetime.fromisoformat(v["arrival"])<=datetime.fromisoformat(v["departure"]): invalid("Arrival must follow departure.")
    people=p.get("crew",[])
    if not isinstance(people,list) or len(people)>20: invalid("Choose crew members.")
    v["crew"]=[num(x,1,2147483647) for x in people]
    return jsonify(schedule(user()["id"],v))
@app.post("/api/fleet/<kind>")
@access("staff","admin")
def fleet(kind):
    p=request.json
    with connect() as db:
        if kind=="plane":
            db.execute("""INSERT INTO aircraft(registration,model,seat_rows) VALUES(%s,%s,%s)
               ON CONFLICT(registration) DO UPDATE SET model=excluded.model""",
                       (short(p.get("registration"),12),short(p.get("model"),40),num(p.get("rows"),3,40)))
        elif kind=="crew":
            supervisor=num(p["supervisor"],1,2147483647) if p.get("supervisor") else None
            name=short(p.get("callsign"),40)
            db.execute("LOCK TABLE crew IN SHARE ROW EXCLUSIVE MODE")
            cyclic=db.execute("""WITH RECURSIVE chain AS (SELECT id,supervisor,callsign FROM crew WHERE id=%s
               UNION SELECT c.id,c.supervisor,c.callsign FROM crew c JOIN chain x ON x.supervisor=c.id)
               SELECT FROM chain WHERE callsign=%s""",(supervisor,name)).fetchone()
            if cyclic is not None: invalid("This supervisor would create a cycle.")
            db.execute("INSERT INTO crew(callsign,supervisor) VALUES(%s,%s) ON CONFLICT(callsign) DO UPDATE SET supervisor=excluded.supervisor",(name,supervisor))
        else: abort(404)
    return jsonify(ok=True)
@app.get("/api/admin")
@access("admin")
def admin():
    return jsonify(
        users=read("SELECT id,display_name,email,role,can_demo,enabled FROM account ORDER BY id"),
        reports=read("SELECT * FROM revenue ORDER BY id"),
        airports=read("SELECT * FROM airport ORDER BY city,code"),
        routes=read("""SELECT origin,destination,count(*) AS departures,
            count(*) FILTER(WHERE departure>now() AND to_jsonb(f)->>'cancelled_at' IS NULL) AS upcoming
            FROM flight f GROUP BY origin,destination ORDER BY origin,destination"""),
        flights=read("""SELECT f.id,f.number,f.departure,f.origin,f.destination,a.registration,a.seat_rows*4 AS capacity,
            CASE WHEN to_jsonb(f)->>'cancelled_at' IS NOT NULL THEN 'Cancelled' ELSE flight_status(f.departure,f.arrival) END AS status,
            (SELECT count(*) FROM seat s WHERE s.flight_id=f.id AND s.active) AS occupied,
            ARRAY(SELECT c.callsign FROM duty d JOIN crew c ON c.id=d.crew_id WHERE d.flight_id=f.id ORDER BY c.callsign) AS roster
            FROM flight f JOIN aircraft a ON a.id=f.plane ORDER BY f.departure DESC"""),
        reservations=read("""SELECT i.ref,i.status,i.cabin,i.total,i.refunded,i.paid_at,i.method,a.display_name,f.number,f.departure,
            ARRAY(SELECT s.label FROM seat s WHERE s.ref=i.ref ORDER BY label) AS seats
            FROM invoice i JOIN account a ON a.id=i.account_id JOIN flight f ON f.id=i.flight_id ORDER BY paid_at DESC"""),
        actions=read("""SELECT l.id,l.kind,l.outcome,l.reason,l.recorded,a.display_name FROM action_log l
            LEFT JOIN account a ON a.id=l.actor ORDER BY recorded DESC,id DESC LIMIT 100"""))

@app.post("/api/admin/withdraw")
@access("admin")
def withdraw():
    return jsonify(withdraw_flight(user()["id"],num(request.json.get("id"),1,2147483647)))

@app.post("/api/admin/cancel-reservation")
@access("admin")
def cancel_reservation():
    ref=uid(request.json.get("ref"))
    rows=read("SELECT account_id FROM booking WHERE ref=%s",(ref,))
    if not rows: abort(404,description="Reservation not found.")
    return jsonify(cancel(user()["id"],ref,rows[0]["account_id"]))

@app.post("/api/admin/airport")
@access("admin")
def save_airport():
    p=request.json
    try:
        lat,lon=float(p["lat"]),float(p["lon"])
    except (KeyError,TypeError,ValueError):
        invalid("Enter latitude and longitude.")
    if not -90<=lat<=90 or not -180<=lon<=180: invalid("Coordinates are outside the map.")
    with connect() as db:
        db.execute("""INSERT INTO airport(code,name,city,lat,lon) VALUES(%s,%s,%s,%s,%s)
            ON CONFLICT(code) DO UPDATE SET name=excluded.name,city=excluded.city,lat=excluded.lat,lon=excluded.lon""",
            (code(p.get("code")),short(p.get("name"),120),short(p.get("city"),100),lat,lon))
    return jsonify(ok=True)

@app.post("/api/admin")
@access("admin")
def manage():
    p=request.json
    target=num(p.get("id"),1,2147483647)
    if target==user()["id"]: invalid("Use another administrator to edit this account.")
    if p.get("role") not in ("passenger","staff","admin") or any(type(p.get(k)) is not bool for k in ["enabled","can_demo"]): invalid("Invalid account settings.")
    with connect() as db:
        db.execute("UPDATE account SET role=%s,can_demo=%s,enabled=%s WHERE id=%s",(p["role"],p["can_demo"],p["enabled"],target))
    return jsonify(ok=True)
