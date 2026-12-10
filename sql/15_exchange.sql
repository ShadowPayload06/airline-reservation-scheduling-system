-- Faculty Task 12. Compare an XML document with a JSON object of the same ticket.
CREATE OR REPLACE VIEW ticket_json AS SELECT b.ref,b.account_id,
 jsonb_build_object('reference',b.ref,'flight',f.number,'origin',f.origin,'destination',f.destination,'total',b.total) AS document
 FROM booking b JOIN flight f ON f.id=b.flight_id;
SELECT j.ref,j.document->>'origin' AS json_origin,(xpath('/ticket/origin/text()',x.document))[1] AS xml_origin
 FROM ticket_json j JOIN ticket_xml x USING(ref);
-- Import into a transaction-local relation. Keep live reservations isolated.
DO $$ DECLARE j jsonb; x xml; BEGIN
 SELECT document INTO j FROM ticket_json LIMIT 1;
 SELECT document INTO x FROM ticket_xml LIMIT 1;
 CREATE TEMP TABLE IF NOT EXISTS ticket_import(format text,origin text) ON COMMIT DROP;
 INSERT INTO ticket_import SELECT 'json',j->>'origin' WHERE j IS NOT NULL;
 INSERT INTO ticket_import SELECT 'xml',v.origin FROM XMLTABLE('/ticket' PASSING x COLUMNS origin text PATH 'origin') v;
END $$;
