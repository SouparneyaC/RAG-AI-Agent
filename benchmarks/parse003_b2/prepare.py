"""Freeze complete page OCR from B1 or reproduce its exact adapters."""
import csv,hashlib,json,re,subprocess,sys,time,shutil
from pathlib import Path
from PIL import Image
HERE=Path(__file__).resolve().parent
LOCAL=HERE/'local'
B1=HERE.parent/'parse003_b1'
sys.path.insert(0,str(B1))
from worker import make
PDFS={'development':Path.home()/'Downloads/RESEARCH_PAPERS/AGARWAL-MandatoryPortfolioDisclosure-2015.pdf','heldout':Path.home()/'Downloads/RESEARCH_PAPERS/w25882.pdf'}
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def save(path,data):path.write_text(json.dumps(data,ensure_ascii=False,indent=2))
def render(doc,page,dpi,rot):
    d=LOCAL/'inputs';d.mkdir(exist_ok=True)
    base=d/f'{doc}-p{page}-{dpi}-0'
    raw=base.with_suffix('.png')
    t=time.perf_counter()
    if not raw.exists():
        subprocess.run(['pdftoppm','-f',str(page),'-l',str(page),'-r',str(dpi),'-singlefile','-png',str(PDFS[doc]),str(base)],check=True,timeout=60)
    if rot:
        path=d/f'{doc}-p{page}-{dpi}-{rot}.png'
        if not path.exists():Image.open(raw).rotate(-rot,expand=True).save(path)
    else:path=raw
    return path,time.perf_counter()-t
def main():
    refs=json.loads((LOCAL/'reference.json').read_text());hold=json.loads((LOCAL/'heldout_reference.json').read_text())
    assert sha(PDFS['development'])==refs['document_sha256']
    assert sha(PDFS['heldout'])==hold['document_sha256']
    cases=[('development',int(p),r['orientation']) for p,r in refs['regions'].items()]+[('heldout',hold['page'],hold['orientation'])]
    manifest=[]
    d=LOCAL/'tokens';d.mkdir(exist_ok=True)
    for engine,dpi in [('tess3',300),('rapid',150)]:
        model=make(engine)
        for doc,p,rot in cases:
            key=f'{doc}-p{p}-{engine}-{dpi}-{rot}'
            target=d/f'{key}.json'
            cache=B1/'local/results'/f'{engine}-p{p}-{dpi}-{rot}-main-0.json'
            if not target.exists():
                if doc=='development' and cache.exists():
                    data=json.loads(cache.read_text())
                    image=B1/data['path'];data['path']=str(image.resolve());data['cached_sha256']=sha(cache)
                else:
                    image,render_s=render(doc,p,dpi,rot)
                    t=time.perf_counter();words,rss=model(image);elapsed=time.perf_counter()-t
                    data=dict(page=p,dpi=dpi,rotation=rot,size=list(Image.open(image).size),path=str(image.resolve()),render_seconds=render_s,inference_seconds=elapsed,words=words,child_peak_mib=rss,engine=engine)
                data.update(document=doc,document_sha256=sha(PDFS[doc]),image_sha256=sha(Path(data['path'])))
                save(target,data)
            data=json.loads(target.read_text())
            manifest.append(dict(document=doc,page=p,condition='diagnostic',engine=engine,rotation=rot,token_file=str(target.relative_to(HERE)),sha256=sha(target),image_sha256=data['image_sha256'],cached=bool(data.get('cached_sha256'))))
            print(key,'cached' if data.get('cached_sha256') else 'new',flush=True)
            if engine!='tess3':continue
            auto=LOCAL/'tokens'/f'{doc}-p{p}-auto.json'
            if not auto.exists():
                image,render_s=render(doc,p,300,0)
                t=time.perf_counter()
                osd=subprocess.run(['tesseract',str(image),'stdout','--psm','0','-l','osd'],capture_output=True,text=True,timeout=60)
                elapsed=time.perf_counter()-t
                match=re.search(r'Rotate:\s*(\d+)',osd.stdout);conf=re.search(r'Orientation confidence:\s*([\d.]+)',osd.stdout)
                angle=int(match[1]) if match else None
                if angle==rot:
                    a=dict(data)
                elif angle is not None:
                    im,rs=render(doc,p,300,angle);t=time.perf_counter();words,rss=model(im)
                    a=dict(page=p,dpi=300,rotation=angle,size=list(Image.open(im).size),path=str(im.resolve()),render_seconds=rs,inference_seconds=time.perf_counter()-t,words=words,child_peak_mib=rss,engine=engine,document=doc,document_sha256=sha(PDFS[doc]),image_sha256=sha(im))
                else:a=dict(document=doc,page=p,engine=engine,document_sha256=sha(PDFS[doc]),rotation=None,words=[],path=str(image.resolve()),size=list(Image.open(image).size),image_sha256=sha(image),inference_seconds=0,render_seconds=render_s)
                a.update(osd_seconds=elapsed,osd_angle=angle,osd_confidence=float(conf[1]) if conf else None,osd_error=osd.returncode)
                save(auto,a)
            data=json.loads(auto.read_text())
            manifest.append(dict(document=doc,page=p,condition='automatic',engine=engine,rotation=data['rotation'],token_file=str(auto.relative_to(HERE)),sha256=sha(auto),image_sha256=data['image_sha256'],cached=bool(data.get('cached_sha256'))))
    save(LOCAL/'input_manifest.json',manifest)
    (HERE/'input_manifest.sha256').write_text(sha(LOCAL/'input_manifest.json')+'  '+str((LOCAL/'input_manifest.json').relative_to(HERE.parent.parent))+'\n')
if __name__=='__main__':main()
