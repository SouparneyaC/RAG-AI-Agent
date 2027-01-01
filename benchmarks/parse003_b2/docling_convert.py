"""Convert Docling's own table cells to the shared schema; independent OCR and detection."""
import json,time,hashlib
from pathlib import Path
from geometry import make_grid,union,original_box
from reconstruct import link_continuations
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'
def bbox(b,W,H):
    if b['coord_origin']=='BOTTOMLEFT':return [b['l']/W,1-b['t']/H,b['r']/W,1-b['b']/H]
    return [b['l']/W,b['t']/H,b['r']/W,b['b']/H]
def main():
    pdf=Path.home()/'Downloads/RESEARCH_PAPERS/AGARWAL-MandatoryPortfolioDisclosure-2015.pdf'
    digest=hashlib.sha256(pdf.read_bytes()).hexdigest()
    grids=[];previous=None
    for f in sorted((LOCAL/'docling').glob('p*.json'),key=lambda p:int(p.stem[1:])):
        r=json.loads(f.read_text());doc=r['document'];page=r['page'];start=time.perf_counter()
        grid=dict(page=page,document='development',table='',continued=False,cells=[],orphans=[],lines=[],error='no extracted table')
        if doc.get('tables') and str(page) in doc['pages']:
            size=doc['pages'][str(page)]['size'];W,H=size['width'],size['height']
            all_boxes=[];words=[]
            for t in doc['tables']:
                for prov in t['prov']:
                    if prov['page_no']==page:all_boxes.append(bbox(prov['bbox'],W,H))
                for c in t['data']['table_cells']:
                    if not c.get('bbox') or not c['text'].strip():continue
                    box=bbox(c['bbox'],W,H)
                    lines=c['text'].splitlines()
                    for i,line in enumerate(lines):
                        y0=box[1]+(box[3]-box[1])*i/len(lines);y1=box[1]+(box[3]-box[1])*(i+1)/len(lines)
                        words.append(dict(text=line,confidence=0,box=[box[0],y0,box[2],y1]))
            if all_boxes:
                region=union(all_boxes)
                for t in doc.get('texts',[]):
                    for prov in t.get('prov',[]):
                        if prov['page_no']==page:
                            box=bbox(prov['bbox'],W,H)
                            if box[3]<=region[1]+.03:
                                lines=t['text'].splitlines()
                                for i,line in enumerate(lines):
                                    y0=box[1]+(box[3]-box[1])*i/len(lines);y1=box[1]+(box[3]-box[1])*(i+1)/len(lines)
                                    words.append(dict(text=line,confidence=0,box=[box[0],y0,box[2],y1]))
                data=dict(words=words,size=[1,1],document_sha256=digest,page=page,document='development',rotation=0,engine='docling')
                grid=make_grid(data,region,'docling',previous)
                grid['error']=''
        grid.update(method='docling',engine='docling',condition='automatic',reconstruction_seconds=time.perf_counter()-start,ocr_seconds=None,render_seconds=None,orientation_seconds=None,structure_seconds=r['seconds'],peak_mib=r['peak_mib'],docling_status=r['status'])
        grids.append(grid);previous=grid
    link_continuations(grids)
    out=LOCAL/'predictions';out.mkdir(exist_ok=True)
    (out/'development-docling-docling-automatic-main-0.json').write_text(json.dumps(grids,ensure_ascii=False))
if __name__=='__main__':main()
