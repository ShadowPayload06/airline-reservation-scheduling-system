"""Open every PDF, render every page and assemble sheets for visual inspection."""
import json,os,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
import pdfplumber
from pypdf import PdfReader
ROOT=Path(__file__).resolve().parents[1];out=ROOT/"tmp/pdf-review";out.mkdir(parents=True,exist_ok=True)
bundled=Path(os.environ["USERPROFILE"])/".cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe"
renderer=os.environ.get("PDFTOPPM") or (str(bundled) if bundled.is_file() else "pdftoppm")
summary={};reference=json.loads((ROOT/"docs/outputs/showcase.json").read_text())["reference"]
for i,name in enumerate(["AIRLINE_Presentation","AIRLINE_Project_Report","AIRLINE_Schema"]):
    doc=ROOT/"docs"/(name+".pdf");prefix=out/f"book{i}"
    subprocess.run([renderer,"-r","85","-png",str(doc),str(prefix)],check=True)
    pages=sorted(out.glob(prefix.name+"-*.png"))
    reader=PdfReader(doc);assert len(pages)==len(reader.pages)
    if i==0:assert 6<=len(pages)<=8
    if i<2:assert reference in "".join(p.extract_text() for p in reader.pages)
    with pdfplumber.open(doc) as pdf:
        outside=[n for n,p in enumerate(pdf.pages,1) if any(c['x0']<0 or c['x1']>p.width+.1 or c['top']<0 or c['bottom']>p.height+.1 for c in p.chars)]
    assert not outside,(name,outside)
    for offset in range(0,len(pages),8):
        sheet=Image.new("RGB",(4*270,2*399),"#d4dcdf");draw=ImageDraw.Draw(sheet)
        for j,f in enumerate(pages[offset:offset+8]):
            with Image.open(f) as img:
                img.thumbnail((258,367));x=j%4*270+6;y=j//4*399+4;sheet.paste(img,(x,y));draw.text((x+6,y+370),f"{name}   {offset+j+1}",fill="#102f3a")
        sheet.save(out/f"sheet-{i}-{offset:02d}.jpg")
    summary[doc.name]={"pages":len(pages),"pages_rendered":len(pages),"glyphs_outside_page":0}
(ROOT/"docs/outputs/pdf-check.json").write_text(json.dumps(summary,indent=2));print(summary)
