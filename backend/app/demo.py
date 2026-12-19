import fitz
from .config import DATA

def demo_pdf():
    path = DATA/"DocLens Demo.pdf"
    if path.exists(): return path
    doc = fitz.open()
    p = doc.new_page()
    p.insert_text((55,65),"Northstar Energy | 2024 Review",fontsize=20)
    p.insert_textbox(fitz.Rect(55,95,540,380),
        "Northstar Energy operates in three regions: North, Central and South.\n"
        "The 2024 strategy prioritised grid reliability and renewable capacity.\n"
        "The company opened its research centre in Bristol in March 2024.\n"
        "The chief operating officer is Maya Chen.\n"
        "The reliability programme reduced unplanned outages by 12 percent.",fontsize=12)
    p = doc.new_page()
    p.insert_text((55,65),"Regional revenue | INR lakhs",fontsize=18)
    xs=[55,220,370,530]; ys=[105,145,185,225,265]
    rows=[["Region","2023","2024"],["North","18","24"],["Central","15","18"],["South","12","15"]]
    for y in ys: p.draw_line((xs[0],y),(xs[-1],y))
    for x in xs: p.draw_line((x,ys[0]),(x,ys[-1]))
    for i,row in enumerate(rows):
        for j,v in enumerate(row): p.insert_text((xs[j]+10,ys[i]+25),v,fontsize=12)
    p.insert_text((55,310),"Revenue is measured in INR lakhs.",fontsize=12)
    p = doc.new_page()
    p.insert_text((55,65),"Quarterly generation | GWh",fontsize=18)
    for i,(q,v) in enumerate([("Q1",12),("Q2",16),("Q3",20),("Q4",24)]):
        x=75+i*110
        p.draw_rect(fitz.Rect(x,360-v*9,x+60,360),color=(.2,.25,.7),fill=(.3,.4,.85))
        p.insert_text((x+12,350-v*9),str(v),fontsize=12)
        p.insert_text((x+12,380),q,fontsize=12)
    p.insert_text((55,425),"Figure 1. Quarterly generation in GWh, 2024.",fontsize=12)
    p = doc.new_page()
    p.insert_text((55,65),"Operating flow",fontsize=18)
    for x,label in [(55,"Sensors"),(230,"Gateway"),(405,"Monitor")]:
        p.draw_rect(fitz.Rect(x,130,x+125,185),color=(.2,.25,.7))
        p.insert_text((x+20,163),label,fontsize=12)
    for a,b in [(180,230),(355,405)]:
        p.draw_line((a,157),(b,157))
        p.draw_line((b-8,152),(b,157))
        p.draw_line((b-8,162),(b,157))
    p.insert_text((55,225),"Figure 2. Sensors feed the Gateway. The Gateway sends data to the Monitor.",fontsize=11)
    scan = fitz.open()
    s=scan.new_page()
    s.insert_text((55,80),"Field inspection record",fontsize=20)
    s.insert_text((55,120),"Inspection date: 14 June 2024",fontsize=14)
    s.insert_text((55,150),"Inspector: Elena Brooks",fontsize=14)
    s.insert_text((55,180),"Site: Riverside station",fontsize=14)
    image=s.get_pixmap(matrix=fitz.Matrix(2,2)).tobytes("png")
    p=doc.new_page()
    p.insert_image(p.rect,stream=image)
    scan.close()
    doc.save(path)
    doc.close()
    return path
