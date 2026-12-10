"""Run all SQL modules on the local test cluster. Dump only non-secret coursework results."""
import json,os,re,sys,subprocess
from pathlib import Path
import psycopg
from lab import start,BIN,ROOT

def main():
    owner=start()
    regional="airline_region_test"
    with psycopg.connect(**owner,dbname="postgres",autocommit=True) as db:
        if not db.execute("SELECT 1 FROM pg_database WHERE datname=%s",(regional,)).fetchone():
            db.execute("CREATE DATABASE airline_region_test")
    with psycopg.connect(**owner,dbname=regional) as db:
        db.execute((ROOT/"sql/region_fixture.sql").read_text(encoding="utf8"))
    output=ROOT/"docs/outputs/modules"
    output.mkdir(parents=True,exist_ok=True)
    result={}
    env=dict(os.environ,PGPASSWORD=owner['password'],PGCLIENTENCODING="UTF8",AIRLINE_FDW_PASS=owner['password'])
    for n in range(1,20):
        f=next((ROOT/"sql").glob(f"{n:02d}_*.sql"))
        src=f.read_text(encoding="utf8")
        if n==19:
            src="\\set region_host 127.0.0.1\n\\set region_port "+str(owner["port"])+"\n\\set region_db "+regional+"\n\\set region_user postgres\n\\getenv region_password AIRLINE_FDW_PASS\n"+src
        arg=[str(BIN/"psql.exe"),"-X","-q","-v","ON_ERROR_STOP=1","-h","127.0.0.1","-p",str(owner["port"]),"-U","postgres","-d","airline_course_project","-P","pager=off"]
        run=subprocess.run(arg,input=src,encoding="utf8",capture_output=True,env=env)
        # Output files contain query results; credentials are passed only in the child environment.
        content=run.stdout.replace(owner["password"],"[redacted]")
        if run.returncode: raise RuntimeError(f.name+" "+run.stderr.replace(owner["password"],"[redacted]"))
        (output/(f.stem+".txt")).write_text(content or "SQL completed successfully. No result set.\n",encoding="utf8")
        result[str(n)]={"file":f.name,"status":"passed"}
        if n==18:
            result[str(n)]["execution_ms"]=re.findall(r"Execution Time: ([\d.]+) ms",content)
            result[str(n)]["workers_launched"]=re.findall(r"Workers Launched: (\d+)",content)
        if n==19:
            assert "Bengaluru" in content and "Mysuru" in content
        print("PASS",f.name,flush=True)
    (output/"index.json").write_text(json.dumps(result,indent=2))
if __name__=="__main__": main()
