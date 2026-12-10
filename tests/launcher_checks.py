"""Windows control-path tests. Browser calls are recorded; the HTTP probe uses real loopback."""
import json
import sys
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from threading import Thread
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import launcher
class Health(BaseHTTPRequestHandler):
    ident=launcher.APP_ID
    def do_GET(self):
        assert self.path=="/api/health"
        self.send_response(200)
        self.end_headers()
        self.wfile.write(json.dumps({"project":self.ident}).encode())
    def log_message(self,*args): pass
server=ThreadingHTTPServer(("127.0.0.1",0),Health)
thread=Thread(target=server.serve_forever,daemon=True)
thread.start()
try:
    with patch.object(launcher,"BASE",f"http://127.0.0.1:{server.server_port}"),patch.object(launcher.webbrowser,"open_new_tab",return_value=True) as opener:
        launcher.main()
        assert [c.args[0] for c in opener.call_args_list]==[launcher.BASE+"/",launcher.BASE+"/database-demo"]
        Health.ident="different-local-app"
        assert not launcher.ready()
        print("PASS matching health response reuses the server and requests two browser tabs in order.")
        print("PASS a different server identity fails readiness.")
        print("Scope: real Windows loopback, controlled health response, recorded browser opener.")
finally:
    server.shutdown()
    server.server_close()
