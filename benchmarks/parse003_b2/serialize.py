"""Compare serializers over identical reconstructed cell rows using the production splitter."""
import json,re,sys,collections
from pathlib import Path
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local';ROOT=HERE.parent.parent
sys.path.insert(0,str(ROOT))
from data_loader import splitter
from llama_index.core.utils import get_tokenizer
import importlib.util
spec=importlib.util.spec_from_file_location('original',HERE.parent/'parse002/run.py');original=importlib.util.module_from_spec(spec);spec.loader.exec_module(original)
from evaluate import assess,write_csv
TOK=get_tokenizer()

def header(grid):
    return f"Table {grid['table']}"+('—Continued' if grid.get('continued') else '')+'\n'+grid.get('title','')
def cell_value(c):
    if c['status']=='intentional_blank':return '[intentional blank]'
    if c['coefficient'] is None:return f"[{c['status']}]"
    return c['coefficient']+c['stars']+(f" ({c['statistic']})" if c['statistic'] is not None else '')
def row_groups(grid):
    rows=collections.defaultdict(list)
    for c in grid['cells']:rows[c['row_index']].append(c)
    return [sorted(v,key=lambda c:c['column_index']) for v in rows.values()]
def panel_line(grid,panel):
    if not panel:return ''
    return next((line for line in grid.get('lines',[]) if re.match(r'^Panel\s+'+re.escape(panel)+r'\b',line,re.I)),f'Panel {panel}')
def serializations(grid,style):
    """Return passages and exact evidence fragments required for each cell."""
    head=header(grid);units=[];evidence={}
    rows=row_groups(grid)
    if style=='plain':
        # Plain table transcript, without synthesized row/model or continuation bindings.
        unit=head+'\n'+'\n'.join(grid.get('lines',[]));units=[unit]
        for row in rows:
            for c in row:
                h=' '.join(c['header_path']);v=cell_value(c)
                terms=[f"Table {c['table']}",c['row'],c['group'],panel_line(grid,c['panel']),h,v]
                # OCR transcript has statistic on a separate row; require both literal values.
                if c['coefficient'] is not None:terms[-1]=c['coefficient']+c['stars'];terms.append(f"({c['statistic']})" if c['statistic'] is not None else '')
                evidence[(c['row_index'],c['column_index'])]=[t for t in terms if t]
        return units,evidence
    if style in ('markdown','fixed_plain'):
        # Aggregate consecutive rows sharing panel/header geometry.
        groups=[]
        for row in rows:
            sig=(row[0]['panel'],tuple(tuple(c['header_path']) for c in row),tuple(c['model'] for c in row))
            if not groups or groups[-1][0]!=sig:groups.append((sig,[]))
            groups[-1][1].append(row)
        for sig,rr in groups:
            p=panel_line(grid,sig[0]);labels=[f"({c['model']}) "+' '.join(c['header_path']) for c in rr[0]]
            if style=='markdown':
                column='| Group | Row | '+' | '.join(labels)+' |'
                lines=[head,p,column,'| '+' | '.join(['---']*(2+len(labels)))+' |']
            else:
                column='    '.join(labels)
                lines=[head,p,column]
            for row in rr:
                sep=' | ' if style=='markdown' else '    '
                line=sep.join([row[0]['group'],row[0]['row'],*(cell_value(c) for c in row)])
                if style=='markdown':line='| '+line+' |'
                lines.append(line)
                for c in row:evidence[(c['row_index'],c['column_index'])]=[head.splitlines()[0],p,column,line]
            units.append('\n'.join(lines))
    else:
        for row in rows:
            p=panel_line(grid,row[0]['panel'])
            if style=='row':
                context='\n'.join([head,p,'Group '+row[0]['group'],'Row '+row[0]['row']])
                lines=[f"Model ({c['model']}) {' '.join(c['header_path'])}: {cell_value(c)}; pages {','.join(map(str,c['pages']))}" for c in row]
                unit=context+'\n'+'\n'.join(lines)
                for c,line in zip(row,lines):evidence[(c['row_index'],c['column_index'])]=[head.splitlines()[0],p,'Group '+row[0]['group'],'Row '+row[0]['row'],line]
            else:
                obj=dict(table=head.splitlines()[0],title=grid.get('title',''),panel=p,group=row[0]['group'],row=row[0]['row'],cells=[dict(model=c['model'],header=c['header_path'],value=cell_value(c),pages=c['pages']) for c in row])
                unit=json.dumps(obj,ensure_ascii=False,separators=(',',':'))
                for c,cell in zip(row,obj['cells']):evidence[(c['row_index'],c['column_index'])]=[json.dumps({'table':obj['table']},ensure_ascii=False,separators=(',',':'))[1:-1],json.dumps({'panel':p},ensure_ascii=False,separators=(',',':'))[1:-1],json.dumps({'group':obj['group']},ensure_ascii=False,separators=(',',':'))[1:-1],json.dumps({'row':obj['row']},ensure_ascii=False,separators=(',',':'))[1:-1],json.dumps(cell,ensure_ascii=False,separators=(',',':'))]
            units.append(unit)
    return units,evidence

def main():
    refs=original.frozen_reference()['cases'];table_refs=[r for r in refs if r['kind'] in ('table','rotated','blank')]
    baseline=json.loads((LOCAL/'baseline.json').read_text())
    original_rows=[];base_checks={}
    for stage in ('raw','chunks'):
        pages=[[p['text']] if stage=='raw' else p['chunks'] for p in baseline['pages']]
        for r in refs:
            s=original.score_case(r,pages);base_checks[(stage,r['id'])]=s['complete']
            original_rows.append(dict(method='native',engine='native',condition='automatic',style='plain',stage=stage,id=r['id'],kind=r['kind'],complete=s['complete'],regression=False))
    metrics=[];continuations=[];split=[]
    split_ref=json.loads((LOCAL/'reference.json').read_text())['split_row']
    for f in sorted((LOCAL/'predictions').glob('development-*-main-0.json')):
        grids=json.loads(f.read_text());method,engine,condition=f.name.split('-')[1:4];cells=[c for g in grids for c in g['cells']]
        scores=assess(table_refs,cells);passed=[r for r in scores if r['complete']]
        # Exact split-row pairing is separate from continuation anchor evidence.
        found=[c for c in cells if c['table']==split_ref['table'] and c['panel']==split_ref['panel'] and c['row']==split_ref['row'] and c['pages'][0]==split_ref['first_page']]
        split.append(dict(method=method,engine=engine,condition=condition,passed=sum(any(c['model']==m and c['coefficient']==v and c['stars']==a and c['statistic']==s and c['pages']==[split_ref['first_page'],split_ref['next_page']] for c in found) for m,v,a,s in zip(split_ref['models'],split_ref['coefficients'],split_ref['stars'],split_ref['statistics'])),total=4))
        for style in ('plain','fixed_plain','markdown','row','json'):
            raw_by_page={};chunks_by_page={};evidence={}
            for g in grids:
                units,ev=serializations(g,style)
                chunks=[chunk for unit in units if unit.strip() for chunk in splitter.split_text(unit)]
                raw_by_page[g['page']]=units;chunks_by_page[g['page']]=chunks
                evidence.update({(g['page'],*key):v for key,v in ev.items()})
            for stage,by_page in [('raw',raw_by_page),('chunks',chunks_by_page)]:
                count=collections.Counter()
                # Retention joins only structurally correct predictions with exact serialized evidence.
                for s in passed:
                    c=s['observed'];pieces=evidence.get((c['pages'][0],c['row_index'],c['column_index']),[])
                    units=by_page.get(c['pages'][0],[])
                    retained=bool(pieces) and any(all(original.has(u,v) for v in pieces if v) for u in units)
                    # Plain text cannot prove geometry for sparse or duplicate numeric rows; also require original strict cell check.
                    if style=='plain':
                        retained=retained and original.score_case(s['expected'],[by_page.get(p,[]) for p in range(1,46)])['complete']
                    count[s['kind']]+=retained
                for kind in ('table','rotated','blank'):
                    metrics.append(dict(method=method,engine=engine,condition=condition,style=style,stage=stage,kind=kind,complete_before=sum(s['kind']==kind for s in passed),retained=count[kind],total=sum(r['kind']==kind for r in table_refs),tokens=sum(len(TOK(u)) for units in by_page.values() for u in units),chunks=sum(len(units) for units in by_page.values())))
                # Original checks with unchanged native pages outside the experimental table page set.
                pages=[by_page.get(p['page'],[p['text']] if stage=='raw' else p['chunks']) for p in baseline['pages']]
                for r in refs:
                    s=original.score_case(r,pages)
                    original_rows.append(dict(method=method,engine=engine,condition=condition,style=style,stage=stage,id=r['id'],kind=r['kind'],complete=s['complete'],regression=base_checks[(stage,r['id'])] and not s['complete']))
                    if r['kind']=='continuation':continuations.append(dict(method=method,engine=engine,condition=condition,style=style,stage=stage,id=r['id'],passed=s['complete']))
    write_csv(HERE/'serialization.csv',metrics);write_csv(HERE/'continuations.csv',continuations);write_csv(HERE/'split_rows.csv',split)
    write_csv(HERE/'original_checks.csv',original_rows)
    summary=[]
    group=collections.defaultdict(list)
    for r in original_rows:group[tuple(r[k] for k in ('method','engine','condition','style','stage','kind'))].append(r)
    for key,g in group.items():summary.append(dict(zip(('method','engine','condition','style','stage','kind'),key),passed=sum(r['complete'] for r in g),total=len(g),regressions=sum(r['regression'] for r in g)))
    write_csv(HERE/'original_summary.csv',summary)
if __name__=='__main__':main()
