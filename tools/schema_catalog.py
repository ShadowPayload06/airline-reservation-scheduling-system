"""Reflected structure and FK relationships only. No user rows or connection options."""
from pathlib import Path
import json,sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from database import connect,ROOT
def catalog():
    with connect() as db:
        rows=db.execute("""SELECT c.relname AS name, array_agg(a.attname ORDER BY a.attnum) AS columns
            FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace JOIN pg_attribute a ON a.attrelid=c.oid
            WHERE n.nspname='public' AND c.relkind IN ('r','p') AND a.attnum>0 AND NOT a.attisdropped GROUP BY c.relname ORDER BY c.relname""").fetchall()
        results={r['name']:dict(columns=r['columns'],pk=[],fk=[]) for r in rows}
        keys=db.execute("""SELECT t.relname AS src,c.contype,c.conname,
            array(SELECT attname FROM unnest(c.conkey) WITH ORDINALITY k(num,idx) JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=k.num ORDER BY idx) AS cols,
            EXISTS(SELECT FROM unnest(c.conkey) k JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=k WHERE NOT a.attnotnull) AS optional, r.relname AS target,array(SELECT attname FROM unnest(c.confkey) WITH ORDINALITY k(num,idx) JOIN pg_attribute a ON a.attrelid=r.oid AND a.attnum=k.num ORDER BY idx) AS refs
            FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid LEFT JOIN pg_class r ON r.oid=c.confrelid
            WHERE t.relnamespace='public'::regnamespace AND c.contype IN ('p','f') ORDER BY t.relname,c.conname""").fetchall()
        for k in keys:
            obj=results[k["src"]]
            if k["contype"]=="p":obj["pk"]=k["cols"]
            else:obj["fk"].append(dict(columns=k["cols"],target=k["target"],references=k["refs"],optional=k["optional"]))
        inheritance=db.execute("""SELECT child.relname AS child,parent.relname AS parent FROM pg_inherits i JOIN pg_class child ON child.oid=i.inhrelid JOIN pg_class parent ON parent.oid=i.inhparent WHERE child.relnamespace='public'::regnamespace""").fetchall()
        return dict(server=db.execute("SHOW server_version").fetchone()['server_version'],schema="public",tables=results,inheritance=inheritance)
if __name__=="__main__":
    result=catalog()
    (ROOT/"docs/outputs/schema.json").write_text(json.dumps(result,indent=2))
    print("Read",len(result["tables"]),"tables and",sum(len(v["fk"]) for v in result["tables"].values()),"foreign keys.")
