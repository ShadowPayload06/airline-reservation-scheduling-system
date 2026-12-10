"""Build both course PDFs from the module notes, browser evidence and real screenshots."""
import json
import re
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
D=ROOT/"docs"
TEST=json.loads((D/"outputs/live-browser.json").read_text(encoding="utf8"))
TRACE=dict(TEST["trace"],**json.loads((D/"outputs/showcase.json").read_text(encoding="utf8")))
SCHEMA=json.loads((D/"outputs/schema.json").read_text())
MOD=json.loads((D/"outputs/modules/index.json").read_text())
for name,font in [("Body","segoeui.ttf"),("Bold","segoeuib.ttf"),("Title","georgia.ttf")]:
    pdfmetrics.registerFont(TTFont(name,"C:/Windows/Fonts/"+font))
W,H=A4
NAVY="#102e3b"; TEAL="#096562"; GOLD="#a77c3e"; LIGHT="#e9f0e8"; TEXT="#1d3841"; MUTED="#4a6264"
notes=[]
for p in sorted((D/"notes").glob("*.md")):
    lines=p.read_text(encoding="utf-8").splitlines()
    notes.append(dict(title=lines[0][7:].strip(" ·"),owner=lines[2].split(".")[0].split(": ")[1],file=lines[4][8:],
                      purpose=lines[6][9:],mechanism=lines[8][11:],qa=[x[2:].split("? ",1) for x in lines if x.startswith("- ")]))

class Book:
    def __init__(self,file,label):
        self.c=Canvas(str(D/file),pagesize=A4,pageCompression=1);self.label=label;self.page=0;self.y=H
        self.c.setTitle("AIRLINE | "+label);self.c.setAuthor("26CSA504 · MCA Semester 1 · Amrita Mysuru")
    def ink(self,c):self.c.setFillColor(HexColor(c))
    def line(self,x1,y1,x2,y2,color="#c8d6cc"):
        self.c.setStrokeColor(HexColor(color));self.c.line(x1,y1,x2,y2)
    def raw(self,x,y,s,font="Body",size=11,col=TEXT):
        self.ink(col);self.c.setFont(font,size);self.c.drawString(x,y,s)
    def pagehead(self,kicker,title,sub=""):
        if self.page:self.c.showPage()
        self.page+=1
        self.ink("#fbfaf5");self.c.rect(0,0,W,H,fill=1,stroke=0)
        self.ink(NAVY);self.c.rect(0,H-50,W,50,fill=1,stroke=0)
        self.raw(38,H-31,"A I R L I N E","Bold",15,"#faf7e9")
        self.raw(165,H-30,self.label,"Body",10,"#e3e8dc")
        self.line(38,37,W-38,37)
        self.raw(38,23,"26CSA504  /  MCA SEMESTER 1  /  AMRITA MYSURU","Bold",8,MUTED)
        self.raw(W-65,22,f"{self.page:02d}","Bold",10,TEAL)
        self.y=H-80;self.text(kicker.upper(),"Bold",9,GOLD,3);self.text(title,"Title",27,NAVY,7)
        if sub:self.text(sub,"Body",11,MUTED,12)
    def at(self,x,top,w,txt,font,size,col):
        p=Paragraph(escape(str(txt)).replace("\n","<br/>"),ParagraphStyle("body",fontName=font,fontSize=size,leading=size*1.32,textColor=HexColor(col),splitLongWords=1))
        _,hh=p.wrap(w,H);p.drawOn(self.c,x,top-hh);return hh
    def text(self,txt,font="Body",size=11,col=TEXT,gap=7):
        self.y-=self.at(38,self.y,W-76,txt,font,size,col)+gap
        self.check()
    def check(self):
        if self.y<43:raise ValueError(f"Page {self.page} of {self.label} overflows at {self.y}")
    def heading(self,s):self.text(s,"Bold",15,TEAL,4)
    def table(self,heads,rows,widths,size=9.6):
        total=W-76;ws=[v*total for v in widths]
        for i,row in enumerate([heads,*rows]):
            style="Bold" if i==0 else "Body"
            pars=[Paragraph(escape(str(v)),ParagraphStyle("cell",fontName=style,fontSize=size,leading=size*1.29,textColor=HexColor("#ffffff" if i==0 else TEXT))) for v in row]
            hs=[p.wrap(w-12,H)[1] for p,w in zip(pars,ws)];height=max(hs)+11
            self.ink(TEAL if i==0 else ("#eef2ea" if i%2 else "#fffef8"))
            self.c.rect(38,self.y-height,total,height,fill=1,stroke=0)
            x=38
            for p,w,h in zip(pars,ws,hs):p.drawOn(self.c,x+6,self.y-h-5);x+=w
            self.y-=height
        self.y-=12;self.check()
    def photo(self,n,caption,maxh=250,crop=None):
        im=Image.open(ROOT/"screenshots"/("live-"+("showcase-"+n if n in ("invoice","booking","payment-rows","refund") else n)+".png"))
        if crop:im=im.crop(crop)
        w,h=im.size;scale=min((W-76)/w,maxh/h);sw,sh=w*scale,h*scale
        x=(W-sw)/2
        self.c.drawImage(ImageReader(im),x,self.y-sh,sw,sh)
        self.c.setStrokeColor(HexColor("#b9c8c0"));self.c.rect(x,self.y-sh,sw,sh,fill=0)
        self.y-=sh+5;self.text("Windows Chrome  /  live PostgreSQL   |   "+caption,"Body",8.6,MUTED,12)
    def cue(self,who,s):
        self.heading(who+" · speaking cue");self.text(s)
    def save(self):self.c.save()
    def feature(self,name,why,how,result,files):
        self.heading(name)
        self.table(["What we built","Why we used it","How it works","Verified result"],[[name,why,how,result]],[.17,.22,.34,.27],9.5)
        self.text(files,"Body",9,MUTED,13)

PURPOSE={
"account":"Passenger identity, session eligibility and staff roles",
"airport":"IATA code, city, airport name and map coordinates","aircraft":"Fleet, physical seat rows, amenities and service data",
"crew":"Crew callsigns and optional reporting manager","flight":"One scheduled departure with its route, aircraft, interval and base fare",
"duty":"Crew assignment and occupied time interval","booking":"Immutable accepted fare and current reservation status per leg",
"seat":"Selected seat labels and active allocation","payment":"One simulated settlement per leg","refund":"One simulated refund per settlement",
"notice":"Passenger messages generated by triggers","action_log":"An actor’s request, action ID, outcome and timestamp",
"evidence":"Copied row keys and before/after values for an action","connection_rule":"Two legs validated as an allowed connection",
"fare_history":"Old and new prices when a flight fare changes","widebody":"Two-aisle aircraft specialization",
"cabin_catalog":"Teaching relation with an amenities array","premium_catalog":"Inherited cabin relation with lounge access"}
def architecture(b):
    for name,desc in [("01   Browser","Flights, My bookings and the read-only workflow page. Local HTML, SVG, CSS and JavaScript."),
                      ("02   Flask","Validate the session, trip request and CSRF token. Authorize reads and writes."),
                      ("03   psycopg","Use parameterized queries, one connection and a savepoint per checkout."),
                      ("04   PostgreSQL","Lock flights, reserve seats, settle or roll back. Capture evidence under unique IDs.")]:
        b.ink(LIGHT);b.c.roundRect(38,b.y-39,W-76,39,5,fill=1,stroke=0)
        b.raw(48,b.y-23,name,"Bold",11,TEAL)
        b.at(166,b.y-5,W-215,desc,"Body",9.4,TEXT);b.y-=46
    b.text("The booking response carries the action IDs. A browser storage event and polling prompt Tab 2 to read the signed-in passenger’s history.","Body",10,MUTED)
def schema_pages(b):
    sections=[("Fleet and schedules",["flight","duty","crew","connection_rule","widebody","fare_history"]),
              ("Passenger and settlement",["booking","seat","payment","refund","notice"]),
              ("Action history and coursework",["action_log","evidence"])]
    for label,children in sections:
        b.pagehead("Verified ER diagram · public schema",label,"Read each arrow from a referenced parent key to the foreign key in the child. Repeated entities show different relationships.")
        for child in children:
            entry=SCHEMA["tables"][child];parents=entry["fk"];top=b.y
            height=max(36,len(parents)*26)
            b.ink("#e3eff3");b.c.roundRect(W-200,top-height,162,height,4,fill=1,stroke=0)
            b.raw(W-190,top-height/2+1,child,"Bold",12,TEAL)
            b.raw(W-190,top-height/2-12,"PK  "+", ".join(entry["pk"]),"Body",8.4,TEXT)
            for i,fk in enumerate(parents):
                y=top-12-i*26
                b.ink(LIGHT);b.c.roundRect(38,y-10,142,20,4,fill=1,stroke=0)
                b.raw(45,y-3,fk['target']+"."+','.join(fk['references']),"Bold",9,TEXT)
                b.line(181,y,W-201,y);b.line(W-206,y+3,W-201,y);b.line(W-206,y-3,W-201,y)
                b.ink("#fbfaf5");b.c.rect(193,y-7,181,14,fill=1,stroke=0)
                card="0..1" if fk["columns"]==entry["pk"] else "many"
                b.raw(198,y-3,("0..1" if fk["optional"] else "1")+"  →  "+card+"     "+", ".join(fk["columns"]),"Body",9,MUTED)
            b.y-=height+14
        if children==["action_log","evidence"]:
            b.heading("PostgreSQL table inheritance")
            for rel in SCHEMA["inheritance"]:
                b.text(rel["child"]+" inherits from "+rel["parent"]+". The catalogue reports inheritance separately from foreign keys.")
            b.text("cabin_catalog and premium_catalog have no declared primary key. They are teaching tables. Live seat uniqueness is enforced in seat.")
        b.text("Source: tools/schema_catalog.py → docs/outputs/schema.json. The installed public schema has "+str(len(SCHEMA["tables"]))+" tables and "+str(sum(len(v["fk"]) for v in SCHEMA["tables"].values()))+" foreign keys.","Body",9,MUTED)
def pair(b,left,right):
    top=b.y;bottom=top
    for i,(n,label) in enumerate([left,right]):
        img=Image.open(ROOT/"screenshots"/("live-"+("showcase-"+n if n in ("invoice","booking","payment-rows","refund") else n)+".png"));width=(W-88)/2;crop={"booking":(16,23,405,203),"conflict":(15,20,530,151)}.get(n)
        if crop:img=img.crop(crop)
        scale=min(width/img.width,160/img.height)
        x=38+i*(width+12);sw=img.width*scale;sh=img.height*scale
        b.c.drawImage(ImageReader(img),x,top-sh,sw,sh)
        h=b.at(x,top-sh-4,width,label,"Body",8.7,MUTED)
        bottom=min(bottom,top-sh-8-h)
    b.y=bottom-12;b.check()
def amounts():
    paid=next(r["new_row"] for r in TRACE["payment"]["evidence"] if r["relation"]=="payment")
    refund=next(r["new_row"] for r in TRACE["cancel"]["evidence"] if r["relation"]=="refund")
    return paid["amount"],refund["amount"]
def course(b):
    tasks={v:k+1 for k,v in enumerate([1,2,3,4,5,6,7,10,11,13,14,15])}
    b.table(["Module","Task","Owner","Script topic"],[[str(i).zfill(2),str(tasks.get(i,"—")),n["owner"],n["title"]] for i,n in enumerate(notes,1)],[.13,.1,.13,.64],9.4)
def presentation():
    b=Book("AIRLINE_Presentation.pdf","Presentation guide")
    b.pagehead("Member C · introduction","Airline Reservation and Scheduling System","26CSA504 · Advanced DBMS · MCA Semester 1")
    b.text("AIRLINE connects flight planning and reservation management to a live explanation of each database action. Keep both pages visible while presenting.")
    b.photo("search","The search form loads real future fares.",183)
    architecture(b)
    b.cue("All members","We share the design and Module 01. A presents queries and concurrency, B presents procedures and exchange formats, and C presents the application, scheduling and measured plans.")
    b.pagehead("Members A and B · planning","Plan a trip and choose seats")
    b.table(["Exact clicks","What to point out"],[["Explore → a destination price","The local map shows routes and available fares from the chosen airport."],["Flights → Fare calendar → priced day","A priced cell is the lowest eligible total for that date."],["Search flights → Departure time / Maximum fare","Compare totals for the selected cabin and party size."],["Tick Compare on two flights → Compare flights","Compare fare, departure, duration and remaining seats."],["Choose seats → select a seat → Review fare","Occupied seats are disabled. Edit seats preserves valid selections."],["Round trip or Multi-city → Choose next flight","Select each flight and seat before approving the combined trip."]],[.48,.52])
    b.photo("multi-booking","A two-leg itinerary in My bookings.",190)
    b.cue("Member A","Seat selection reads inventory. A database reservation starts when the passenger submits payment.")
    b.pagehead("Member B · live checkout","Match the booking to its workflow")
    b.text("Trace reference  "+TRACE["reference"],"Bold",10,TEAL)
    pair(b,("booking","Booking tab · transaction result"),("payment-rows","Workflow tab · captured payment row"))
    paid,_=amounts()
    b.table(["Click or observation","Verified database result"],[["Approve payment → Pay","reserve wrote booking and seat. settle wrote a simulated payment of ₹"+str(paid)+"."],["Leave Database Workflow on Follow latest","The exact Payment action ID appeared without page navigation."],["Payment action ID",str(TRACE["payment"]["id"])],["Explain this action → Booking","The earlier Booking ID opens its stored row images."],["Reuse the checkout request","The retry returned the original reference and action IDs."]],[.36,.64])
    b.cue("Member B","Identify the same reference on both sides. The payment and the booking have separate action IDs within one transaction.")
    b.pagehead("Member B · rollback","Decline a simulated payment")
    b.text("Search again → Choose seats → Review fare → Decline payment → Pay. Keep the workflow page on its latest action.")
    b.photo("decline-rows","The observer checked the requested rows before and after rollback.",223)
    fail=TRACE["decline"];b.table(["Evidence","Observed value"],[["Action ID",fail["id"]],["PostgreSQL outcome",fail["outcome"]],["Reason",fail["reason"]],["Unchanged observations",str(sum(r["old_row"]==r["new_row"] for r in fail["evidence"]))+" of "+str(len(fail["evidence"]))+" row keys."],["Business rows persisted","The integration test checked zero booking, seat, payment and notice rows for its declined reference."]],[.34,.66])
    b.cue("Member B","settle raises an exception. Rolling back the savepoint discards the reservations. The outer transaction saves the explanation.")
    b.pagehead("Members A and C · integrity","Cancel, refund and reject a conflict")
    pair(b,("refund","Workflow · refund evidence"),("conflict","Staff desk · rejected schedule"))
    _,refund=amounts()
    b.table(["Presentation clicks","Evidence"],[["My bookings → Upcoming → View invoice","The invoice shows the accepted fare. Both downloaded ticket formats say Not valid for travel."],["Cancel booking → Confirm cancellation","The reference received a ₹"+str(refund)+" simulated refund. Its active seat became available."],["My bookings → Cancelled","The trip displays cancelled and refunded statuses; its invoice remains available."],["Staff → Operations → new number, occupied aircraft and time → Save schedule",TRACE["conflict"]["reason"]+" The existing flight and roster stayed intact."]],[.46,.54])
    b.cue("Member C","Show the exclusion constraint and half-open interval. Adjacent duties may share an endpoint. Overlapping duties cannot share a resource.")
    b.pagehead("All members · coursework","Nineteen modules, twelve tasks","The remaining seven modules extend the faculty tasks. All 19 numbered SQL scripts executed on PostgreSQL 19.")
    course(b)
    b.text("External XQuery is supplied for BaseX. PostgreSQL uses PL/pgSQL. Ask faculty to approve any substitution for an Oracle-specific task.","Body",9,MUTED)
    b.pagehead("Rehearsal · three members","First live demonstration")
    b.table(["Speaker","Clicks and speaking cue"],[["C","Double-click Start_Airline.bat. Snap Flights and Database Workflow side by side. Explain browser → Flask → psycopg → PostgreSQL."],["A","Sign in with the local demo passenger. Search the prefilled route. Compare two flights. Point to fare and available seats."],["B","Choose seats → Review fare → Approve payment → Pay. Match the booking reference on both pages."],["B","My bookings → View invoice → Back to bookings → Cancel booking → Confirm cancellation. Read the refund."],["B","Repeat with Decline payment. Show the before/after table for the rollback."],["C","Sign out, sign in as staff, then demonstrate an overlapping schedule. Use the admin account for the revenue report."],["A","Open the coursework index. Explain why the last-seat race has only one committed winner."],["All","Open a module you own. End with the measured results and the local-only operating boundary."]],[.16,.84])
    b.heading("Verified on Windows")
    b.text("Live browser, signed-in evidence, atomic multi-leg checkout, refunds and offline requests passed. The presentation uses local inventory and simulated settlement. External XQuery and physical display scaling remain unverified.")
    b.save()
def sample(b,file,needle):
    source=(ROOT/file).read_text(encoding="utf8")
    line=next(s.strip() for s in source.splitlines() if needle in s)
    # Summarize very long JavaScript lines at the call site.
    fragment=line if len(line)<=162 else needle
    b.text(file+"    "+fragment,"Bold",9,TEAL,9)
def report():
    b=Book("AIRLINE_Project_Report.pdf","Project report")
    b.pagehead("Project brief","Airline Reservation and Scheduling System","26CSA504 · MCA Semester 1 · Amrita Mysuru")
    b.heading("Project objectives");b.text("Let a passenger compare live fares, book one or more flights atomically, read an invoice and cancel a trip. Let staff change schedules without double-assigning a resource. Give presenters a durable explanation of every transaction.")
    b.photo("search","Prefilled flight search and live destination prices.",215)
    b.table(["Layer","Verified implementation"],[["Windows runtime","Native Python 3.12, Flask, psycopg and PostgreSQL "+SCHEMA["server"]+"."],["Passenger interface","Locally served JavaScript, system fonts, SVG map and CSS. Chrome "+TEST["chrome"]+" exercised the pages."],["Project outcome","The run includes bookings in three trip modes, real row evidence, refunds and a refused schedule."],["Ownership","All: design and 01. A: 02–05 and 08–09. B: 06–07, 10–11 and 13–15. C: 12, 16–19, app, architecture and testing."]],[.26,.74])
    b.pagehead("System architecture","Browser to database");architecture(b)
    b.heading("What commits");b.text("Each itinerary has a shared checkout key and one booking reference per leg. The first leg’s reference identifies the trip. Each leg receives its own settled payment row; the whole trip commits or rolls back together.")
    b.heading("What can be replayed");b.text("The server locks the passenger and checkout key before checking the journal. A duplicate request with the same payload returns its saved result. A different payload with the same key is rejected. The browser also blocks duplicate submissions.")
    sample(b,"journeys.py","pg_advisory_xact_lock");b.text("The lock prevents two simultaneous retries from both passing the receipt lookup.","Body",10)
    b.heading("Offline boundary");b.text("The local server supplies fonts through the Windows system stack, the route artwork, map and price data. Browser tests blocked external requests and checked all essential journeys using loopback HTTP.")
    schema_pages(b)
    for ix in range(0,len(PURPOSE),9):
        names=list(PURPOSE)[ix:ix+9];b.pagehead("PostgreSQL catalogue","Table reference "+str(ix//9+1))
        rows=[]
        for name in names:
            t=SCHEMA["tables"][name]
            rows.append([name,PURPOSE[name],", ".join(t["pk"]) or "None declared","; ".join(",".join(f["columns"])+" → "+f["target"]+"."+','.join(f["references"]) for f in t["fk"]) or "None"])
        b.table(["Table","Purpose","Primary key","Foreign keys"],rows,[.19,.34,.17,.30],9.1)
        b.heading("Column inventory")
        for name in names:b.text(name+"   "+", ".join(SCHEMA["tables"][name]["columns"]),"Body",9,MUTED,4)
    b.pagehead("Database design","Normalization and transaction integrity")
    b.table(["Design choice","Reason in this application"],[["Separate master data","Airport code determines the airport name and coordinates. Aircraft ID determines model and configured seat rows. A flight references each master record."],["Resolve many-to-many links","duty links flights to crew. seat carries a label per booking and flight; a partial unique index excludes duplicate active assignments."],["Historical facts","The accepted base fare, baggage charge and discount remain on booking. Generated total preserves the invoice even when a future flight fare changes."],["Structured exceptions","Amenities use arrays. Aircraft metadata uses JSONB. Evidence stores old/new JSON documents so later writes cannot alter earlier explanations."],["Durability and isolation","PostgreSQL commits business changes and successful evidence together. Ordered flight locks serialize conflicting seat reservations; distinct references are still guarded by the active-seat index."],["Failure recovery","The inner savepoint rolls back all legs. An outer transaction records the decline. A real advisory-lock deadlock test observed one 40P01 victim and one commit."]],[.29,.71])
    sample(b,"sql/01_schema.sql","one_active_seat");b.text("Only rows whose active flag is true compete for this unique key. Cancelling a booking frees the seat.","Body",10)
    b.pagehead("Verified transaction trace","One booking across two pages")
    b.text("Booking reference   "+TRACE["reference"],"Bold",11,TEAL);pair(b,("booking","Result in Flights"),("payment-rows","Stored payment in Database Workflow"))
    paid,refunded=amounts();booking=TRACE["booking"];payment=TRACE["payment"];can=TRACE["cancel"]
    b.table(["Action","ID","Actual result"],[["Booking",booking["id"],"Inserted the reservation and active seat."],["Payment",payment["id"],"Inserted ₹"+str(paid)+" and a notification."],["Cancellation",can["id"],"Released the seat, marked the booking Cancelled and issued ₹"+str(refunded)+"."],["Independent decline",TRACE["decline"]["id"],"Rolled back. Every captured before value matched its after value."]],[.20,.40,.40],9.7)
    b.text("The full request and row images for these exact action IDs are preserved in docs/outputs/showcase.json for the installed database and docs/outputs/live-browser.json for the isolated validation run. Their keys were compared with the business tables by the integration suite on its own test reference.","Body",10,MUTED)
    features=[]
    for line in (D/"FEATURES.md").read_text(encoding="utf8").splitlines():
        if line.startswith("| ") and not line.startswith("| Feature"):
            features.append([c.strip() for c in line.strip("|").split("|")])
    for ix in range(0,len(features),3):
        b.pagehead("Feature walkthrough",["Search and discovery","Fares and comparison","Seats and fare review","Payment and retry","Bookings and workflow","Modules and accounts","Scheduling and permissions","Revenue reports"][ix//3],"The first column of each title identifies a read, a write or a browser/session operation.")
        for click,code,sql,rows,ui in features[ix:ix+3]:
            b.heading(click);b.table(["Step","Implementation"],[["File and function",code],["SQL or browser logic",sql],["Rows changed",rows],["What the user sees",ui]],[.25,.75],9.9)
        pics={0:("explore","Bookable destinations and prices from the selected airport.",(630,150,1485,780)),3:("calendar","Only dates with eligible available seats carry a fare.",(70,230,1500,820)),6:("seats","A selected seat shown with its row and aisle.",None),9:("decline-rows","Rows after rollback match the before values.",None),12:("trip-card","An owned itinerary with traveller, seats and status.",None),18:("conflict","Staff receive a reason for a rejected slot.",(15,20,560,155))}
        if ix in pics and b.y>185:
            pic,cap,crop=pics[ix];b.photo(pic,cap,min(156,b.y-82),crop)
        if ix==21:
            b.heading("How revenue is calculated")
            b.text("The revenue view starts from flight and uses left joins to retain departures with zero payments. It totals the settled payment amounts and subtracts refunds.")
            paid,refund=amounts()
            b.table(["Documented reference","Rupees"],[["Simulated payment",str(paid)],["Simulated refund",str(refund)],["Net contribution after cancellation",str(paid-refund)]],[.72,.28])
            b.text("The admin test opened Net revenue by flight after the passenger cancellation and staff conflict tests. The view reads settled business rows. It does not count rollback audit entries.","Body",10,MUTED)
    b.pagehead("Passenger workspace","My bookings and invoice")
    b.photo("round-booking","One compact trip with outbound and return legs.",190)
    b.photo("invoice","Printable fare, payment and ticket validity for the documented reference.",210)
    b.text("The owner query joins invoice to flight, retrieves assigned seats, and groups legs by the reference saved in action_log. Upcoming, completed and cancelled filters use the stored schedule and booking status. Each invoice can export per-leg JSON and XML tickets.","Body",10)
    b.pagehead("Workflow and code","Where the rules run")
    snippets=[("journeys.py","with db.transaction():","The inner unit holds every leg and settlement. On error, its writes disappear together."),("sql/06_procedures.sql","FOR UPDATE","The booking procedure locks the selected departure before validating its seats."),("sql/07_invoices.sql","RAISE EXCEPTION","Declining a simulation raises a database exception."),("sql/16_triggers.sql","to_jsonb(NEW)","The trigger copies the new row and removes its passenger-account key."),("app.py","WHERE id=%s AND actor=%s","The workflow fetch requires both an action ID and the signed-in actor."),("sql/01_schema.sql","crew_time EXCLUDE","A crew member cannot have overlapping half-open time intervals."),("sql/16_triggers.sql","reschedule AFTER UPDATE","Updating a departure refreshes crew assignments and rechecks their intervals.")]
    for f,key,why in snippets:sample(b,f,key);b.text(why,"Body",10.6,TEXT,13)
    b.pagehead("SQL coursework","Faculty tasks and ownership");course(b)
    for ix in range(0,19,2):
        b.pagehead("Module notes and viva","Modules "+" / ".join(f"{j+1:02d}" for j in range(ix,min(ix+2,19))))
        for j in range(ix,min(ix+2,19)):
            n=notes[j];b.heading(f"{j+1:02d}  "+n["title"]);b.text(n["file"]+"  ·  Owner "+n["owner"],"Bold",9,GOLD);b.text(n["purpose"]+" "+n["mechanism"],"Body",10)
            b.table(["Viva question","Answer"],[(q+"?",a) for q,a in n["qa"]],[.42,.58],9.4)
            b.text("Verified SQL output: docs/outputs/modules/"+Path(n["file"]).stem+".txt"+("  ·  External BaseX execution pending." if j==13 else ""),"Body",8.5,MUTED,13)
    b.pagehead("Measured execution","Latency, partitions and federation")
    b.table(["Metric · milliseconds","Run 1","Run 2","Run 3","Run 4","Run 5","Median"],[[n,*v,int(median(v))] for n,v in [("Home",TEST["load_ms"]),("Search",TEST["search_ms"])]],[.22,.13,.13,.13,.13,.13,.13],9)
    b.text("Five Chrome automation runs measured navigation through the first available destination price and the search click through the first selectable result. The numbers include local HTTP, SQL, rendering and automation waits.")
    m=MOD["18"];b.table(["SQL benchmark","Measured result"],[["Input","240,000 generated rows in the separate airline_bench schema. Range partition by date, then four hash partitions by route."],["Serial aggregate",m["execution_ms"][0]+" ms"],["Parallel-permitted aggregate",m["execution_ms"][1]+" ms; workers launched: "+", ".join(m["workers_launched"])+"."],["Interpretation","Worker startup and coordination can dominate this laptop-sized scan. Report the measured times without claiming a general speedup."],["FDW","The local airport join returned Bengaluru and Mysuru from a separate regional test database through postgres_fdw."]],[.35,.65])
    b.pagehead("Security and verification","Tests performed on Windows")
    tests=json.loads((D/"outputs/access.json").read_text())["passed"]
    b.table(["Area","Observed result"],[["Browser journey","; ".join(TEST["checks"][:4])],["Transactions","Atomic commit, decline rollback, single refund, last-seat competition and rescheduling conflicts passed."],["Replay","Two concurrent identical requests returned one payment and the same IDs; a changed payload was refused."],["Identity"," ".join(tests[:2])],["Access control"," ".join(tests[2:4])],["Input and rendering","Fixed SQL identifiers, bound data parameters, escaped HTML text, same-origin CSP and owner-scoped reads. See tests/access.py and browser output."],["XML","An exported ticket with the live booking reference passed its DTD, XSD and XPath checks."],["Keyboard and display","Keyboard skip link and seat selection passed. Both pages fit 606 CSS pixels at a browser device scale factor of 1.25."]],[.26,.74],9.8)
    b.text("The security checks cover the listed local application paths. tests/trip_states.cjs also registered a passenger in Chrome and verified that angle brackets rendered as text.","Body",9,MUTED)
    b.pagehead("Repository guide","Project directories and entry points")
    b.table(["Path","Purpose"],[["Start_Airline.bat / launcher.py","Windows double-click, live readiness, reuse and two browser requests."],["app.py","Flask routes, sessions, authorization, validation, inventory and ticket downloads."],["database.py / journeys.py / inventory.py","Connections, saved action evidence, cancellation and scheduling; atomic trip checkout and retry receipts; common availability and fare reads."],["setup.py / requirements.txt","Explicit database provisioning and tested Windows package versions."],["catalog.py / sql/","Read-only module index and fixed explanations. Numbered scripts and supporting XML, XQuery, schedule dates, guards and region fixture."],["static/index.html / lib.js / main.js","Page shell, shared UI/request helpers, account forms and navigation."],["static/booking.js / trips.js / ops.js / workflow.js","Search and checkout, passenger trips, staff/admin desks and automatic evidence."],["static/*.css and *.svg","Responsive layout, local brand, navigation icons, landscape and route presentation."],["docs/notes / docs/outputs / screenshots","19 module notes, real test results and browser captures."],["docs/ / README.md","Guides, verified schema, progress, project entry and demonstration sequence."],["tests/ / tools/","Live browser and DB tests, standalone lab, schema reflection, documentation, packaging and extraction checks."],["offline-wheels/","Eleven pinned Windows CPython 3.12 x64 dependency wheels for installation without network access."],[".local / .venv / tmp","Private settings, installed dependencies and generated test workspaces. Excluded from the ZIP."]],[.36,.64],9.2)
    b.pagehead("Verification utilities","What the supporting files do")
    b.table(["Main files","Purpose"],[["tests/lab.py, provision_lab.py","Start a private cluster and run normal setup with its local test credentials."],["tests/integration.py, retries.py","Execute reservation, refund, overlap, concurrent-seat and idempotency assertions on test databases."],["tests/browser.cjs, access.py, trip_states.py/.cjs, showcase.cjs, review.cjs","Drive Chrome, test booking categories and role boundaries, and capture one reviewable refunded reference."],["tests/launcher_checks.py, launcher_windows.py, extracted_smoke.py, xml_fixture.py","Test launcher decisions, an extracted app and XML validation rules."],["tools/locking_lab.py, tests/modules.py","Produce a real deadlock outcome and execute all 19 SQL modules, including plans and an FDW join."],["tools/xml_lab.py, schema_catalog.py","Validate an exported ticket; inspect the actual database keys and inheritance."],["tools/manuals.py, check_pdfs.py, package.py, verify_package.py","Rebuild documentation, create the allowlisted ZIP and test a clean extraction."],["docs/FEATURES.md, SQL_GUIDE.md, STARTUP.md, PROGRESS.md","Detailed traces, faculty mapping, operating instructions and status."],["sql/service_dates.sql, flight_guard.sql, region_fixture.sql","Add future services, protect sold routes and supply the remote region table."],["sql/ticket.dtd, ticket.xsd, tickets.xq","Document structure, typed validation and an external route query."]],[.42,.58],9.8)
    b.pagehead("Windows handoff","Installation and live presentation")
    b.table(["Action","Steps"],[["First setup","Extract into a new folder. Create .venv with native Windows Python. Install packages with .venv/Scripts/python.exe -m pip install -r requirements.txt."],["Offline install","Use the same native interpreter and matching Windows wheels. Add --no-index --find-links offline-wheels to the pip command. Then run .venv/Scripts/python.exe setup.py."],["Start and stop","Double-click Start_Airline.bat. It verifies the database before opening both pages. Ctrl+C in the original console stops the server."],["Role accounts","Enter the locally generated values from .local/demo-logins.txt. Registered passengers have no workflow entitlement by default."],["Troubleshooting","On driver errors, run pip check in .venv. For refusal, check the PostgreSQL service. If an older process owns 5054, the launcher checks 5055 and 5056 and shows its actual URL. Refresh expired schedules explicitly through setup."],["Present","Use the seven-page speaking guide. Trace a new trip or open a recorded action ID while signed in as its owner."]],[.25,.75])
    b.heading("Limits and future enhancements")
    b.text("This submission targets one laptop and one local Flask server. All settlements and refunds are simulated. The timetable covers seeded domestic services; it has no external inventory feed. External XQuery needs BaseX, and an Oracle-specific requirement needs faculty approval. Browser scale was emulated; physical Windows display scaling was not independently measured.")
    b.text("Possible extensions include individual companion passenger profiles, staffed disruption handling and a deployment review before supporting networked clients.","Body",10,MUTED)
    b.save()
if __name__=="__main__":
    presentation();report();schema=Book("AIRLINE_Schema.pdf","Verified schema");schema_pages(schema);schema.save()
