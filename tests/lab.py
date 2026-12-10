"""Create a private, disposable-by-owner Windows PostgreSQL test installation."""
import json
import os
import secrets
import socket
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "tmp" / "pg-lab"
BIN = Path(os.environ.get("AIRLINE_PG_BIN", "C:/Program Files/PostgreSQL/19/bin"))

def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]

def run(*args):
    subprocess.run([str(BIN / (args[0]+".exe")), *map(str,args[1:])], check=True)

def start():
    LAB.mkdir(parents=True,exist_ok=True)
    descriptor=LAB/"private.json"
    if not descriptor.exists():
        descriptor.write_text(json.dumps(dict(port=free_port(),password=secrets.token_urlsafe(36))))
    opts=json.loads(descriptor.read_text())
    data=LAB/"data"
    if not (data/"PG_VERSION").exists():
        pw=LAB/"bootstrap.pw"
        pw.write_text(opts["password"]+"\n",encoding="ascii")
        try:
            run("initdb","-D",data,"-U","postgres","-A","scram-sha-256","--encoding=UTF8","--locale=C","--pwfile",pw)
        finally:
            pw.unlink(missing_ok=True)
    if subprocess.run([str(BIN/"pg_ctl.exe"),"status","-D",str(data)],capture_output=True).returncode:
        import time
        with (LAB/"postgres.log").open("ab") as log:
            server=subprocess.Popen([str(BIN/"postgres.exe"),"-D",str(data),"-h","127.0.0.1","-p",str(opts["port"])],stdout=log,stderr=log,stdin=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW)
        for _ in range(100):
            if server.poll() is not None: raise RuntimeError("Lab server failed. Inspect its private postgres.log.")
            if subprocess.run([str(BIN/"pg_isready.exe"),"-h","127.0.0.1","-p",str(opts["port"])],capture_output=True).returncode==0: break
            time.sleep(.1)
        else: raise RuntimeError("Lab database did not become ready.")
    return dict(host="127.0.0.1",port=opts["port"],password=opts["password"],user="postgres")

if __name__=="__main__":
    if "--stop" in sys.argv:
        run("pg_ctl","stop","-D",LAB/"data","-m","fast","-w")
    else:
        start()
