"""Run the sample evaluation in process using the local API."""
import sys
import time
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
from fastapi.testclient import TestClient
from app.main import app

def main():
    with TestClient(app) as client:
        sample=client.get("/v1/demo")
        sample.raise_for_status()
        upload=client.post("/v1/documents",files={"file":("DocLens Demo.pdf",sample.content,"application/pdf")})
        upload.raise_for_status()
        doc_id=upload.json()["document_id"]
        deadline=time.monotonic()+120
        while time.monotonic()<deadline:
            status=client.get("/v1/documents/"+doc_id).json()
            if status["status"] in ("ready","failed"): break
            time.sleep(1)
        if status["status"]!="ready": raise RuntimeError(str(status))
        response=client.post("/v1/eval/run",json={"document_id":doc_id})
        response.raise_for_status()
        result=response.json()
        out=ROOT/"eval"/"results"
        out.mkdir(exist_ok=True)
        (out/"local.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
        print(f"Pass rate: {result['accuracy']:.1%}; source accuracy: {result['source_accuracy']:.1%}")

if __name__=="__main__": main()
