"""Build a submission using a positive file inventory. Keep runtime state and old evidence out."""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import hashlib
ROOT=Path(__file__).resolve().parents[1]
ARTIFACTS=("AIRLINE_Presentation.pdf","AIRLINE_Project_Report.pdf","AIRLINE_Schema.pdf")
OUTPUTS=("live-browser.json","access.json","live-integration.json","retries.json","schema.json","ticket.xml","ticket.json",
         "xml-validation.txt","launcher-final.txt","pdf-check.json","package-check.json","preservation.txt","showcase.json","showcase-ticket.xml","showcase-ticket.json","bookings-ui.json","review.json")
def members():
    files=[*ROOT.glob("*.py"),ROOT/"requirements.txt",ROOT/"Start_Airline.bat",ROOT/"README.md"]
    for folder,patterns in {"offline-wheels":["*.whl"],"sql":["*.sql","*.xsd","*.dtd","*.xq"],"static":["*.js","*.html","*.css","wing.svg","landscape.svg","icons.svg"],
         "tests":["*.py","*.cjs"],"tools":["*.py"],"docs":["*.md",*ARTIFACTS],"docs/notes":["*.md"],
         "docs/outputs":list(OUTPUTS),"docs/outputs/modules":["*.txt","index.json"],"screenshots":["live-*.png"]}.items():
        for pattern in patterns: files.extend((ROOT/folder).glob(pattern))
    return sorted(set(files))
def build():
    final=ROOT/"AIRLINE_Submission.zip"
    temp=final.with_suffix(".zip.tmp")
    with ZipFile(temp,"w",ZIP_DEFLATED,compresslevel=8) as z:
        for f in members():
            name=f.relative_to(ROOT).as_posix()
            if f.suffix.lower()==".pdf":
                name="docs/"+next(n for n in ARTIFACTS if n.lower()==f.name.lower())
            z.write(f,name)
    with ZipFile(temp) as z:
        assert z.testzip() is None
        assert not any(any(x.startswith('.') or x in ('tmp','__pycache__') for x in Path(name).parts) for name in z.namelist())
        for pdf in ARTIFACTS:assert "docs/"+pdf in z.namelist()
    temp.replace(final)
    print(final.name,final.stat().st_size,"bytes",hashlib.sha256(final.read_bytes()).hexdigest())
if __name__=="__main__":build()
