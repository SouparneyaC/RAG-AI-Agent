"""Create candidate boundary inputs; reference reading is restricted to diagnostic region projection."""
import json
from pathlib import Path
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'
def main():
    ref=json.loads((LOCAL/'reference.json').read_text());hold=json.loads((LOCAL/'heldout_reference.json').read_text())
    output={f'development-{p}-diagnostic':[v['bbox']] for p,v in ref['regions'].items()}
    output[f"heldout-{hold['page']}-diagnostic"]=[hold['bbox']]
    for f in (LOCAL/'learned').glob('detection-*-main-0.json'):
        r=json.loads(f.read_text())
        boxes=[v['bbox'] for v in r['boxes'] if v['label'] in ('table','table rotated')]
        if not boxes:continue
        # Merge disjoint detections only within the page's overall predicted extent.
        # This is a page-level table envelope; multiple tables may be erroneously merged.
        box=[max(0,min(b[0] for b in boxes)),max(0,min(b[1] for b in boxes)),min(1,max(b[2] for b in boxes)),min(1,max(b[3] for b in boxes))]
        output[f"{r['document']}-{r['page']}-automatic"]=[box]
    (LOCAL/'region_inputs.json').write_text(json.dumps(output,indent=2))
if __name__=='__main__':main()
