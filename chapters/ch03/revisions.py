"""AR9 and Fen. Synthetic closed archives, no live authorisation."""
import csv,json
from actuals import load,compile_history,lookup,minute,CUT
from desk import ROOT,require,Hold
HERE=ROOT/'data/review9'
CALL='2026-05-06T10:05Z'
EDIT='2026-06-08T09:00Z'
def read(name):
    with (HERE/(name+'.csv')).open() as src:
        return list(csv.DictReader(src))

def resolve(rows,asof):
    require(minute(asof)<=CUT,'archive horizon')
    seen={}
    for r in rows:
        if minute(r['recorded'])>asof:continue
        k=r['id']
        require(k and k!='-' and (k not in seen or seen[k]==r),'identity conflict')
        seen[k]=r
    head='-'
    trail=[]
    for r in sorted(seen.values(),key=lambda v:v['recorded']):
        require((r['release'],r['desk'])==('C','BRIEF'),'stream')
        require('2026-05-06T10:00Z'<=minute(r['receipt'])<=r['recorded'],'receipt')
        require(r['parent']==head,'broken succession')
        if trail:require(trail[-1]['recorded']<r['recorded'],'ambiguous recording')
        role,basis=('Controller','TX7') if trail else ('Receiver','ACK1')
        require((r['role'],r['basis'])==(role,basis),'authority')
        trail.append(dict(r))
        head=r['id']
    require(trail,'no register evidence')
    return trail

def reconstruct(event=CALL,asof=CALL,rows=None):
    require('2026-05-06T10:00Z'<=minute(event)<=minute(asof),'cut order')
    trail=resolve(read('register') if rows is None else rows,asof)
    db,times=load('base')
    next(r for r in times if r[0]=='C')[3]=trail[-1]['receipt']
    hist=compile_history(db,times,'base')
    return dict(study='AR9',event=event,evidence=asof,trail=trail,
                views={p:lookup(hist,event,p) for p in ('historical','bulletin','flash','retrospective')})

def fen(cut,rows=None):
    require('2026-08-28T12:00Z'<=minute(cut)<='2026-11-04T12:00Z','Fen cut')
    rows=read('fen') if rows is None else rows
    states={'L':'preliminary','M':'certified','N':'restated'}
    require(len(rows)==3 and {r['issue'] for r in rows}==states.keys(),'population')
    seen={}
    for r in rows:
        k=r['issue']
        require(states[k]==r['state'],'state')
        a,h,d,f,z=(int(r[name]) for name in ('loan','hedge','deposit','fee','control'))
        require(a<0 and h<0 and d>0 and f<0 and a+h+d+f==z,'signed file')
        x=-a-h-4700
        y=d-1900
        require(x-y==-z+f-2800,'bridge')
        seen[k]=dict(issue=k,usable=minute(r['usable']),earned=-a-h,cost=d,nii=-z+f,
                     income_error=x,expense_error=y,net_error=x-y)
    t=[seen[k]['usable'] for k in 'LMN']
    require('2026-10-01T00:00Z'<=t[0]<t[1]<t[2]<='2026-11-04T12:00Z','order')
    def select(keys):
        return next((seen[k] for k in keys if seen[k]['usable']<=cut),None)
    return dict(forecast='F9',cut=cut,unit='GBP thousand',flash=select('L'),
                historical=select('M'),research=select('NM'))

def demo():
    w,j=read('register')
    failures=[]
    for case,rows in [('missing',[j]),('rival',[w,j,dict(j,id='K')]),
                      ('wrong role',[w,dict(j,role='Clerk')]),('changed retry',[w,j,dict(j,parent='J')])]:
        try:reconstruct(CALL,EDIT,rows)
        except Hold as e:failures.append([case,str(e)])
        else:raise AssertionError(case)
    return dict(AR9=[reconstruct(t,s) for t,s in [(CALL,CALL),(CALL,EDIT),('2026-05-06T10:07Z',EDIT)]],
                rejected=failures,Fen=[fen('2026-'+d+'Z') for d in ('10-02T12:00','10-05T14:00','11-03T11:59','11-03T12:00','11-04T12:00')])
if __name__=='__main__':print(json.dumps(demo(),indent=2))
