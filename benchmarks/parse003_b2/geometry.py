"""Generic row and column reconstruction, independent of reference annotations."""
import re,statistics,unicodedata,math
from collections import defaultdict
from schema import Cell

def canonical(s):
    return unicodedata.normalize('NFKC',s).translate(str.maketrans({'−':'-','–':'-','—':'-','∗':'*','⋆':'*','’':"'",'…':'...'}))
def compact(s):return re.sub(r'\s+','',canonical(s)).casefold()
COEF=re.compile(r'^([+-]?\d+\.\d+)(\*{0,3})$')
STAT=re.compile(r'^\(([+-]?\d+\.\d+)\)$')
MODEL=re.compile(r'^\((\d+)\)$')
CAPTION=re.compile(r'^\s*Table\s+([A-Z0-9.]+)(?:\s*[-—–]\s*Continued|\s*:\s*(.*))?\s*$',re.I)
PANEL=re.compile(r'^\s*Panel\s+([A-Z])\s*[:.]?',re.I)
def center(box):return ((box[0]+box[2])/2,(box[1]+box[3])/2)
def union(boxes):
    return [min(b[0] for b in boxes),min(b[1] for b in boxes),max(b[2] for b in boxes),max(b[3] for b in boxes)]
def inside(word,box):
    x,y=center(word['box']);return box[0]<=x<=box[2] and box[1]<=y<=box[3]
def text(words):return ' '.join(w['text'] for w in sorted(words,key=lambda w:w['box'][0]))
def line_rows(words):
    if not words:return []
    heights=[w['box'][3]-w['box'][1] for w in words if w['box'][3]>w['box'][1]]
    h=statistics.median(heights) if heights else .01
    rows=[]
    for w in sorted(words,key=lambda w:center(w['box'])[1]):
        y=center(w['box'])[1]
        if rows and abs(y-statistics.median(center(v['box'])[1] for v in rows[-1]))<h*.55:
            rows[-1].append(w)
        else:rows.append([w])
    return [sorted(r,key=lambda w:w['box'][0]) for r in rows]
def normalize_page(data):
    w,h=data['size']
    return [dict(v,box=[v['box'][0]/w,v['box'][1]/h,v['box'][2]/w,v['box'][3]/h],token_id=i) for i,v in enumerate(data['words'])]
def original_box(box,rotation):
    def point(x,y):
        return {0:(x,y),90:(y,1-x),180:(1-x,1-y),270:(1-y,x)}[rotation%360]
    points=[point(x,y) for x in (box[0],box[2]) for y in (box[1],box[3])]
    return [min(x for x,y in points),min(y for x,y in points),max(x for x,y in points),max(y for x,y in points)]
def metadata(words,region,previous):
    above=[w for w in words if region[0]-.02<=center(w['box'])[0]<=region[2]+.02 and center(w['box'])[1]<region[1]+.035]
    lines=[text(r) for r in line_rows(above)]
    matches=[(i,CAPTION.match(s)) for i,s in enumerate(lines) if CAPTION.match(s)]
    if matches:
        i,m=matches[-1];table=m[1].upper()
        tail=lines[i+1:]
        title=(m[2] or ' '.join(tail[:2])) if not re.search('continued',lines[i],re.I) else ''
        if previous and previous.get('table')==table and not title:title=previous.get('title','')
        statistic_type='t-statistic' if re.search(r'\bt\s*[-–]?\s*statistics?\b',canonical(' '.join(tail)),re.I) else None
        if statistic_type is None and previous and previous.get('table')==table:statistic_type=previous.get('statistic_type')
        return dict(table=table,title=title,statistic_type=statistic_type,continued=bool(re.search('continued',lines[i],re.I)))
    return dict(table='',title='',statistic_type=None,continued=False)
def header_models(row):
    hits=[]
    for w in row:
        s=compact(w['text']);m=MODEL.fullmatch(s)
        if m:hits.append((int(m[1]),center(w['box'])[0]))
    if len(hits)>=2 and [n for n,x in hits]==list(range(1,len(hits)+1)):return hits
    # Common unparenthesized consecutive model/portfolio column numbers.
    integers=[(int(w['text']),center(w['box'])[0]) for w in row if re.fullmatch(r'\d+',w['text'])]
    if len(integers)>=3 and [n for n,x in integers]==list(range(1,len(integers)+1)):
        extra=[w for w in row if center(w['box'])[0]>integers[-1][1] and re.fullmatch(r'\d+-\d+',canonical(w['text']))]
        return integers+[(len(integers)+i+1,center(w['box'])[0]) for i,w in enumerate(extra)]
    return []
def boundaries(centers,region):
    gaps=[b-a for a,b in zip(centers,centers[1:])]
    if not gaps:return [region[0],region[2]]
    return [max(region[0],centers[0]-gaps[0]/2)]+[(a+b)/2 for a,b in zip(centers,centers[1:])]+[min(region[2],centers[-1]+gaps[-1]/2)]
def bins(row,edges):
    out=[[] for _ in range(len(edges)-1)];left=[];right=[]
    for w in row:
        x,_=center(w['box'])
        ix=next((i for i in range(len(out)) if edges[i]<=x<edges[i+1]),None)
        if ix is not None:out[ix].append(w)
        elif x<edges[0]:left.append(w)
        else:right.append(w)
    return left,out,right
def parse_slots(slots):
    coeff=[];stats=[]
    for words in slots:
        s=compact(text(words))
        # compact lowercases text but digits, signs, stars unchanged.
        v=COEF.fullmatch(s);t=STAT.fullmatch(s)
        coeff.append(v.groups() if v else None)
        stats.append(t[1] if t else None)
    return coeff,stats
def make_grid(data,region,method,previous=None,learned=None,blank_check=None):
    words=normalize_page(data);meta=metadata(words,region,previous)
    rows=line_rows([w for w in words if inside(w,region)])
    if learned is not None:
        # A learned row partitions words by greatest overlap, independently of geometric line clustering.
        boxes=learned.get('rows',[])
        if boxes:
            assigned=defaultdict(list)
            for w in [v for v in words if inside(v,region)]:
                a=w['box'];y=center(a)[1]
                candidates=[(max(0,min(a[3],b[3])-max(a[1],b[1])),i) for i,b in enumerate(boxes) if b[1]<=y<=b[3]]
                if candidates:assigned[max(candidates)[1]].append(w)
            rows=[]
            for i in sorted(assigned):
                # Model may combine coefficient and statistic lines in a single visual row.
                rows.extend(line_rows(assigned[i]))
    cells=[];panel='';group='';pending='';headers=[];centers=[];models=[];edges=[];reading_headers=False
    if previous and meta['table'] and previous.get('table')==meta['table'] and meta['continued']:
        centers=previous.get('centers',[]);models=previous.get('models',[]);headers=[list(h) for h in previous.get('headers',[])];panel=previous.get('panel','')
        if centers:edges=boundaries(centers,region)
    pending_coeff=None;orphans=[];records=[];row_index=0;column_decisions=[]
    def emit(entry,stat_row=None):
        nonlocal row_index
        row_index+=1
        label,subgroup,cslots,coeff,active_panel,active_headers,active_models,active_edges=entry
        if stat_row:
            s_label,sslots,stats=stat_row
            if s_label and label:
                subgroup,label=label,s_label
            elif s_label:label=s_label
        else:sslots=[[] for _ in cslots];stats=[None for _ in cslots]
        all_boxes=[w['box'] for slot in cslots+sslots for w in slot]
        yrange=[min(b[1] for b in all_boxes),max(b[3] for b in all_boxes)] if all_boxes else [region[1],region[1]]
        for i,(c,stat) in enumerate(zip(coeff,stats)):
            cw=cslots[i];sw=sslots[i];ww=cw+sw
            box=union([w['box'] for w in ww]) if ww else [active_edges[i],yrange[0],active_edges[i+1],yrange[1]]
            status='observed' if c and label else 'unresolved_structure'
            if not c:
                if cw or sw:status='ambiguous_assignment'
                elif stat_row and any(coeff) and any(stats) and blank_check and blank_check(box):status='intentional_blank'
                else:status='missing_extraction'
            warning=[]
            if c and not stat:warning.append('statistic not paired')
            if not label:warning.append('row label unavailable')
            if not active_headers[i]:warning.append('header unavailable')
            if not meta['table']:warning.append('table identifier unavailable')
            if learned and not learned.get('columns'):warning.append('learned columns unavailable')
            cell=Cell(document_id=data['document_sha256'],pages=[data['page']],table=meta['table'],title=meta['title'],panel=active_panel,group=subgroup,row=label,row_index=row_index,column_index=i+1,header_path=active_headers[i],model=active_models[i],raw_text=text(cw)+' '+text(sw),coefficient=c[0] if c else None,sign=('-' if c[0].startswith('-') else '+') if c else None,stars=c[1] if c else '',statistic_type=meta['statistic_type'] if stat else None,statistic=stat,bbox=box,source_boxes=[dict(page=data['page'],bbox=original_box(w['box'],data['rotation']),token_id=w['token_id'],text=w['text'],confidence=w.get('confidence')) for w in ww],ocr_source=data['engine'],method=method,confidence={'ocr_min':min((w.get('confidence',0) for w in ww),default=None),'structure':learned.get('confidence') if learned else None},warnings=warning,status=status)
            cells.append(cell.export())
    for row in rows:
        line=text(row)
        records.append(line)
        pm=PANEL.match(line)
        if pm:
            if pending_coeff:emit(pending_coeff);pending_coeff=None
            panel=pm[1].upper();pending='';group=''
            continue
        hm=header_models(row)
        if hm:
            if pending_coeff:emit(pending_coeff);pending_coeff=None
            models=[n for n,x in hm];centers=[x for n,x in hm]
            edges=boundaries(centers,region)
            column_source='numbered_header'
            if learned and learned.get('columns'):
                cb=learned['columns']
                # Map numbered model anchors into distinct learned column boxes.
                indexes=[next((i for i,b in enumerate(cb) if b[0]<=x<=b[2]),-1) for x in centers]
                if -1 not in indexes and len(set(indexes))==len(indexes):
                    selected=[cb[i] for i in indexes]
                    column_source='structural_grid'
                    edges=[selected[0][0]]+[(a[2]+b[0])/2 for a,b in zip(selected,selected[1:])]+[selected[-1][2]]
            column_decisions.append(column_source)
            headers=[[] for _ in models];reading_headers=True
            # Unparenthesized numbered columns are their own visible headers.
            if any(not MODEL.fullmatch(compact(w['text'])) and re.fullmatch(r'\d+',w['text']) for w in row):
                headers=[[w['text']] if (w:=min(row,key=lambda w:abs(center(w['box'])[0]-x))) else [] for x in centers]
            continue
        if not edges:continue
        left,slots,right=bins(row,edges);label=text(left)
        coeff,stats=parse_slots(slots)
        if any(stats) and not any(coeff):
            reading_headers=False
            if pending_coeff:
                emit(pending_coeff,(label,slots,stats));pending_coeff=None
            else:
                orphans.append(dict(page=data['page'],table=meta['table'],panel=panel,models=list(models),headers=[list(h) for h in headers],statistics=stats,source_boxes=[[dict(page=data['page'],bbox=original_box(w['box'],data['rotation']),token_id=w['token_id'],text=w['text']) for w in slot] for slot in slots]))
            pending='';continue
        if any(coeff):
            reading_headers=False
            if pending_coeff:emit(pending_coeff)
            # Labels in the numeric row and immediately preceding separate group row.
            pending_coeff=(label,pending,slots,coeff,panel,[list(h) for h in headers],list(models),list(edges))
            pending='';continue
        if reading_headers and not label:
            for i,slot in enumerate(slots):
                s=text(slot)
                if s:headers[i].append(s)
            continue
        if label and not any(slots):
            if pending_coeff:emit(pending_coeff);pending_coeff=None
            pending=label
        elif label:
            if pending_coeff:emit(pending_coeff);pending_coeff=None
            pending=''
    if pending_coeff:emit(pending_coeff)
    return dict(**meta,page=data['page'],document=data['document'],region=region,rotation=data['rotation'],method=method,cells=cells,orphans=orphans,centers=centers,models=models,headers=headers,panel=panel,lines=records,column_decisions=column_decisions,structural_rows=len(learned.get('rows',[])) if learned else 0,structural_columns=len(learned.get('columns',[])) if learned else 0)
