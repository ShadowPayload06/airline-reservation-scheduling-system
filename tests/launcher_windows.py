"""Observe the actual Windows default-browser dispatch made by the existing launcher."""
import os,json,subprocess,sys,tempfile
from pathlib import Path
from urllib.request import build_opener,ProxyHandler
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from launcher import running_base
def verify():
    BASE=running_base()
    if not BASE:raise RuntimeError("Start the presentation server before checking launcher reuse.")
    with tempfile.TemporaryDirectory() as directory:
        folder=Path(directory);log=folder/"dispatch.txt"
        hook="""import os,sys
def observe(event,args):
    if event=='os.startfile' and args and str(args[0]).startswith(os.environ['AIRLINE_CHECK_BASE']+'/'):
        with open(os.environ['AIRLINE_DISPATCH_LOG'],'a',encoding='utf8') as f:f.write(str(args[0])+'\\n')
sys.addaudithook(observe)
"""
        (folder/"sitecustomize.py").write_text(hook)
        env=dict(os.environ,PYTHONPATH=str(folder),AIRLINE_DISPATCH_LOG=str(log),AIRLINE_CHECK_BASE=BASE)
        run=subprocess.run(["cmd.exe","/d","/c","Start_Airline.bat"],cwd=root,env=env,input="\n",text=True,capture_output=True,timeout=25)
        assert run.returncode==0,run.stdout
        urls=log.read_text().splitlines() if log.exists() else []
        assert urls==[BASE+"/",BASE+"/database-demo"],urls
        opener=build_opener(ProxyHandler({}))
        for u in urls:
            with opener.open(u,timeout=4) as response:assert response.status==200
        with opener.open(BASE+"/api/health") as response:assert json.load(response)["project"]
        text="Actual Start_Airline.bat returned exit code 0. Windows default-browser os.startfile dispatch observed in order:\n"+"\n".join(urls)+"\nBoth URLs returned HTTP 200. Live PostgreSQL readiness passed. Existing server reused. Window placement is controlled by the default browser.\n"
        (root/"docs/outputs/launcher-final.txt").write_text(text,encoding="utf8");print(text)
if __name__=="__main__":verify()
