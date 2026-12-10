-- Faculty Task 11. Export a typed XML value and extract a route with XPath.
CREATE OR REPLACE VIEW ticket_xml AS SELECT b.ref,b.account_id,
 xmlelement(name ticket,xmlattributes(b.ref AS reference),xmlelement(name flight,f.number),
 xmlelement(name origin,f.origin),xmlelement(name destination,f.destination),xmlelement(name total,b.total)) AS document
 FROM booking b JOIN flight f ON f.id=b.flight_id;
SELECT ref,xpath('/ticket/origin/text()',document) FROM ticket_xml;
-- DTD/XSD validation and XQuery are external. See tools/xml_lab.py and sql/tickets.xq.
