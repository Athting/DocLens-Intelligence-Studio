import json
from pathlib import Path
from .config import DATA, ROOT
from .db import Session, Document

def run_eval(doc_id, ask):
    with Session() as db:
        doc = db.get(Document,doc_id)
        if doc.filename != "DocLens Demo.pdf":
            from fastapi import HTTPException
            raise HTTPException(400,"The bundled evaluation set applies to DocLens Demo.pdf. Load the demo from the library.")
    cases=json.loads((ROOT/"eval"/"questions.json").read_text(encoding="utf-8"))
    rows=[]
    for case in cases:
        result=ask(doc_id,case["question"])
        actual=result["answer"] or ""
        text=actual.lower()
        correct=all(term.lower() in text for term in case["terms"]) if case["terms"] else result["evidence_status"]=="insufficient"
        pages=[s["page"] for s in result["sources"]]
        page_ok=case["page"] in pages if case["page"] else not pages
        status_ok=result["evidence_status"]=="insufficient" if not case["page"] else result["evidence_status"] in ("sufficient","partial")
        rows.append({**case,"actual":actual or "(abstained)","evidence_pages":pages,
                     "evidence":result["sources"],
                     "evidence_status":result["evidence_status"],"answer_correct":correct,
                     "source_correct":page_ok,"status_correct":status_ok,"pass":correct and page_ok and status_ok,
                     **result["metrics"]})
    out={"rows":rows,"accuracy":sum(r["pass"] for r in rows)/len(rows),
         "source_accuracy":sum(r["source_correct"] for r in rows)/len(rows),
         "abstention_precision":sum(r["status_correct"] for r in rows if r["evidence_status"]=="insufficient")/max(1,sum(r["evidence_status"]=="insufficient" for r in rows))}
    (DATA/f"eval-{doc_id}.json").write_text(json.dumps(out,indent=2),encoding="utf-8")
    return out

def last_eval(doc_id):
    path=DATA/f"eval-{doc_id}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None
