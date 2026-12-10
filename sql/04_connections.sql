-- Faculty Task 4. Domestic transfers have a 45 minute to 4 hour connection window.
WITH legs AS (SELECT x.id AS first_leg,y.id AS second_leg,x.origin,x.destination AS via,y.destination
 FROM flight x JOIN flight y ON x.destination=y.origin AND x.origin<>y.destination
 AND y.departure BETWEEN x.arrival+interval '45 minutes' AND x.arrival+interval '4 hours') SELECT * FROM legs;
SELECT code FROM airport a WHERE EXISTS(SELECT FROM flight f WHERE f.origin=a.code);
WITH RECURSIVE tree AS (
 SELECT id,callsign,ARRAY[id] AS path FROM crew WHERE supervisor IS NULL
 UNION ALL SELECT c.id,c.callsign,t.path||c.id FROM crew c JOIN tree t ON c.supervisor=t.id WHERE NOT c.id=ANY(t.path))
 SELECT callsign,cardinality(path)-1 AS depth FROM tree ORDER BY path;
