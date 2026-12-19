"""Reproducible, independently authored PDF fixtures and reference answers."""
import fitz

def grid(page, xs, ys, rows):
    for x in xs: page.draw_line((x,ys[0]),(x,ys[-1]))
    for y in ys: page.draw_line((xs[0],y),(xs[-1],y))
    for r,row in enumerate(rows):
        for c,value in enumerate(row): page.insert_text((xs[c]+7,ys[r]+18),value,fontsize=11)

def make_fixtures(folder):
    doc=fitz.open()
    p=doc.new_page()
    p.insert_text((45,55),"Harbour Transit Annual Report",fontsize=20)
    p.insert_textbox(fitz.Rect(45,85,275,220),"The harbour service carried 84,000 passengers in 2024.\nThe ferry terminal opened in April 2021.",fontsize=12)
    p.insert_textbox(fitz.Rect(320,85,550,220),"The fleet has six electric ferries.\nThe maintenance depot is in Eastport.",fontsize=12)
    p=doc.new_page()
    p.insert_text((45,55),"Passenger totals | thousands",fontsize=18)
    grid(p,[45,220,370,540],[690,720,750,780],[["Route","2023","2024"],["Bay","20","26"],["Island","18","22"]])
    p=doc.new_page()
    p.insert_text((45,55),"Passenger totals continued",fontsize=18)
    grid(p,[45,220,370,540],[95,125,155],[["Route","2023","2024"],["Port","12","16"]])
    doc.save(folder/"transit.pdf"); doc.close()

    doc=fitz.open(); p=doc.new_page()
    p.insert_text((45,55),"Orchard Water Review",fontsize=20)
    p.insert_text((45,85),"The reservoir stores 45 megalitres. The review took place in May 2025.",fontsize=11)
    p=doc.new_page(); p.insert_text((45,55),"Monthly rainfall | mm",fontsize=18)
    for i,(label,value) in enumerate([("March",14),("April",22),("May",30)]):
        x=65+i*140; top=320-value*6
        p.draw_rect(fitz.Rect(x,top,x+65,320),fill=(.2,.4,.8))
        p.insert_text((x+20,top-8),str(value),fontsize=12)
        p.insert_text((x+10,340),label,fontsize=12)
    p=doc.new_page(); p.insert_text((45,55),"Water treatment flow",fontsize=18)
    for x,label in [(45,"Intake"),(215,"Filter"),(385,"Tank")]:
        p.draw_rect(fitz.Rect(x,110,x+130,155)); p.insert_text((x+15,138),label,fontsize=12)
    p.draw_line((175,133),(215,133)); p.draw_line((345,133),(385,133))
    p.insert_text((45,190),"Figure 1. Intake feeds the Filter. The Filter sends data to the Tank.",fontsize=11)
    p=doc.new_page(); p.insert_text((45,55),"Distribution diagram",fontsize=18)
    for x,label in [(45,"Reservoir"),(215,"Pump"),(385,"Outlet")]:
        p.draw_rect(fitz.Rect(x,110,x+130,155)); p.insert_text((x+15,138),label,fontsize=12)
    for start,end in [(175,215),(345,385)]:
        p.draw_line((start,133),(end,133))
        p.draw_line((end-8,128),(end,133)); p.draw_line((end-8,138),(end,133))
    doc.save(folder/"water.pdf"); doc.close()

    doc=fitz.open(); p=doc.new_page()
    p.insert_text((45,55),"Museum Collection Report",fontsize=20)
    p.insert_text((45,90),"The museum opened in 1998. Curator: Ada Morgan.",fontsize=12)
    p=doc.new_page(); p.insert_text((45,55),"Collection inventory",fontsize=18)
    for x in [45,250,540]: p.draw_line((x,100),(x,220))
    p.draw_line((400,130),(400,220))
    for y in [100,160,190,220]: p.draw_line((45,y),(540,y))
    p.draw_line((250,130),(540,130))
    for x,y,value in [(52,133,"Collection"),(257,120,"Year"),(257,150,"2023"),(407,150,"2024"),
                      (52,180,"Maps"),(257,180,"42"),(407,180,"48"),(52,210,"Prints"),(257,210,"30"),(407,210,"35")]:
        p.insert_text((x,y),value,fontsize=11)
    scan=fitz.open(); s=scan.new_page()
    s.insert_text((55,80),"Inspection date: 8 June 2025",fontsize=18)
    s.insert_text((55,115),"Inspector: Leo Carter",fontsize=16)
    p=doc.new_page(); p.insert_image(p.rect,stream=s.get_pixmap(matrix=fitz.Matrix(2,2)).tobytes("png"))
    scan.close()
    scan=fitz.open(); s=scan.new_page()
    grid(s,[45,250,400,540],[100,130,160],[["Collection","2023","2024"],["Drawings","61","73"]])
    p=doc.new_page(); p.insert_image(p.rect,stream=s.get_pixmap(matrix=fitz.Matrix(2,2)).tobytes("png"))
    doc.save(folder/"museum.pdf"); doc.close(); scan.close()
    return {"transit":folder/"transit.pdf","water":folder/"water.pdf","museum":folder/"museum.pdf"}

# Each entry records a reference answer, required answer terms, and evidence pages.
CASES=[
 ("transit","How many passengers did the harbour service carry in 2024?","84,000 passengers.",["84,000"],[1]),
 ("transit","Where is the maintenance depot?","Eastport.",["Eastport"],[1]),
 ("transit","How many electric ferries are in the fleet?","Six electric ferries.",["six"],[1]),
 ("transit","When did the ferry terminal open?","April 2021.",["April 2021"],[1]),
 ("transit","What was Bay in 2024?","Bay recorded 26 thousand passengers.",["26"],[2]),
 ("transit","What was Port in 2024?","Port recorded 16 thousand passengers.",["16"],[3]),
 ("transit","What was the increase in Bay from 2023 to 2024?","6 thousand passengers.",["6"],[2]),
 ("transit","What was the ticket price?","Insufficient evidence.",[],[]),
 ("water","How much does the reservoir store?","45 megalitres.",["45"],[1]),
 ("water","When did the review take place?","May 2025.",["May 2025"],[1]),
 ("water","What was March rainfall?","14 mm.",["14"],[2]),
 ("water","What was April rainfall?","22 mm.",["22"],[2]),
 ("water","Which month had the highest rainfall?","May, at 30 mm.",["May"],[2]),
 ("water","How did rainfall trend across months?","Rainfall rose from 14 to 22 to 30 mm.",["14","22","30"],[2]),
 ("water","What feeds the Filter?","Intake feeds the Filter.",["Intake"],[3]),
 ("water","What is the reservoir depth?","Insufficient evidence.",[],[]),
 ("museum","When did the museum open?","1998.",["1998"],[1]),
 ("museum","Who is the curator?","Ada Morgan.",["Ada Morgan"],[1]),
 ("museum","What was Maps in 2024?","48 maps.",["48"],[2]),
 ("museum","What was Prints in 2023?","30 prints.",["30"],[2]),
 ("museum","What was the increase in Maps from 2023 to 2024?","6 maps.",["6"],[2]),
 ("museum","What was the inspection date?","8 June 2025.",["8 June 2025"],[3]),
 ("museum","Who was the inspector?","Leo Carter.",["Leo Carter"],[3]),
 ("museum","What was the admission price?","Insufficient evidence.",[],[]),
]

VISUAL_CASES=[
 ("water","In the chart on page 2, what was May rainfall?","30 mm.",["30"],[2]),
 ("water","In the diagram on page 4, what connects Reservoir to Outlet?","The Pump.",["Pump"],[4]),
 ("museum","What was the 2024 count for Drawings in the table on page 4?","73 drawings.",["73"],[4]),
]
