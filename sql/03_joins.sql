-- Faculty Task 3. A left join keeps empty flights in the manifest.
SELECT f.number,a.model,count(s.label) AS occupied FROM flight f JOIN aircraft a ON a.id=f.plane
 LEFT JOIN seat s ON s.flight_id=f.id AND s.active GROUP BY f.id,a.model ORDER BY f.id;
SELECT origin FROM flight UNION SELECT destination FROM flight;
SELECT origin FROM flight INTERSECT SELECT destination FROM flight;
SELECT code FROM airport EXCEPT SELECT destination FROM flight;
