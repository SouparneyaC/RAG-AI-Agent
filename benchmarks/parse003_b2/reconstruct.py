"""Run fixed-token reconstruction. Reads projected region inputs, never references."""
import argparse,csv,hashlib,json,time,resource
from pathlib import Path
from PIL import Image
from geometry import make_grid
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'

def learned_structure(document,page,condition,repeat='main',iteration=0):
    f=LOCAL/'learned'/f'structure-{document}-{page}-{condition}-{repeat}-{iteration}.json'
    if not f.exists():return None
    data=json.loads(f.read_text())
    if data['error']:return None
    rows=sorted([x['bbox'] for x in data['boxes'] if x['label']=='table row'],key=lambda b:(b[1]+b[3])/2)
    columns=sorted([x['bbox'] for x in data['boxes'] if x['label']=='table column'],key=lambda b:(b[0]+b[2])/2)
    if not rows or not columns:return None
    return dict(rows=rows,columns=columns,headers=[x for x in data['boxes'] if 'header' in x['label']],spanning=[x for x in data['boxes'] if 'spanning' in x['label']],confidence=min(x['confidence'] for x in data['boxes']),seconds=data['seconds'])

def link_continuations(grids):
    for first,next_grid in zip(grids,grids[1:]):
        if next_grid['page']!=first['page']+1 or not first['table'] or first['table']!=next_grid['table'] or not next_grid['continued']:continue
        first['linked_next_page']=next_grid['page']
        # Only an immediately preceding last labeled coefficient row can receive the next page's leading orphan statistics.
        if not first['cells'] or not next_grid['orphans']:continue
        last_index=max(c['row_index'] for c in first['cells'])
        row=[c for c in first['cells'] if c['row_index']==last_index and c['coefficient'] is not None]
        orphan=next_grid['orphans'][0]
        if not row or any(c['statistic'] is not None for c in row) or orphan['panel']!=row[0]['panel']:continue
        if [c['model'] for c in row]!=orphan['models'] or any(s is None for s in orphan['statistics']):continue
        for c,s,boxes in zip(row,orphan['statistics'],orphan['source_boxes']):
            c['statistic']=s;c['pages'].append(next_grid['page']);c['source_boxes'].extend(boxes)
            c['statistic_type']=first['statistic_type'];c['warnings']=[w for w in c['warnings'] if w!='statistic not paired'];c['warnings'].append('statistic joined from adjacent page')
def blank_checker(data):
    im=Image.open(data['path']).convert('L')
    def check(box):
        # Inspect interior pixels for absence of ink, excluding border fringes.
        x0,y0,x1,y1=box
        x0+=.003;x1-=.003;y0+=.0005;y1-=.0005
        if x1<=x0 or y1<=y0:return False
        crop=im.crop((int(x0*im.width),int(y0*im.height),int(x1*im.width),int(y1*im.height)))
        hist=crop.histogram();return sum(hist[:160])/max(1,crop.width*crop.height)<.002
    return check
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--document',choices=['development','heldout'],default='development');ap.add_argument('--repeat',default='main');ap.add_argument('--only',type=int);ap.add_argument('--warm',type=int,default=1);args=ap.parse_args()
    manifest=json.loads((LOCAL/'input_manifest.json').read_text());bounds=json.loads((LOCAL/'region_inputs.json').read_text())
    out=LOCAL/'predictions';out.mkdir(exist_ok=True)
    for method in ['geometry','transformer','camelot']:
        for engine,condition in [('tess3','diagnostic'),('rapid','diagnostic'),('tess3','automatic')]:
            if method=='camelot' and args.document=='heldout':continue
            tasks=sorted([m for m in manifest if m['document']==args.document and m['engine']==engine and m['condition']==condition and (not args.only or m['page']==args.only)],key=lambda x:x['page'])
            for n in range(args.warm):
                grids=[];previous=None
                for m in tasks:
                    f=HERE/m['token_file'];assert hashlib.sha256(f.read_bytes()).hexdigest()==m['sha256']
                    data=json.loads(f.read_text())
                    assert hashlib.sha256(Path(data['path']).read_bytes()).hexdigest()==m['image_sha256']
                    regions=bounds.get(f"{m['document']}-{m['page']}-{condition}",[])
                    learned=learned_structure(m['document'],m['page'],condition) if method=='transformer' else None
                    if method=='camelot':
                        path=LOCAL/'camelot'/f"{m['document']}-{m['page']}-{engine}-{condition}.json"
                        if path.exists():
                            payload=json.loads(path.read_text());learned=payload['grid']
                            if learned:learned['seconds']=payload['seconds']
                    t=time.perf_counter()
                    if not regions or data['rotation'] is None or (method in ('transformer','camelot') and learned is None):
                        grid=dict(page=m['page'],document=m['document'],table='',continued=False,cells=[],orphans=[],lines=[],error='missing detection/orientation/structure')
                    else:
                        grid=make_grid(data,regions[0],method,previous,learned,blank_checker(data));grid['error']=''
                    grid.update(engine=engine,condition=condition,method=method,reconstruction_seconds=time.perf_counter()-t,ocr_seconds=data.get('inference_seconds',0),render_seconds=data.get('render_seconds',0),orientation_seconds=data.get('osd_seconds',0),structure_seconds=learned['seconds'] if learned else 0,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20)
                    grids.append(grid);previous=grid
                link_continuations(grids)
                path=out/f'{args.document}-{method}-{engine}-{condition}-{args.repeat}-{n}.json'
                path.write_text(json.dumps(grids,ensure_ascii=False))
                print(path.name,len(grids),sum(len(g['cells']) for g in grids),flush=True)
if __name__=='__main__':main()
