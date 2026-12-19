"""Reading order and logical table grids for PDF extraction."""

def text_blocks(page, width):
    """Separate side-by-side lines that a PDF extractor grouped into one block."""
    blocks=[]
    complex_layout=False
    for block in page.get_text("dict")["blocks"]:
        if block.get("type") != 0: continue
        lines=block.get("lines",[])
        if not lines: continue
        starts=sorted(set(round(line["bbox"][0],1) for line in lines))
        splits=[]
        for a,b in zip(starts,starts[1:]):
            mid=(a+b)/2
            if b-a > width*.20 and not any(l["bbox"][0]<mid<l["bbox"][2] for l in lines):
                splits.append(mid)
        groups={}
        for line in lines:
            col=sum(line["bbox"][0]>split for split in splits)
            groups.setdefault(col,[]).append(line)
        complex_layout |= len(groups)>1
        for group in groups.values():
            rect=(min(l["bbox"][0] for l in group),min(l["bbox"][1] for l in group),
                  max(l["bbox"][2] for l in group),max(l["bbox"][3] for l in group))
            text="\n".join("".join(s["text"] for s in l["spans"]) for l in group).strip()
            if text: blocks.append((*rect,text,0,0))
    return blocks,complex_layout

def reading_order(blocks, width, height):
    """Recursively split text regions at whitespace gutters, preserving spanning headings."""
    def gaps(items, axis):
        intervals=sorted((b[axis],b[axis+2]) for b in items)
        end=intervals[0][1]
        result=[]
        for start,stop in intervals[1:]:
            if start>end: result.append((end,start))
            end=max(end,stop)
        return result
    def order(items):
        if len(items)<2: return items
        for lo,hi in sorted(gaps(items,0),key=lambda g:g[1]-g[0],reverse=True):
            if hi-lo < width*.035: continue
            left=[b for b in items if b[2]<=lo]
            right=[b for b in items if b[0]>=hi]
            if not left or not right: continue
            overlap=min(max(b[3] for b in left),max(b[3] for b in right))-max(min(b[1] for b in left),min(b[1] for b in right))
            if overlap>0: return order(left)+order(right)
        for lo,hi in sorted(gaps(items,1),key=lambda g:g[1]-g[0],reverse=True):
            if hi-lo < height*.008: continue
            top=[b for b in items if b[3]<=lo]
            bottom=[b for b in items if b[1]>=hi]
            if top and bottom: return order(top)+order(bottom)
        return sorted(items,key=lambda b:(round(b[1]/4),b[0]))
    return order(list(blocks))

def table_grid(table, page, box_fn, width, height):
    rects=[tuple(r) for r in table.cells if r]
    if not rects: return [], [], [], 1
    def boundaries(values):
        result=[]
        for value in sorted(values):
            if not result or value-result[-1]>2: result.append(value)
        return result
    xs=boundaries([v for r in rects for v in (r[0],r[2])])
    ys=boundaries([v for r in rects for v in (r[1],r[3])])
    if len(xs)<2 or len(ys)<2: return [], [], [], 1
    rows=[["" for _ in range(len(xs)-1)] for _ in range(len(ys)-1)]
    cells=[]
    nearest=lambda values,x:min(range(len(values)),key=lambda i:abs(values[i]-x))
    for rect in rects:
        c0,c1=nearest(xs,rect[0]),nearest(xs,rect[2])
        r0,r1=nearest(ys,rect[1]),nearest(ys,rect[3])
        if c1<=c0 or r1<=r0: continue
        try: text=(page.crop(rect).extract_text() or "").strip()
        except ValueError: text=""
        cells.append({"row":r0,"col":c0,"row_span":r1-r0,"col_span":c1-c0,"text":text,"bbox":box_fn(rect,width,height)})
        for r in range(r0,r1):
            for c in range(c0,c1): rows[r][c]=text
    header_rows=1
    if any(c["row"]==0 and c["col_span"]>1 for c in cells) and len(rows)>2:
        header_rows=2
    header=[]
    for col in range(len(rows[0])):
        labels=list(dict.fromkeys(rows[r][col] for r in range(header_rows) if rows[r][col]))
        header.append(" / ".join(labels))
    return rows,cells,header,header_rows
