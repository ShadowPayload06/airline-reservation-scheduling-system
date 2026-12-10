"""Open both AIRLINE pages on one healthy loopback server running the current backend."""
from pathlib import Path
import hashlib
import json
import socket
import sys
import time
import webbrowser
from urllib.request import build_opener,ProxyHandler
from threading import Thread

ROOT=Path(__file__).resolve().parent
fingerprint=hashlib.sha256(str(ROOT).lower().encode())
for source in ("app.py","database.py","inventory.py","journeys.py","catalog.py"):
    fingerprint.update((ROOT/source).read_bytes())
APP_ID="airline-"+fingerprint.hexdigest()[:16]
BASE="http://127.0.0.1:5054"
PORTS=(5054,5055,5056)
LOCAL_HTTP=build_opener(ProxyHandler({}))

def ready(base=None):
    try:
        with LOCAL_HTTP.open((base or BASE)+"/api/health",timeout=2) as response:
            return json.load(response).get("project")==APP_ID
    except (OSError,ValueError):
        return False

def listening(port):
    with socket.socket() as probe:
        probe.settimeout(.25)
        return probe.connect_ex(("127.0.0.1",port))==0

def running_base():
    for port in PORTS:
        url=f"http://127.0.0.1:{port}"
        if listening(port) and ready(url):
            return url
    return None

def tabs(base):
    for page in ["/","/database-demo"]:
        if not webbrowser.open_new_tab(base+page):
            raise RuntimeError("Default browser did not accept "+base+page)

def main():
    base=BASE if ready() else running_base()
    if base:
        tabs(base)
        print("Reopened both pages on "+base,flush=True)
        return
    from app import app
    from database import connect
    from werkzeug.serving import make_server
    with connect() as db:
        db.execute("SELECT id FROM flight LIMIT 1")
    for port in PORTS:
        base=f"http://127.0.0.1:{port}"
        if listening(port):
            if ready(base):
                tabs(base)
                return
            continue
        try:
            server=make_server("127.0.0.1",port,app,threaded=True)
            break
        except (OSError,SystemExit):
            # A simultaneous launch may have bound this port just after our probe.
            for _ in range(12):
                if ready(base):
                    tabs(base)
                    return
                time.sleep(.2)
    else:
        raise RuntimeError("Ports 5054 through 5056 are occupied. Close the old AIRLINE console or conflicting service and retry.")
    worker=Thread(target=server.serve_forever,daemon=True)
    worker.start()
    try:
        for _ in range(40):
            if ready(base):
                tabs(base)
                print("AIRLINE is ready at "+base+". Leave this window open. Press Ctrl+C here to stop.",flush=True)
                while worker.is_alive():worker.join(1)
                return
            time.sleep(.25)
        raise RuntimeError("The server did not pass its PostgreSQL readiness check.")
    except KeyboardInterrupt:
        print("Stopping AIRLINE.")
    finally:
        server.shutdown()
        server.server_close()
if __name__=="__main__":
    try:
        main()
    except Exception as exc:
        print(type(exc).__name__+":",exc)
        if isinstance(exc,ModuleNotFoundError) and exc.name in {"psycopg","flask"}:
            print("Install the local wheels: .venv\\Scripts\\python.exe -m pip install --no-index --find-links offline-wheels -r requirements.txt")
        print("Check the PostgreSQL service and local settings. See docs/STARTUP.md.")
        sys.exit(1)
