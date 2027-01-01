"""Independent evaluator: no candidate code imports; strict slot identity before values."""
import csv,hashlib,json,re,unicodedata
from pathlib import Path
from collections import defaultdict
HERE=Path(__file__).resolve().parent;LOCAL=HERE/'local'

def label(s):
    s=unicodedata.normalize('NFKC',s or '').translate(str.maketrans({'−':'-','–':'-','—':'-','’':"'",'∗':'*'}))
    return re.sub(r'\s+|-','',s).casefold()

def identity_ref(r):return (r['page'],label(r['table']),label(r.get('panel')),label(r.get('group')),label(r['row']),r['model'])
def identity_cell(c):return (c['pages'][0],label(c['table']),label(c.get('panel')),label(c.get('group')),label(c['row']),c['model'])
def partial(k):return (k[0],k[4],k[5])
def assess(refs,cells):
    used=set();matches={};bykey=defaultdict(list)
    for i,c in enumerate(cells):bykey[identity_cell(c)].append(i)
    for r in refs:
        candidates=[i for i in bykey[identity_ref(r)] if i not in used]
        if len(candidates)==1:
            matches[r['id']]=candidates[0];used.add(candidates[0])
    # Partial matches are diagnostic only; exact identity always has priority.
    for r in refs:
        if r['id'] in matches:continue
        key=partial(identity_ref(r))
        candidates=[i for i,c in enumerate(cells) if i not in used and partial(identity_cell(c))==key]
        if len(candidates)==1:
            matches[r['id']]=candidates[0];used.add(candidates[0])
    result=[]
    for r in refs:
        i=matches.get(r['id']);c=cells[i] if i is not None else None
        isblank=r['kind']=='blank'
        flags={k:False for k in ['numerical','row','model','table_panel','group','header','stars','statistic','statistic_type','complete','blank','provenance']}
        classification='unresolved'
        if c:
            flags['provenance']=c['pages'][0]==r['page']
            flags['numerical']=not isblank and c['coefficient']==r['coefficient']
            flags['row']=label(c['row'])==label(r['row'])
            flags['model']=c['model']==r['model'] and c['column_index']==r['model']
            flags['table_panel']=(label(c['table']),label(c['panel']))==(label(r['table']),label(r.get('panel')))
            flags['group']=label(c['group'])==label(r.get('group'))
            expected=r['column']
            flags['header']=(flags['model'] if expected==f"Model {r['model']}" else label(' '.join(c['header_path']))==label(expected))
            flags['stars']=c['stars']==r['stars']
            flags['statistic']=c['statistic']==r['statistic']
            flags['statistic_type']=r.get('statistic_type') is None or c['statistic_type']==r['statistic_type']
            context=all(flags[k] for k in ('provenance','row','model','table_panel','group','header'))
            flags['blank']=isblank and context and c['status']=='intentional_blank' and c['coefficient'] is None and c['statistic'] is None
            flags['complete']=flags['blank'] if isblank else context and all(flags[k] for k in ('numerical','stars','statistic','statistic_type')) and c['status']=='observed'
            if flags['complete']:classification='complete'
            elif c['status'] in ('observed','intentional_blank'):
                # Incorrect assertions include a claimed value with wrong identity/association or a blank asserted in a nonblank slot.
                classification='incorrect' if (c['coefficient'] is not None or c['status']=='intentional_blank') and (not isblank or c['coefficient'] is not None or c['status']=='intentional_blank') else 'unresolved'
                if not isblank and flags['numerical'] and flags['stars'] and c['statistic'] is None and r['statistic'] is not None:classification='unresolved'
        # Diagnostic equivalence of the triangular delta glyphs, never used for primary complete scores.
        glyph_header=bool(c) and (flags['header'] or label(' '.join(c['header_path'])).replace('∆','δ').replace('△','δ')==label(r['column']).replace('∆','δ').replace('△','δ'))
        glyph_complete=bool(c) and glyph_header and all(flags[k] for k in ('provenance','row','model','table_panel','group')) and ((c['status']=='intentional_blank' and c['coefficient'] is None and c['statistic'] is None) if isblank else all(flags[k] for k in ('numerical','stars','statistic','statistic_type')) and c['status']=='observed')
        value_wrong=bool(c) and c['coefficient'] is not None and c['coefficient']!=r['coefficient']
        pair_wrong=bool(c) and c['statistic'] is not None and c['statistic']!=r['statistic']
        identity_wrong=bool(c) and any(not flags[k] for k in ('provenance','row','model','table_panel','group'))
        result.append(dict(id=r['id'],kind=r['kind'],page=r['page'],classification=classification,**flags,header_glyph_equivalent=glyph_header,complete_glyph_equivalent=glyph_complete,value_wrong=value_wrong,pair_wrong=pair_wrong,identity_wrong=identity_wrong,matched_index=i,expected=r,observed=c))
    return result
def write_csv(f,rows):
    if not rows:return
    with f.open('w',newline='') as o:
        w=csv.DictWriter(o,fieldnames=list(dict.fromkeys(k for r in rows for k in r)),lineterminator='\n');w.writeheader();w.writerows(rows)
def checks():
    for f in (HERE/'reference.sha256',HERE/'heldout_reference.sha256',HERE/'protocol.sha256',HERE.parent/'parse002/reference.sha256',HERE.parent/'parse003_b1/reference.sha256'):
        digest,path=f.read_text().split(maxsplit=1);assert hashlib.sha256((HERE.parent.parent/path.strip()).read_bytes()).hexdigest()==digest
def main():
    checks(); refs=json.loads((HERE.parent/'parse002/reference.json').read_text())['cases'];hold=json.loads((LOCAL/'heldout_reference.json').read_text())['cases']
    all_rows=[];summary=[]
    for f in sorted((LOCAL/'predictions').glob('*-main-0.json')):
        grids=json.loads(f.read_text());doc=grids[0]['document'] if grids else f.name.split('-')[0];method,engine,condition=f.name.split('-')[1:4]
        cases=[r for r in refs if r['kind'] in ('table','rotated','blank')] if doc=='development' else hold
        cells=[c for g in grids for c in g['cells']]
        res=assess(cases,cells)
        for r in res:all_rows.append(dict(document=doc,method=method,engine=engine,condition=condition,**r))
        for kind in sorted(set(r['kind'] for r in res)):
            g=[r for r in res if r['kind']==kind]
            row=dict(document=doc,method=method,engine=engine,condition=condition,kind=kind,total=len(g))
            for metric in ['numerical','row','model','table_panel','group','header','stars','statistic','statistic_type','complete','blank','provenance','header_glyph_equivalent','complete_glyph_equivalent','value_wrong','pair_wrong','identity_wrong']:row[metric]=sum(r[metric] for r in g)
            row.update(incorrect=sum(r['classification']=='incorrect' for r in g),unresolved=sum(r['classification']=='unresolved' for r in g),predicted_cells=len(cells),unmatched_predictions=len(cells)-sum(r['matched_index'] is not None for r in res))
            summary.append(row)
    (LOCAL/'evaluation.json').write_text(json.dumps(all_rows,ensure_ascii=False))
    write_csv(HERE/'aggregated.csv',summary)
    write_csv(LOCAL/'failures.csv',[{k:v for k,v in r.items() if k not in ('expected','observed')} for r in all_rows if not r['complete']])
    checks()
if __name__=='__main__':main()
