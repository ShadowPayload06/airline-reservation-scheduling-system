"""Use one inventory calculation for results, the fare calendar and the Explore map."""
from database import read
def offers(origin,destination,day,cabin,travellers,sort="departure"):
    filters=["f.departure>now()", "to_jsonb(f)->>'cancelled_at' IS NULL"]
    args=[cabin,cabin,cabin,travellers]
    for column,val in [("origin",origin),("destination",destination)]:
        if val:
            filters.append("f."+column+"=%s")
            args.append(val)
    if day:
        filters.append("f.departure >= %s::date AND f.departure < %s::date+1")
        args.extend([day,day])
    query="""WITH offers AS (SELECT f.*,a.model,f.departure::date AS day,
         (CASE WHEN %s='Business' THEN 2 ELSE a.seat_rows-2 END)*4 -
         (SELECT count(*) FROM seat s WHERE s.flight_id=f.id AND s.active
          AND (left(s.label,-1)::int<=2)=(%s='Business')) AS available,
         (extract(epoch FROM arrival-departure)/60)::int AS minutes,
         (SELECT total FROM quote_fare(f.fare,%s,%s::int,0)) AS total
         FROM flight f JOIN aircraft a ON a.id=f.plane WHERE """+" AND ".join(filters)+""")
         SELECT * FROM offers WHERE available>=%s ORDER BY """
    return read(query+{"fare":"total","departure":"departure","duration":"minutes"}[sort]+",id",(*args,travellers))
