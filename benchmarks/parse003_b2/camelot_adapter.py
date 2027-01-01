"""Camelot Network grid inference over frozen OCR boxes through its parser API."""
import json,time
from pathlib import Path
from camelot.parsers.network import Network
from pdfminer.layout import LTTextLineHorizontal,LTAnno
from geometry import normalize_page,inside,line_rows,text,union
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'
def grid(data,region):
    # Use original page aspect at a 720-point maximum side; PDFMiner origin is bottom-left.
    w,h=data['size'];scale=720/max(w,h);W=w*scale;H=h*scale
    def pdfbox(b):return (b[0]*W,(1-b[3])*H,b[2]*W,(1-b[1])*H)
    words=[w for w in normalize_page(data) if inside(w,region)]
    tls=[]
    for row in line_rows(words):
        groups=[]
        for w in row:
            if groups and w['box'][0]-groups[-1][-1]['box'][2]<.012:groups[-1].append(w)
            else:groups.append([w])
        for g in groups:
            line=LTTextLineHorizontal(word_margin=.1)
            line._objs.append(LTAnno(text(g)+'\n'))
            line.set_bbox(pdfbox(union([w['box'] for w in g])))
            tls.append(line)
    b=pdfbox(region);area=','.join(str(x) for x in (b[0],b[3],b[2],b[1]))
    parser=Network(table_areas=[area])
    parser.prepare_page_parse('ocr-page.pdf',None,(W,H),data['page'],[],tls,[],{})
    parser._generate_table_bbox()
    boxes=parser.table_bboxes()
    if not boxes:return None
    cols,rows,_,_=parser._generate_columns_and_rows(boxes[0],None)
    if not cols or not rows:return None
    return dict(columns=[[a/W,region[1],b/W,region[3]] for a,b in cols],rows=[[region[0],1-max(a,b)/H,region[2],1-min(a,b)/H] for a,b in rows],confidence=None)

def main():
    manifest=json.loads((LOCAL/'input_manifest.json').read_text());bounds=json.loads((LOCAL/'region_inputs.json').read_text())
    out=LOCAL/'camelot';out.mkdir(exist_ok=True)
    for m in manifest:
        if m['document']=='heldout':continue
        d=json.loads((HERE/m['token_file']).read_text());r=bounds.get(f"{m['document']}-{m['page']}-{m['condition']}",[])
        f=out/f"{m['document']}-{m['page']}-{m['engine']}-{m['condition']}.json"
        start=time.perf_counter();err=''
        try:g=grid(d,r[0]) if r and d['rotation'] is not None else None
        except Exception as exc:g=None;err=f'{type(exc).__name__}: {str(exc)[:200]}'
        f.write_text(json.dumps(dict(grid=g,error=err,seconds=time.perf_counter()-start)))
        print(f.name, len(g['columns']) if g else 0,err,flush=True)
if __name__=='__main__':main()
