"""Local Table Transformer detection and structure boxes. No reference values."""
import argparse,json,os,time,resource
from pathlib import Path
from PIL import Image
import torch
from transformers import AutoImageProcessor,TableTransformerForObjectDetection
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'
torch.set_num_threads(4)
torch.set_num_interop_threads(1)

def load(kind):
    model_name='table-transformer-detection' if kind=='detection' else 'table-transformer-structure-recognition-v1.1-all'
    path=LOCAL/'models'/model_name
    start=time.perf_counter()
    processor=AutoImageProcessor.from_pretrained(path,local_files_only=True)
    model=TableTransformerForObjectDetection.from_pretrained(path,local_files_only=True).eval().to('cpu')
    return processor,model,time.perf_counter()-start

def infer(image,processor,model):
    start=time.perf_counter()
    with torch.inference_mode():
        if set(processor.size)=={'longest_edge'}:
            # HF checkpoint specifies only max side; this processor release
            # rejects that dictionary. Preserve aspect ratio explicitly.
            factor=processor.size['longest_edge']/max(image.size)
            resized=image.resize(tuple(max(1,round(n*factor)) for n in image.size),Image.Resampling.BILINEAR)
            inputs=processor(images=resized,do_resize=False,return_tensors='pt')
        else:
            inputs=processor(images=image,return_tensors='pt')
        raw=model(**inputs)
        result=processor.post_process_object_detection(raw,threshold=.5,target_sizes=torch.tensor([[image.height,image.width]]))[0]
    boxes=[]
    for score,label,box in zip(result['scores'],result['labels'],result['boxes']):
        boxes.append(dict(label=model.config.id2label[int(label)],confidence=float(score),bbox=[float(x) for x in box]))
    return boxes,time.perf_counter()-start

def main():
    ap=argparse.ArgumentParser();ap.add_argument('kind',choices=['detection','structure']);ap.add_argument('--repeat',default='main');ap.add_argument('--only',type=int);ap.add_argument('--warm',type=int,default=1);args=ap.parse_args()
    manifest=json.loads((LOCAL/'input_manifest.json').read_text())
    tasks=[]
    if args.kind=='detection':
        tasks=[(m,None) for m in manifest if m['condition']=='automatic']
    else:
        regions=json.loads((LOCAL/'region_inputs.json').read_text())
        tasks=[(m,region) for m in manifest if m['engine']=='tess3' for region in regions.get(f"{m['document']}-{m['page']}-{m['condition']}",[])]
    if args.only:tasks=[(m,r) for m,r in tasks if m['page']==args.only and m['document']=='development' and m['condition']=='diagnostic']
    processor,model,init=load(args.kind);print('init',args.kind,init,flush=True)
    out=LOCAL/'learned';out.mkdir(exist_ok=True)
    for m,region in tasks:
        d=json.loads((HERE/m['token_file']).read_text())
        if d['rotation'] is None:continue
        img=Image.open(d['path']).convert('RGB');W,H=img.size
        crop=(0,0,W,H) if region is None else tuple(round(v*(W if i%2==0 else H)) for i,v in enumerate(region))
        im=img.crop(crop)
        for i in range(args.warm):
            name=f"{args.kind}-{m['document']}-{m['page']}-{m['condition']}-{args.repeat}-{i}"
            f=out/f'{name}.json'
            if f.exists():continue
            error=''
            try:boxes,elapsed=infer(im,processor,model)
            except Exception as exc:boxes=[];elapsed=0;error=f'{type(exc).__name__}: {str(exc)[:200]}'
            for b in boxes:
                x0,y0,x1,y1=b['bbox'];b['bbox']=[(x0+crop[0])/W,(y0+crop[1])/H,(x1+crop[0])/W,(y1+crop[1])/H]
            payload=dict(document=m['document'],page=m['page'],condition=m['condition'],engine=m['engine'],kind=args.kind,region=region,boxes=boxes,init_seconds=init,seconds=elapsed,peak_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20,error=error,repeat=args.repeat,iteration=i)
            f.write_text(json.dumps(payload));print(name,len(boxes),round(elapsed,2),error,flush=True)
if __name__=='__main__':main()
