"""Create an illustrated DocLens walkthrough from the bundled sample."""
import io
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import fitz

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
from app.demo import demo_pdf

W,H=960,560
INK="#24263c"; MUTED="#69718b"; PURPLE="#5945d6"; SOFT="#efedff"; LINE="#e1e4ef"
def font(size,bold=False):
    for name in (["segoeuib.ttf","DejaVuSans-Bold.ttf"] if bold else ["segoeui.ttf","DejaVuSans.ttf"]):
        try: return ImageFont.truetype(name,size)
        except OSError: pass
    return ImageFont.load_default()
def make():
    frames=[]
    def base(section,caption):
        im=Image.new("RGB",(W,H),"#f7f8fc")
        d=ImageDraw.Draw(im)
        def rect(b,fill,outline=None,r=10):
            d.rounded_rectangle(b,r,fill,outline,width=1)
        def txt(x,y,s,size=15,color=INK,bold=False):
            d.text((x,y),s,font=font(size,bold),fill=color)
        rect((0,0,170,H),"white",LINE,0)
        rect((15,18,48,51),PURPLE,r=9);txt(23,22,"D",22,"white",True)
        txt(57,20,"DocLens",21,INK,True);txt(57,43,"Studio",11,MUTED)
        for i,label in enumerate(["Document library","Workspace","Analytics"]):
            y=95+i*43
            if label==section: rect((9,y,161,y+35),SOFT)
            txt(18,y+7,label,13,PURPLE if label==section else MUTED,label==section)
        rect((171,0,W,49),"white",LINE,0);txt(195,14,"Studio  /  "+section,14,MUTED)
        rect((0,H-31,W,H),PURPLE,r=0);txt(18,H-27,"DOCLENS  /  ILLUSTRATED WALKTHROUGH",12,"white",True)
        txt(510,H-27,caption,12,"white")
        return im,d,rect,txt
    im,d,rect,txt=base("Document library","01 · Upload")
    txt(200,74,"Document library",29,INK,True)
    txt(200,114,"Upload and explore PDFs in your workspace.",15,MUTED)
    rect((200,149,931,302),SOFT,"#d6d0ff",16)
    txt(224,172,"Bring a document to life",23,INK,True)
    txt(224,207,"Drag and drop a PDF or load the sample.",15,MUTED)
    rect((224,246,343,282),PURPLE);txt(241,254,"Upload PDF",15,"white",True)
    txt(361,254,"Try sample document →",15,PURPLE,True)
    txt(200,329,"Documents",22,INK,True)
    rect((200,370,931,421),"white",LINE);txt(220,385,"DocLens Demo.pdf",16,INK,True)
    txt(680,385,"Processing",15,"#875b0a");txt(823,385,"5 pages",14,MUTED)
    frames.append(im)
    with fitz.open(demo_pdf()) as pdf:
        pix=pdf[2].get_pixmap(matrix=fitz.Matrix(1,1))
        page=Image.open(io.BytesIO(pix.tobytes("png"))).convert("RGB").resize((300,424))
    for mode in range(3):
        im,d,rect,txt=base("Workspace",["02 · Ask","03 · Inspect evidence","04 · Inspect trace"][mode])
        txt(193,60,"DocLens Demo.pdf",18,INK,True)
        rect((191,91,253,507),"white",LINE)
        txt(199,100,"Pages",13,MUTED,True)
        for i in range(5):
            y=126+i*71
            rect((201,y,244,y+57),SOFT if i==2 else "#fafaff",PURPLE if i==2 else LINE,3)
            txt(217,y+38,str(i+1),10,MUTED)
        im.paste(page,(282,91))
        if mode:
            d.rectangle((378,239,405,328),fill="#f9d467",outline="#d59b00",width=2)
        rect((609,91,938,507),"white",LINE)
        txt(626,106,"Document assistant",17,INK,True)
        rect((624,143,923,182),SOFT)
        txt(636,153,"What was Q4 generation?",15,INK)
        if mode:
            rect((624,196,923,328),"white",LINE)
            txt(637,206,"● Sufficient",13,"#187047",True)
            txt(637,230,"Q4: 24 (labelled).",16,INK,True)
            rect((637,260,763,285),SOFT);txt(647,263,"Page 3 · chart",12,PURPLE,True)
            txt(637,296,"How I got this",13,PURPLE)
            if mode==2:
                for i,t in enumerate(["Search · Retrieved elements","Chart · Read labelled value","Verifier · Confirmed support"]):
                    txt(630,345+i*25,t,13,MUTED)
        else: txt(637,200,"Searching and verifying…",14,PURPLE)
        frames.append(im)
    im,d,rect,txt=base("Analytics","05 · Evaluate")
    txt(200,74,"Analytics & evaluation",28,INK,True)
    txt(200,114,"Review the sample evaluation and answer performance.",15,MUTED)
    for i,(a,b) in enumerate([("Questions","26"),("Median latency","Local"),("Cost","$0"),("Pass rate","See results")]):
        x=200+i*184
        rect((x,151,x+171,225),"white",LINE);txt(x+12,161,a,12,MUTED);txt(x+12,182,b,18,PURPLE,True)
    rect((200,248,929,466),"white",LINE)
    txt(219,263,"Evaluation suite",20,INK,True)
    for i,(q,s) in enumerate([("Table · North revenue in 2024","Pass"),("Chart · Q4 generation","Pass"),("Scanned · Inspection date","Review")]):
        y=307+i*43
        d.line((219,y+33,909,y+33),fill=LINE)
        txt(220,y,q,15,MUTED);txt(817,y,s,14,PURPLE,True)
    frames.append(im)
    frames[0].save(ROOT/"docs"/"walkthrough.gif",save_all=True,append_images=frames[1:],duration=2400,loop=0,optimize=True)
if __name__=="__main__": make()
