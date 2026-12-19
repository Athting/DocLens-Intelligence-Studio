"""Evaluate user-supplied PDFs without copying them into the repository."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))

def run(args):
    cases=json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    if args.env_file:
        for line in args.env_file.read_text(encoding="utf-8-sig").splitlines():
            line=line.strip()
            if line and not line.startswith("#") and "=" in line:
                key,value=line.split("=",1)
                os.environ.setdefault(key.strip(),value.strip().strip("\"'"))
    with tempfile.TemporaryDirectory(prefix="doclens-external-") as tmp:
        temp=Path(tmp)
        os.environ["DOCLENS_DATA"]=str(temp/"data")
        os.environ["DATABASE_URL"]="sqlite:///"+(temp/"eval.db").as_posix()
        os.environ["REDIS_URL"]=""
        from app import config
        if not args.model: config.MODEL_KEY=""
        from app.db import initialize, Session, Document, engine
        from app.ingestion import ingest, folder
        from app.agent import answer
        initialize()
        docs={}
        for index,name in enumerate(dict.fromkeys(c["document"] for c in cases)):
            path=args.pdf_dir/name
            doc_id=f"external-{index}"
            folder(doc_id).mkdir(parents=True)
            (folder(doc_id)/"original.pdf").write_bytes(path.read_bytes())
            with Session() as db:
                db.add(Document(id=doc_id,digest=doc_id,filename=path.name))
                db.commit()
            ingest(doc_id)
            with Session() as db:
                doc=db.get(Document,doc_id)
                if doc.status!="ready": raise RuntimeError(f"Ingestion failed for {name}")
            docs[name]=doc_id
        rows=[]
        for case in cases:
            result=answer(docs[case["document"]],case["question"])
            actual=result.get("answer") or ""
            evidence=result.get("sources",[])
            pages={s["page"] for s in evidence}
            correct=all(t.lower() in actual.lower() for t in case["terms"]) if case["terms"] else result["evidence_status"]=="insufficient"
            source_ok=set(case["pages"]).issubset(pages) if case["pages"] else not pages
            rows.append({**case,"actual":actual or "(abstained)","evidence":evidence,"status":result["evidence_status"],
                         "answer_correct":correct,"source_correct":source_ok,"pass":correct and source_ok,"metrics":result["metrics"]})
        engine.dispose()
        return {"mode":"model" if args.model else "local","documents":len(docs),"rows":rows,
                "accuracy":sum(r["pass"] for r in rows)/len(rows)}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--manifest",type=Path,default=ROOT/"eval/external_cases.json")
    parser.add_argument("--pdf-dir",type=Path,required=True)
    parser.add_argument("--model",action="store_true",help="Use configured model credentials")
    parser.add_argument("--env-file",type=Path,help="Read model configuration from this file")
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr): result=run(args)
    data=json.dumps(result,indent=2,ensure_ascii=False)
    if args.output: args.output.write_text(data,encoding="utf-8")
    else: print(data)
