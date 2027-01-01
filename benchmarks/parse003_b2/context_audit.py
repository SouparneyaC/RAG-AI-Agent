"""Independently count contextual evidence in serialized passages."""
import json,collections
from pathlib import Path
from serialize import serializations,cell_value,panel_line,splitter,original,TOK
from evaluate import write_csv
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'
def main():
    rows=[];details=json.loads((LOCAL/'evaluation.json').read_text())
    write_csv(HERE/'per_case.csv',[{k:v for k,v in r.items() if k not in ('expected','observed')} for r in details])
    for f in (LOCAL/'predictions').glob('development-*-main-0.json'):
        method,engine,condition=f.name.split('-')[1:4];grids=json.loads(f.read_text())
        for style in ('plain','fixed_plain','markdown','row','json'):
            for stage in ('raw','chunks'):
                counters=collections.Counter()
                for g in grids:
                    units,ev=serializations(g,style)
                    if stage=='chunks':units=[c for u in units if u.strip() for c in splitter.split_text(u)]
                    for c in g['cells']:
                        if c['coefficient'] is None:continue
                        counters['observed']+=1
                        header=json.dumps(c['header_path'],ensure_ascii=False,separators=(',',':')) if style=='json' and c['header_path'] else ' '.join(c['header_path'])
                        panel=panel_line(g,c['panel'])
                        table=f"Table {c['table']}"
                        row=c['row'];coeff=c['coefficient']+c['stars']
                        candidates=[u for u in units if original.has(u,coeff) and original.has(u,row)]
                        # Conditional text evidence, not a structural score.
                        if header:
                            counters['header_total']+=1
                            counters['header_retained']+=any(original.has(u,header) for u in candidates)
                        if c['table'] and c['panel']:
                            counters['context_total']+=1
                            counters['context_retained']+=any(original.has(u,table) and original.has(u,panel) for u in candidates)
                        if c['statistic'] is not None:
                            counters['pair_total']+=1
                            counters['pair_retained']+=any(original.has(u,'('+c['statistic']+')') for u in candidates)
                rows.append(dict(method=method,engine=engine,condition=condition,style=style,stage=stage,**counters))
    write_csv(HERE/'context_retention.csv',rows)
    baseline=json.loads((LOCAL/'baseline.json').read_text())
    refs=original.frozen_reference()['cases'];aggregated=[]
    prior=list(__import__('csv').DictReader((HERE.parent/'parse002/summary.csv').open()))
    for stage in ('raw','chunks'):
        pages=[[p['text']] if stage=='raw' else p['chunks'] for p in baseline['pages']]
        groups=collections.defaultdict(list)
        for r in refs:groups[r['kind']].append(original.score_case(r,pages))
        for kind,g in groups.items():
            for metric in ('complete','numerical','row','column'):
                if metric not in g[0]:continue
                passed=sum(bool(s[metric]) for s in g)
                old=next((s for s in prior if s['mode']=='automatic' and s['stage']==stage and s['kind']==kind and s['metric']==metric),None)
                if old:aggregated.append(dict(stage=stage,kind=kind,metric=metric,passed=passed,total=len(g),prior_passed=old['passed'],matches_prior=passed==int(old['passed'])))
    write_csv(HERE/'baseline_comparison.csv',aggregated)
if __name__=='__main__':main()
