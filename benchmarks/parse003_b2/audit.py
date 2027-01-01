"""Public-safe operational, occurrence, orientation and structural audit metrics."""
import csv,json,hashlib,statistics,re
from pathlib import Path
from collections import Counter,defaultdict
from evaluate import write_csv
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'
def main():
    ref=json.loads((LOCAL/'reference.json').read_text());hold=json.loads((LOCAL/'heldout_reference.json').read_text())
    originals=json.loads((HERE.parent/'parse002/reference.json').read_text())['cases']
    refs=[r for r in originals if r['kind'] in ('table','rotated')]
    manifest=json.loads((LOCAL/'input_manifest.json').read_text())
    bounds=json.loads((LOCAL/'region_inputs.json').read_text())
    orientations=[]
    for m in manifest:
        if m['condition']!='automatic':continue
        d=json.loads((HERE/m['token_file']).read_text())
        expected=ref['regions'][str(m['page'])] if m['document']=='development' else hold
        predicted=bounds.get(f"{m['document']}-{m['page']}-automatic",[])
        iou=None
        if predicted and d['rotation']==expected['orientation']:
            a=predicted[0];b=expected['bbox']
            area=lambda x:max(0,x[2]-x[0])*max(0,x[3]-x[1])
            inter=area([max(a[0],b[0]),max(a[1],b[1]),min(a[2],b[2]),min(a[3],b[3])])
            iou=inter/(area(a)+area(b)-inter)
        orientations.append(dict(document=m['document'],page=m['page'],expected_rotation=expected['orientation'],predicted_rotation=d['rotation'],orientation_correct=d['rotation']==expected['orientation'],osd_confidence=d.get('osd_confidence'),orientation_seconds=d.get('osd_seconds'),detected=bool(predicted),iou=iou))
    write_csv(HERE/'orientation.csv',orientations)
    occurrences=[];performance=[];structural=[]
    for f in sorted((LOCAL/'predictions').glob('*.json')):
        grids=json.loads(f.read_text())
        if not grids:continue
        doc,method,engine,condition,repeat,iteration=f.stem.split('-')
        cases=refs if doc=='development' else hold['cases']
        for g in grids:
            performance.append(dict(document=doc,method=method,engine=engine,condition=condition,repeat=repeat,iteration=iteration,page=g['page'],ocr_seconds=g.get('ocr_seconds'),render_seconds=g.get('render_seconds'),orientation_seconds=g.get('orientation_seconds'),structure_seconds=g.get('structure_seconds'),reconstruction_seconds=g.get('reconstruction_seconds'),peak_mib=g.get('peak_mib'),error=g.get('error'),cells=len(g['cells'])))
            if repeat=='main':
                structural.append(dict(document=doc,method=method,engine=engine,condition=condition,page=g['page'],grid_column_headers=sum(v=='structural_grid' for v in g.get('column_decisions',[])),geometry_column_headers=sum(v=='numbered_header' for v in g.get('column_decisions',[])),structural_rows=g.get('structural_rows',0),structural_columns=g.get('structural_columns',0),cells=len(g['cells']),error=g.get('error')))
        if repeat!='main':continue
        for kind in sorted({c['kind'] for c in cases}):
            hits=0;stats=0;total=0;stat_total=0
            for p in sorted({c['page'] for c in cases if c['kind']==kind}):
                expected=[c for c in cases if c['page']==p and c['kind']==kind]
                cells=[c for g in grids if g['page']==p for c in g['cells']]
                a=Counter(c['coefficient'] for c in expected);b=Counter(c['coefficient'] for c in cells if c['coefficient'] is not None)
                x=Counter(c['statistic'] for c in expected if c['statistic'] is not None);y=Counter(c['statistic'] for c in cells if c['statistic'] is not None)
                hits+=sum((a&b).values());stats+=sum((x&y).values());total+=sum(a.values());stat_total+=sum(x.values())
            occurrences.append(dict(document=doc,method=method,engine=engine,condition=condition,kind=kind,coefficient_hits=hits,coefficient_total=total,statistic_hits=stats,statistic_total=stat_total))
    write_csv(HERE/'occurrence.csv',occurrences);write_csv(HERE/'performance.csv',performance);write_csv(HERE/'structure_usage.csv',structural)
    # Raw Docling table-cell text occurrence counts, before shared semantic adapter.
    raw=[]
    for kind in ('table','rotated'):
        coef_hits=stat_hits=total=stat_total=0
        for p in sorted({c['page'] for c in refs if c['kind']==kind}):
            expected=[c for c in refs if c['page']==p and c['kind']==kind]
            f=LOCAL/'docling'/f'p{p}.json'
            d=json.loads(f.read_text())['document'] if f.exists() else {}
            text=' '.join(c['text'] for t in d.get('tables',[]) for c in t['data']['table_cells'])
            stat_tokens=re.findall(r'\(\s*([-+]?\d+\.\d+)\s*\)',text)
            coef_tokens=re.findall(r'[-+]?\d+\.\d+',re.sub(r'\(\s*[-+]?\d+\.\d+\s*\)',' ',text))
            a=Counter(c['coefficient'] for c in expected);b=Counter(coef_tokens)
            x=Counter(c['statistic'] for c in expected);y=Counter(stat_tokens)
            coef_hits+=sum((a&b).values());stat_hits+=sum((x&y).values());total+=sum(a.values());stat_total+=sum(x.values())
        raw.append(dict(kind=kind,coefficient_hits=coef_hits,coefficient_total=total,statistic_hits=stat_hits,statistic_total=stat_total))
    write_csv(HERE/'docling_raw_occurrence.csv',raw)
    profiles=[]
    for kind in ('structure','detection'):
        for f in sorted((LOCAL/'learned').glob(f'{kind}-*.json')):
            r=json.loads(f.read_text())
            profiles.append({k:r[k] for k in ['document','page','condition','kind','init_seconds','seconds','peak_mib','error','repeat','iteration']})
    write_csv(HERE/'learned_performance.csv',profiles)
    detection_times={x['page']:x['seconds'] for x in profiles if x['kind']=='detection' and x['document']=='development'}
    groups=defaultdict(list)
    for x in performance:
        if x['document']=='development' and x['repeat']=='main':groups[(x['method'],x['engine'],x['condition'])].append(x)
    summary=[]
    for key,g in groups.items():
        totals=[sum(float(x[field] or 0) for field in ('ocr_seconds','render_seconds','orientation_seconds','structure_seconds','reconstruction_seconds'))+(detection_times.get(x['page'],0) if x['condition']=='automatic' and x['method']!='docling' else 0) for x in g]
        row=dict(zip(('method','engine','condition'),key),pages=len(g),failed=sum(bool(x['error']) for x in g),median_stage_sum_seconds=statistics.median(totals),min_stage_sum_seconds=min(totals),max_stage_sum_seconds=max(totals),serial_pages_per_second=len(g)/sum(totals))
        for field in ('ocr_seconds','structure_seconds','reconstruction_seconds','render_seconds','orientation_seconds'):
            values=[float(x[field]) for x in g if x[field] is not None]
            row['median_'+field]=statistics.median(values) if values else ''
        row['max_binder_or_docling_rss_mib']=max(x['peak_mib'] for x in g);summary.append(row)
    write_csv(HERE/'performance_summary.csv',summary)
    status=[json.loads(l) for l in (LOCAL/'status.jsonl').read_text().splitlines()]
    write_csv(HERE/'run_status.csv',status)
if __name__=='__main__':main()
