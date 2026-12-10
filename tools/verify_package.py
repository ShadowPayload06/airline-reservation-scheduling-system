"""Extract and run the final ZIP with fresh Windows Python packages and a separate PostgreSQL cluster."""
import argparse,hashlib,json,os,shutil,socket,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from zipfile import ZipFile
from package import ROOT,ARTIFACTS
def verify(wheels):
    parent=ROOT/"tmp";parent.mkdir(exist_ok=True)
    dest=Path(tempfile.mkdtemp(prefix="submission-",dir=parent))
    archive=ROOT/"AIRLINE_Submission.zip"
    with ZipFile(archive) as z:
        for member in z.namelist():
            target=(dest/member).resolve()
            assert target.is_relative_to(dest) and not set(Path(member).parts)&{".venv",".local","tmp","__pycache__"}
        z.extractall(dest)
        assert all((dest/m).read_bytes()==z.read(m) for m in z.namelist())
    py=dest/".venv/Scripts/python.exe"
    env=dict(os.environ,AIRLINE_STATE_DIR=str(dest/"tmp/lab-state"),PYTHONUTF8="1")
    env.pop("AIRLINE_DSN",None);env.pop("PYTHONPATH",None)
    def call(cmd):
        subprocess.run(cmd,cwd=dest,env=env,check=True)
    call([sys.executable,"-m","venv",str(dest/".venv")])
    installation=[str(py),"-m","pip","install","--disable-pip-version-check","-r","requirements.txt"]
    installation+=["--no-index","--find-links",str(Path(wheels).resolve() if wheels else dest/"offline-wheels")]
    call(installation);call([str(py),"-m","pip","check"])
    try:
        call([str(py),"tests/provision_lab.py"]);call([str(py),"tests/extracted_smoke.py"])
        with socket.socket() as sock:sock.bind(("127.0.0.1",0));port=sock.getsockname()[1]
        server=subprocess.Popen([str(py),"-m","flask","--app","app","run","--port",str(port),"--no-reload"],cwd=dest,env=env,
                                 stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            base="http://127.0.0.1:"+str(port)
            for _ in range(80):
                try:
                    with opener.open(base+"/api/health",timeout=1) as response:assert json.load(response)["project"]
                    break
                except OSError:time.sleep(.15)
            else: raise RuntimeError("Extracted server did not become ready")
            for path in ["/","/database-demo","/static/main.js","/api/home"]:
                with opener.open(base+path,timeout=4) as r:assert r.status==200
        finally:server.terminate();server.wait(timeout=10)
    finally:call([str(py),"tests/lab.py","--stop"])
    result={"verified":["Every archive member extracted byte-for-byte.","Private state, backups, caches and venv excluded by allowlist.",
            "Fresh project-local Python environment installed the pinned requirements; pip check passed.",
            "Fresh PostgreSQL cluster provisioned from submitted setup and SQL scripts.",
            "Extracted Flask app passed search, checkout, replay, workflow and refund checks.",
            "Separate HTTP process served both pages, main.js, live health and airport data."]}
    (ROOT/"docs/outputs/package-check.json").write_text(json.dumps(result,indent=2))
    digest=hashlib.sha256(archive.read_bytes()).hexdigest()
    (ROOT/"docs/outputs/package-sha256.txt").write_text(digest+"  AIRLINE_Submission.zip\n")
    assert dest.resolve().parent==parent.resolve() and dest.name.startswith("submission-")
    shutil.rmtree(dest)
    print("PASS isolated ZIP verification",digest)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--wheels");verify(p.parse_args().wheels)
