"""Offline investigation 4. A retrieval fault, an explicit comparison and group controls."""
import csv,json
from fractions import Fraction
from desk import ROOT,require,Hold
from panel import compare,MONTHS,MODELS,END,predictions,outcomes
from actuals import minute
CALL='2026-04-02T12:05Z'
REVIEW='2026-05-06T10:15Z'
FINAL='2026-05-07T12:00Z'

def latest(study,cut):
    """Intentionally wrong for BA10. Latest eligible outcome within each month."""
    require(study in ('one','two') and minute(cut)<=END,'scope')
    chosen={}
    for t,s,i,y in outcomes(study):
        if i<=cut and (t not in chosen or i>chosen[t][1]):
            chosen[t]=(s,i,y)
    if set(chosen)!=set(MONTHS):return dict(status='hold')
    sums={m:sum(abs(chosen[t][2]-v) for t,k,o,v in predictions(study) if k==m) for m in MODELS}
    return dict(status='diagnostic only',chosen=chosen,mae={m:str(Fraction(x,3)) for m,x in sums.items()},
                winners=[m for m in MODELS if sums[m]==min(sums.values())])

def paired(study,historical=CALL,research=END,plans=None):
    require(minute(historical)<=minute(research),'order')
    early=compare(study,'first',historical,plans=plans)
    later=compare(study,'restated',research,plans=plans)
    ready=all(row['status']=='paired' for row in (early,later))
    if ready:
        def identity(rows):
            return {(r['target'],r['model'],r['origin'],r['predicted']) for r in rows['pairs']}
        require(identity(early)==identity(later),'unmatched')
    referrals=[[r['target'],r['model']] for r in early['pairs'] if abs(r['error'])>=1]
    return dict(rule='BA10',first=early,restated=later,explain=referrals,
                comparison='ready' if ready else 'hold',reversal=(early['winners']!=later['winners']
                and len(early['winners'])==len(later['winners'])==1) if ready else None,
                action='draft only',closure=False)

def events():
    with (ROOT/'data/decision/group.csv').open() as src:return list(csv.DictReader(src))

def receipt(rows,cut):
    require('2026-02-25T12:00Z'<=minute(cut)<=FINAL,'group cut')
    unique={}
    for r in rows:
        if minute(r['time'])>cut:continue
        k=r['id']
        require(k and k!='-' and unique.get(k,r)==r,'id conflict')
        unique[k]=r
    ordered=sorted(unique.values(),key=lambda r:r['time'])
    require(len({r['time'] for r in ordered})==len(ordered),'clock tie')
    return ordered

def combine(files):
    if set(files)!={'North','South'}:
        return dict(state='hold',missing=sorted({'North','South'}-set(files)))
    i=sum(int(r['income']) for r in files.values())
    c=sum(int(r['cost']) for r in files.values())
    return dict(state='complete',sources={k:v['id'] for k,v in files.items()},
                income=i,cost=c,nii=i-c,income_error=i-6200,cost_error=c-2200,
                gap=i-c-4000,refer=max(abs(i-6200),abs(c-2200))>=100)

def group(cut,rows=None):
    first,cert,current,blocked={},{},{},{}
    history=[]
    for r in receipt(events() if rows is None else rows,cut):
        u,k,p,t=r['unit'],r['kind'],r['parent'],r['id']
        require(u in ('North','South') and r['time']>='2026-04-01T00:00Z','stream')
        require(r['owner']==('Group' if k in ('STOP','REPLACE') else u),'authority')
        amounts=[r[n] for n in ('income','cost','control')]
        if k=='STOP':
            require(amounts==['','',''] and u in current and p==current[u]['id'],'stop')
            blocked[u]=(t,current.pop(u)['id'])
        else:
            require(all(x and x.isascii() and x.isdigit() for x in amounts),'amount')
            a,b,z=map(int,amounts)
            require(a-b==z,'control')
            if k=='preliminary':
                require(u not in first and p=='-','first')
                first[u]=r
            elif k=='certified':
                require(u in first and p==first[u]['id'] and u not in cert,'certificate')
                cert[u]=current[u]=r
            elif k=='restated':
                require(u in current and p==current[u]['id'],'revision')
                current[u]=r
            elif k=='LOCAL':
                require(u in blocked and p==blocked[u][1],'local reference')
            elif k=='REPLACE':
                require(u in blocked and p==blocked[u][0],'replacement')
                del blocked[u]
                current[u]=r
            else:raise Hold('kind')
        history.append([t,r['time'],k,sorted(blocked)])
    return dict(forecast='RG',rule='GG10',cut=cut,unit='GBP thousand',trail=history,
                preliminary=combine(first),historical=combine(cert),current=combine(current),
                active_stops=blocked,closure=False)

def handover():
    from actuals import study,lookup,CUT
    db=study()
    return {p:lookup(db,CUT,p) for p in ('flash','historical','retrospective')}

def run():
    studies={s:dict(fault=latest(s,CALL),correct=paired(s),early=paired(s,research=CALL))
             for s in ('one','two')}
    broken=[r for r in predictions('one') if r[:2]!=('2026-03','A')]
    rows=events()
    fails=[]
    for field,value in [('owner','South'),('parent','SC'),('control','1579')]:
        bad=rows[:-1]+[dict(rows[-1],**{field:value})]
        try:group(FINAL,bad)
        except Hold as ex:fails.append([field,value,str(ex)])
        else:raise AssertionError('invalid replacement')
    return dict(studies=studies,strict_reversals=sum(d['correct']['reversal'] for d in studies.values()),
                lost=paired('one',plans=broken),rejected=fails,
                group=[group(t) for t in ['2026-04-03T09:30Z','2026-04-04T09:00Z',REVIEW]+
                       ['2026-05-06T10:'+m+'Z' for m in ('19','20','24','29','30')]],D=handover())
if __name__=='__main__':print(json.dumps(run(),indent=2))
