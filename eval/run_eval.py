"""Run the bundled evaluation against a running DocLens API."""
import argparse
import json
from pathlib import Path
import urllib.request
import time

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("document_id",nargs="?")
    parser.add_argument("--demo",action="store_true",help="Upload and evaluate the bundled sample")
    parser.add_argument("--api",default="http://localhost:8000")
    args=parser.parse_args()
    doc_id=args.document_id
    if args.demo:
        with urllib.request.urlopen(args.api+"/v1/demo") as response:
            pdf=response.read()
        boundary="DocLensSampleBoundary"
        body=(f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; filename=\"DocLens Demo.pdf\"\r\n"
              "Content-Type: application/pdf\r\n\r\n").encode()+pdf+f"\r\n--{boundary}--\r\n".encode()
        req=urllib.request.Request(args.api+"/v1/documents",data=body,method="POST",
            headers={"Content-Type":"multipart/form-data; boundary="+boundary})
        with urllib.request.urlopen(req) as response:
            doc_id=json.load(response)["document_id"]
        for _ in range(300):
            with urllib.request.urlopen(args.api+"/v1/documents/"+doc_id) as response:
                status=json.load(response)["status"]
            if status=="ready": break
            if status=="failed": raise RuntimeError("Sample ingestion failed")
            time.sleep(1)
        else: raise RuntimeError("Sample ingestion timed out")
    if not doc_id: parser.error("Provide a document ID or --demo")
    req=urllib.request.Request(args.api+"/v1/eval/run",
        data=json.dumps({"document_id":doc_id}).encode(),
        headers={"Content-Type":"application/json"},method="POST")
    with urllib.request.urlopen(req,timeout=3600) as response:
        result=json.load(response)
    output=Path(__file__).parent/"results"
    output.mkdir(exist_ok=True)
    (output/"latest.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(f"Pass rate: {result['accuracy']:.1%}; source accuracy: {result['source_accuracy']:.1%}")

if __name__=="__main__":
    main()
