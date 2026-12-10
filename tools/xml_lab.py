"""Usage: python tools/xml_lab.py exported.xml [--basex]. Requires lxml for validation."""
import sys
import subprocess
from pathlib import Path
from lxml import etree
sql = Path(__file__).resolve().parents[1]/"sql"
doc = etree.parse(sys.argv[1],etree.XMLParser(resolve_entities=False,no_network=True,load_dtd=False))
etree.DTD(str(sql/"ticket.dtd")).assertValid(doc)
etree.XMLSchema(etree.parse(str(sql/"ticket.xsd"))).assertValid(doc)
print("DTD and XSD valid.",doc.xpath("string(/ticket/origin)"))
if "--basex" in sys.argv:
    subprocess.run(["basex","-i",sys.argv[1],str(sql/"tickets.xq")],check=True)
