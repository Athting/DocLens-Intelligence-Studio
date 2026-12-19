import logging
import re
import time
from pathlib import Path
import fitz
import pdfplumber
from .config import DATA
from .db import Session, Document, Page, Element
from .retrieval import embed
from .layout import reading_order, table_grid, text_blocks

log = logging.getLogger("doclens.ingestion")
def folder(doc_id):
    return DATA / doc_id

def box(rect, width, height):
    return [max(0,min(1,rect[0]/width)), max(0,min(1,rect[1]/height)),
            max(0,min(1,rect[2]/width)), max(0,min(1,rect[3]/height))]

def ocr(page, width, height):
    import pytesseract
    from PIL import Image
    import io
    pix = page.get_pixmap(matrix=fitz.Matrix(2,2))
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    d = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
    lines = {}
    for i, word in enumerate(d["text"]):
        if not word.strip():
            continue
        key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
        x,y,w,h = (d[k][i] for k in ("left","top","width","height"))
        rect = [x/2,y/2,(x+w)/2,(y+h)/2]
        if key not in lines:
            lines[key] = [[], rect]
        lines[key][0].append(word)
        r = lines[key][1]
        r[0],r[1],r[2],r[3] = min(r[0],rect[0]),min(r[1],rect[1]),max(r[2],rect[2]),max(r[3],rect[3])
    return [(" ".join(t),box(r,width,height)) for t,r in lines.values()]

def labelled_bars(page, drawings):
    # Recognise labelled vertical bars when their labels are embedded in the PDF.
    bars=[]
    for d in drawings:
        r=d["rect"]
        if d.get("fill") and r.height > 12 and r.width > 5 and r.height > r.width*0.55:
            if any(item[0]=="re" for item in d["items"]):
                bars.append(r)
    if len(bars)<2:
        return []
    words=page.get_text("words")
    result=[]
    for r in sorted(bars,key=lambda x:x.x0):
        cx=(r.x0+r.x1)/2
        above=[w for w in words if re.fullmatch(r"-?\d+(?:\.\d+)?",w[4])
               and abs((w[0]+w[2])/2-cx)<max(12,r.width/2) and -4<=r.y0-w[3]<25]
        below=[w for w in words if abs((w[0]+w[2])/2-cx)<max(14,r.width/2)
               and -3<=w[1]-r.y1<28]
        if above and below:
            value=min(above,key=lambda w:abs(r.y0-w[3]))[4]
            label=min(below,key=lambda w:abs(w[1]-r.y1))[4]
            region=box([r.x0,min(w[1] for w in above),r.x1,max(w[3] for w in below)],page.rect.width,page.rect.height)
            result.append({"label":label,"value":float(value),"value_type":"labelled","bbox":region})
    return result if len(result)>=2 else []

def ingest(doc_id):
    started = time.monotonic()
    with Session() as db:
        doc = db.get(Document, doc_id)
        if not doc:
            return
        doc.status = "processing"
        db.commit()
        warnings = []
        try:
            with fitz.open(folder(doc_id)/"original.pdf") as pdf, pdfplumber.open(folder(doc_id)/"original.pdf") as plumber:
                doc.pages = len(pdf)
                for idx, page in enumerate(pdf):
                    number = idx+1
                    try:
                        width,height = page.rect.width,page.rect.height
                        page.get_pixmap(matrix=fitz.Matrix(1.5,1.5)).save(str(folder(doc_id)/f"page-{number}.png"))
                        items = []
                        blocks,complex_layout=text_blocks(page,width)
                        for order_index,b in enumerate(reading_order(blocks,width,height)):
                            if b[6] == 0 and b[4].strip():
                                items.append(("text",b[4].strip(),box(b[:4],width,height),{"reading_order":order_index,"complex_layout":complex_layout}))
                        scanned = sum(len(t) for _,t,_,_ in items) < 20
                        if scanned:
                            items.append(("figure",f"Scanned page {number}",[0,0,1,1],{"visual":True,"scanned":True}))
                            try:
                                items.extend(("text",t,b,{"ocr":True}) for t,b in ocr(page,width,height))
                            except Exception as exc:
                                warnings.append(f"Page {number}: OCR unavailable ({type(exc).__name__}); install Tesseract.")
                        try:
                            for table in plumber.pages[idx].find_tables():
                                rows,cells,header,header_rows=table_grid(table,plumber.pages[idx],box,width,height)
                                if not rows:
                                    continue
                                txt = "\n".join(" | ".join(r) for r in rows)
                                items.append(("table",txt,box(table.bbox,width,height),{"rows":rows,"cells":cells,"header":header,"data_start":header_rows}))
                        except Exception as exc:
                            warnings.append(f"Page {number}: table extraction unavailable ({type(exc).__name__}).")
                        for b in page.get_image_info():
                            rect = b["bbox"]
                            if not scanned and (rect[2]-rect[0])*(rect[3]-rect[1]) > width*height*0.025:
                                nearby = " ".join(t for k,t,b,_ in items if k=="text" and abs(b[1]-rect[3]/height)<0.12)
                                items.append(("figure","Image on page "+str(number)+" "+nearby,box(rect,width,height),{"visual":True}))
                        drawings = page.get_drawings()
                        if drawings and not any(k=="table" for k,_,_,_ in items):
                            # Combine vector marks into a region for visual reading.
                            rect = fitz.Rect(drawings[0]["rect"])
                            for drawing in drawings[1:]:
                                rect |= drawing["rect"]
                            if rect.get_area() > width*height*0.025:
                                context = " ".join(t for k,t,_,_ in items if k=="text")[:1500]
                                bars=labelled_bars(page,drawings)
                                kind="chart" if bars else "figure"
                                items.append((kind,"Chart or diagram on page "+str(number)+" "+context,
                                    box(rect,width,height),{"visual":True,**({"series":bars} if bars else {})}))
                        # Link adjacent tables with compatible column counts.
                        previous = db.query(Element).filter_by(doc_id=doc_id,page=number-1,kind="table").all()
                        for j,(kind,txt,bbox,data) in enumerate(items):
                            if kind != "table" or bbox[1] > 0.18:
                                continue
                            for prior in previous:
                                rows = data.get("rows",[])
                                old = prior.data.get("rows",[])
                                if prior.bbox[3] > 0.82 and rows and old and len(rows[0])==len(old[0]):
                                    data["continued_from"] = prior.id
                                    data["header"] = prior.data.get("header",old[0])
                                    same_header = bool(rows and old and [c.strip().lower() for c in rows[0]] == [c.strip().lower() for c in old[0]])
                                    data["data_start"] = data.get("data_start",1) if same_header else 0
                                    break
                        kinds = sorted(set(i[0] for i in items) | ({"scanned"} if scanned else set()))
                        db.add(Page(id=f"{doc_id}-p{number}",doc_id=doc_id,number=number,
                                    text=page.get_text(),kinds=kinds,summary=" ".join(t for k,t,_,_ in items if k=="text")[:1200]))
                        for j,(kind,txt,bbox,data) in enumerate(items):
                            db.add(Element(id=f"{doc_id}_p{number}_e{j}",doc_id=doc_id,page=number,kind=kind,bbox=bbox,
                                           text=txt,data=data,embedding=embed(txt)))
                        db.commit()
                    except Exception as exc:
                        db.rollback()
                        warnings.append(f"Page {number}: {type(exc).__name__}.")
                    doc.progress = round(number*100/len(pdf))
                    db.commit()
            doc.status = "ready"
        except Exception as exc:
            db.rollback()
            doc.status = "failed"
            warnings.append(f"Ingestion failed: {type(exc).__name__}.")
        doc.warnings = warnings
        doc.ingest_ms = round((time.monotonic()-started)*1000)
        db.commit()
        log.info("ingestion complete doc_id=%s duration_ms=%s status=%s",doc_id,doc.ingest_ms,doc.status)
