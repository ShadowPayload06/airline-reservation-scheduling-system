-- Faculty Task 2. Compare departures to the fleet median and to their own route average.
SELECT number,fare FROM flight WHERE fare<(SELECT percentile_cont(.5) WITHIN GROUP(ORDER BY fare) FROM flight);
SELECT f.number,f.fare FROM flight f WHERE fare>=(SELECT avg(x.fare) FROM flight x WHERE (x.origin,x.destination)=(f.origin,f.destination));
