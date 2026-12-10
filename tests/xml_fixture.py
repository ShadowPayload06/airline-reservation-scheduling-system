"""Offline validation of the same document structure emitted by ticket_xml."""
from pathlib import Path
from lxml import etree
root=Path(__file__).resolve().parents[1]
ticket=etree.fromstring(b'<ticket reference="fixture"><flight>AL 201</flight><origin>BLR</origin><destination>DEL</destination><total>4850</total></ticket>')
schema=etree.XMLSchema(etree.parse(str(root/"sql/ticket.xsd")))
dtd=etree.DTD(str(root/"sql/ticket.dtd"))
dtd.assertValid(ticket)
schema.assertValid(ticket)
assert ticket.xpath('string(/ticket/origin)')=='BLR'
ticket.find('total').text='-1'
assert not schema.validate(ticket)
print('PASS fixture ticket validates against project DTD and XSD; XPath returns BLR.')
print('PASS XSD rejects a negative fare. PostgreSQL export and external XQuery remain untested.')
