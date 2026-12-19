"""Evaluate independent PDF fixtures in an isolated temporary database."""
import argparse
import contextlib
import json
import os
from pathlib import Path
import sys
import tempfile
import time

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
sys.path.insert(0,str(ROOT/"eval"))

def run(model=False, visual=False, match=None):
    with tempfile.TemporaryDirectory(prefix="doclens-eval-") as tmp:
        folder=Path(tmp)
        os.environ["DOCLENS_DATA"]=str(folder/"data")
        os.environ["DATABASE_URL"]="sqlite:///"+(folder/"evaluation.db").as_posix()
        os.environ["REDIS_URL"]=""
        from app import config
        if not model: config.MODEL_KEY=""
        from app.db import initialize, Session, Document, Element, engine
        from app.ingestion import ingest, folder as document_folder
        from app.agent import answer
        from multidoc_fixtures import make_fixtures, CASES, VISUAL_CASES
        initialize()
        files=make_fixtures(folder)
        for name,path in files.items():
            document_folder(name).mkdir(parents=True)
            (document_folder(name)/"original.pdf").write_bytes(path.read_bytes())
            with Session() as db:
                db.add(Document(id=name,digest=name,filename=path.name))
                db.commit()
            ingest(name)
        with Session() as db:
            museum=db.query(Element).filter_by(doc_id="museum",kind="table").first()
            transit=db.query(Element).filter_by(doc_id="transit",kind="table",page=3).first()
            left=db.query(Element).filter_by(doc_id="transit",kind="text",page=1).all()
            ordered=sorted((e for e in left if "passengers" in e.text or "maintenance depot" in e.text),
                           key=lambda e:e.data.get("reading_order",999))
            structure={"merged_cells":bool(museum and any(c.get("col_span",1)>1 for c in museum.data.get("cells",[]))
                                              and any(c.get("row_span",1)>1 for c in museum.data.get("cells",[]))),
                       "continued_table":bool(transit and transit.data.get("continued_from")),
                       "column_reading_order":bool(len(ordered)>=2 and "passengers" in ordered[0].text)}
        rows=[]
        cases=([c for c in CASES if (c[0]=="water" and c[4] in ([2],[3])) or (c[0]=="museum" and c[4]==[3])] + VISUAL_CASES) if visual else CASES
        if match: cases=[c for c in cases if match.lower() in c[1].lower()]
        for name,question,expected,terms,pages in cases:
            result=answer(name,question)
            actual=result.get("answer") or ""
            sources=result.get("sources",[])
            source_pages={s["page"] for s in sources}
            answer_ok=all(term.lower() in actual.lower() for term in terms) if terms else result["evidence_status"]=="insufficient"
            source_ok=set(pages).issubset(source_pages) if pages else not source_pages
            rows.append({"document":name,"question":question,"expected_answer":expected,"expected_pages":pages,
                         "actual":actual or "(abstained)","evidence":sources,"evidence_status":result["evidence_status"],
                         "answer_correct":answer_ok,"source_correct":source_ok,"pass":answer_ok and source_ok,
                         "metrics":result["metrics"],"trace":result.get("trace",[]),"abstain_reason":result.get("abstain_reason")})
        demo_results=None
        if not visual:
            from app.demo import demo_pdf
            from app.evaluation import run_eval
            sample=demo_pdf()
            document_folder("demo").mkdir(parents=True)
            (document_folder("demo")/"original.pdf").write_bytes(sample.read_bytes())
            with Session() as db:
                db.add(Document(id="demo",digest="demo",filename="DocLens Demo.pdf"))
                db.commit()
            ingest("demo")
            demo_results=run_eval("demo",answer)
        engine.dispose()
        return {"mode":"model" if model else "local","documents":len(files),"rows":rows,
                "structural_checks":structure,"demo_evaluation":demo_results,
                "accuracy":sum(r["pass"] for r in rows)/len(rows)}

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--model",action="store_true",help="Use configured model credentials; calls may incur cost")
    parser.add_argument("--visual",action="store_true",help="Run chart, diagram and scanned-page cases only")
    parser.add_argument("--match",help="Run questions containing this text")
    parser.add_argument("--output",default="-")
    args=parser.parse_args()
    with contextlib.redirect_stdout(sys.stderr): result=run(args.model,args.visual,args.match)
    data=json.dumps(result,indent=2,ensure_ascii=False)
    if args.output=="-": print(data)
    else: Path(args.output).write_text(data,encoding="utf-8")
