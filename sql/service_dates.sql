-- Add presentation departures using free planes and crew. Existing records are never updated.
DO $$
DECLARE anchor date; r record; dep timestamptz; arr timestamptz; p int; c int; f int;
BEGIN
 SELECT min(departure::date) INTO anchor FROM flight WHERE departure>now() AND origin='BLR' AND destination='DEL';
 IF anchor IS NULL THEN RETURN; END IF;
 FOR r IN SELECT * FROM (VALUES
 ('AL 301','BLR','BOM',0,7,95,3650),('AL 303','BLR','MAA',0,8,65,2390),
 ('AL 305','BLR','COK',0,10,70,3150),('AL 307','BLR','DEL',1,8,160,4490),
 ('AL 309','DEL','BLR',2,15,165,4690),('AL 311','DEL','CCU',1,13,125,3790),
 ('AL 313','BOM','BLR',2,11,100,3450),('AL 315','BLR','DEL',3,7,160,4990),
 ('AL 317','BLR','GOI',1,9,80,3290)) AS s(num,orig,dest,offset_days,h,mins,price)
 LOOP
 dep:=(anchor+r.offset_days+r.h*interval '1 hour') AT TIME ZONE 'Asia/Kolkata';
 arr:=dep+r.mins*interval '1 minute';
 IF EXISTS(SELECT FROM flight WHERE number=r.num AND departure=dep) THEN CONTINUE; END IF;
 SELECT id INTO p FROM aircraft a WHERE NOT EXISTS(SELECT FROM flight x WHERE x.plane=a.id AND tstzrange(x.departure,x.arrival,'[)') && tstzrange(dep,arr,'[)')) ORDER BY id LIMIT 1;
 SELECT id INTO c FROM crew WHERE NOT EXISTS(SELECT FROM duty WHERE crew_id=crew.id AND slot && tstzrange(dep,arr,'[)')) ORDER BY id LIMIT 1;
 IF p IS NULL OR c IS NULL THEN CONTINUE; END IF;
 INSERT INTO flight(number,origin,destination,plane,departure,arrival,fare) VALUES(r.num,r.orig,r.dest,p,dep,arr,r.price) RETURNING id INTO f;
 INSERT INTO duty(flight_id,crew_id) VALUES(f,c);
 END LOOP;
END $$;