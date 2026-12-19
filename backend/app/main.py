import hashlib
import json
import logging
import re
import shutil
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field
import fitz
from . import config
from .db import initialize, Session, Document, Page, Element, Query
from .ingestion import ingest, folder
from .agent import answer

logging.basicConfig(level=logging.INFO,format='{"level":"%(levelname)s","message":"%(message)s"}')
pool = ThreadPoolExecutor(max_workers=2)
def uid(): return uuid.uuid4().hex
@asynccontextmanager
async def lifespan(app):
    initialize()
    yield
    pool.shutdown(wait=False)
app = FastAPI(title="DocLens API",version="1.0",lifespan=lifespan)

def document(db, doc_id):
    doc = db.get(Document,doc_id)
    if not doc: raise HTTPException(404,"Document not found")
    return doc
def serialize(d):
    return {"id":d.id,"filename":d.filename,"status":d.status,"pages":d.pages,"progress":d.progress,
            "warnings":d.warnings,"created_at":d.created_at.isoformat(),"ingest_ms":d.ingest_ms}
def enqueue(doc_id):
    if config.REDIS_URL:
        from redis import Redis
        from rq import Queue
        job = Queue(connection=Redis.from_url(config.REDIS_URL)).enqueue("app.ingestion.ingest",doc_id,job_timeout=3600)
        return job.id
    pool.submit(ingest,doc_id)
    return doc_id

@app.get("/healthz")
def health(): return {"status":"ok"}

@app.get("/v1/demo")
def demo():
    from .demo import demo_pdf
    return FileResponse(demo_pdf(),media_type="application/pdf",filename="DocLens Demo.pdf")

@app.post("/v1/documents",status_code=202)
async def upload(file: UploadFile = File(...)):
    data = await file.read(config.MAX_BYTES+1)
    if len(data)>config.MAX_BYTES: raise HTTPException(413,"PDF exceeds the size limit")
    if not data.startswith(b"%PDF-"): raise HTTPException(400,"Please upload a PDF")
    try:
        with fitz.open(stream=data,filetype="pdf") as pdf:
            if pdf.needs_pass: raise HTTPException(400,"Encrypted PDFs are not supported")
            count = len(pdf)
            if not 0<count<=config.MAX_PAGES: raise HTTPException(400,"PDF page limit exceeded")
    except HTTPException: raise
    except Exception: raise HTTPException(400,"The PDF could not be read")
    digest = hashlib.sha256(data).hexdigest()
    with Session() as db:
        existing = db.query(Document).filter_by(digest=digest).first()
        if existing:
            return {"document_id":existing.id,"job_id":existing.id,"cached":True}
        doc_id = uid()
        folder(doc_id).mkdir(parents=True)
        (folder(doc_id)/"original.pdf").write_bytes(data)
        db.add(Document(id=doc_id,digest=digest,filename=Path(file.filename or "document.pdf").name,pages=count))
        db.commit()
    return {"document_id":doc_id,"job_id":enqueue(doc_id),"cached":False}

@app.get("/v1/documents")
def library():
    with Session() as db:
        return [serialize(d) for d in db.query(Document).order_by(Document.created_at.desc()).all()]
@app.get("/v1/documents/{doc_id}")
def status(doc_id: str):
    with Session() as db: return serialize(document(db,doc_id))
@app.delete("/v1/documents/{doc_id}")
def delete_document(doc_id: str):
    with Session() as db:
        doc = document(db,doc_id)
        if doc.status in ("queued", "processing"):
            raise HTTPException(409,"Wait for document processing to finish before deleting it")
        storage = folder(doc.id)
        for model in (Query, Element, Page):
            db.query(model).filter_by(doc_id=doc_id).delete(synchronize_session=False)
        db.delete(doc)
        db.commit()
    if storage.exists():
        shutil.rmtree(storage)
    return {"deleted": True}
@app.post("/v1/documents/{doc_id}/retry",status_code=202)
def retry(doc_id: str):
    with Session() as db:
        doc = document(db,doc_id)
        if doc.status!="failed": raise HTTPException(409,"Only failed documents can be retried")
        db.query(Element).filter_by(doc_id=doc_id).delete()
        db.query(Page).filter_by(doc_id=doc_id).delete()
        doc.status,doc.progress,doc.warnings = "queued",0,[]
        db.commit()
    return {"job_id":enqueue(doc_id)}
@app.post("/v1/documents/{doc_id}/reprocess",status_code=202)
def reprocess(doc_id: str):
    with Session() as db:
        doc=document(db,doc_id)
        if doc.status not in ("ready","failed"):
            raise HTTPException(409,"Wait for processing to finish")
        for model in (Query,Element,Page):
            db.query(model).filter_by(doc_id=doc_id).delete(synchronize_session=False)
        doc.status,doc.progress,doc.warnings="queued",0,[]
        db.commit()
    return {"job_id":enqueue(doc_id)}
@app.get("/v1/documents/{doc_id}/pages/{number}")
def page(doc_id: str, number: int):
    with Session() as db:
        document(db,doc_id)
        p = db.query(Page).filter_by(doc_id=doc_id,number=number).first()
        if not p: raise HTTPException(404,"Page not available")
        return {"number":number,"text":p.text,"kinds":p.kinds,"summary":p.summary,
                "image_url":f"/v1/documents/{doc_id}/pages/{number}/image",
                "elements":[{"id":e.id,"kind":e.kind,"bbox":e.bbox,"text":e.text,"data":e.data}
                    for e in db.query(Element).filter_by(doc_id=doc_id,page=number).all()]}
@app.get("/v1/documents/{doc_id}/outline")
def outline(doc_id: str):
    with Session() as db:
        document(db,doc_id)
        pages=db.query(Page).filter_by(doc_id=doc_id).order_by(Page.number).all()
        return [{"page":p.number,"title":next((line.strip() for line in (p.text or p.summary).splitlines()
                  if line.strip()),f"Page {p.number}")[:70]} for p in pages]
@app.get("/v1/documents/{doc_id}/pages/{number}/image")
def image(doc_id: str, number: int):
    with Session() as db: document(db,doc_id)
    path = folder(doc_id)/f"page-{number}.png"
    if not path.is_file(): raise HTTPException(404,"Page image not available")
    return FileResponse(path,media_type="image/png")

class Question(BaseModel):
    question: str = Field(min_length=1,max_length=1500)
def run_question(doc_id, question, on_step=None, fresh=False):
    normalized = "scope-v7:" + " ".join(question.lower().split())
    with Session() as db:
        doc = document(db,doc_id)
        if doc.status!="ready": raise HTTPException(409,"Document is not ready")
        cached = db.query(Query).filter_by(doc_id=doc_id,normalized=normalized).order_by(Query.created_at.desc()).first()
        greetings={"hi","hello","hey","good morning","good afternoon","good evening","thanks","thank you"}
        old_greeting=cached and question.lower().strip().rstrip("!.?") in greetings and cached.result.get("response_type")!="conversation"
        if cached and not fresh and not old_greeting and not cached.result.get("retryable"):
            return {**cached.result,"query_id":cached.id,"cached":True}
    result = answer(doc_id,question,on_step)
    qid = uid()
    with Session() as db:
        db.add(Query(id=qid,doc_id=doc_id,normalized=normalized,result=result))
        db.commit()
    return {**result,"query_id":qid,"cached":False}
@app.post("/v1/documents/{doc_id}/ask")
def ask(doc_id: str, body: Question): return run_question(doc_id,body.question)
@app.post("/v1/documents/{doc_id}/ask/stream")
def stream(doc_id: str, body: Question):
    def events():
        import queue
        messages=queue.Queue()
        def work():
            try:
                result=run_question(doc_id,body.question,lambda e:messages.put(("stage",e)))
                messages.put(("result",result))
            except HTTPException as exc:
                messages.put(("error",{"message":exc.detail}))
            except Exception:
                messages.put(("error",{"message":"Answer unavailable"}))
        pool.submit(work)
        while True:
            try:
                kind,data=messages.get(timeout=10)
            except queue.Empty:
                yield ": keep-alive\n\n"
                continue
            yield "event: "+kind+"\ndata: "+json.dumps(data)+"\n\n"
            if kind in ("result","error"): break
    return StreamingResponse(events(),media_type="text/event-stream",headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
@app.get("/v1/queries/{query_id}/trace")
def trace(query_id: str):
    with Session() as db:
        q = db.get(Query,query_id)
        if not q: raise HTTPException(404,"Query not found")
        return q.result["trace"]
@app.get("/v1/metrics")
def metrics():
    with Session() as db: results = [q.result for q in db.query(Query).all()]
    times = sorted(r["metrics"]["latency_ms"] for r in results)
    def percentile(p): return times[min(len(times)-1,round((len(times)-1)*p))] if times else 0
    return {"questions":len(results),"p50_ms":percentile(.5),"p95_ms":percentile(.95),
            "cost_usd":sum(r["metrics"]["cost_usd"] for r in results),
            "abstention_rate":sum(r["evidence_status"]=="insufficient" and r.get("response_type")!="conversation" for r in results)/max(1,sum(r.get("response_type")!="conversation" for r in results)),
            "stage_ms":{k:sum(r["metrics"].get("stage_ms",{}).get(k,0) for r in results)
                        for k in {k for r in results for k in r["metrics"].get("stage_ms",{})}},
            "cost_by_stage":{k:sum(r["metrics"].get("cost_by_stage",{}).get(k,0) for r in results)
                             for k in {k for r in results for k in r["metrics"].get("cost_by_stage",{})}},
            "history":[{"latency_ms":r["metrics"]["latency_ms"],"cost_usd":r["metrics"]["cost_usd"]} for r in results]}

class EvalRequest(BaseModel):
    document_id: str
@app.post("/v1/eval/run")
def evaluate(body: EvalRequest):
    from .evaluation import run_eval
    with Session() as db: document(db,body.document_id)
    return run_eval(body.document_id,lambda doc_id,q:run_question(doc_id,q,fresh=True))

@app.get("/v1/eval/{doc_id}")
def evaluation_result(doc_id: str):
    from .evaluation import last_eval
    with Session() as db: document(db,doc_id)
    return last_eval(doc_id)
