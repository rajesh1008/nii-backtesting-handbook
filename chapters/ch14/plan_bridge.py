"""P22. Three contracts each GBP12m. Opening months 1..3, 4 means outside."""
from desk import ROOT,checkdate,require,Hold
import json

def read():return json.loads((ROOT/'data/continuity/desk.json').read_text())

def price(d,volume='planned',rates='curve',spread=200,purpose='diagnosis'):
    require(d['id']=='P22' and d['lock']=='2030-12-18T12:00Z','scope')
    require(volume in ('planned','delivered') and rates in ('curve','observed','paid')
            and type(spread) is int and purpose in ('issue','diagnosis'),'input')
    for k in (volume,rates):
        t=d['known'][k]
        require(type(t) is str and len(t)==17,'UTC')
        checkdate(t)
        if purpose=='issue':require(t<=d['lock'],'future input')
    if purpose=='issue':require((volume,rates,spread)==('planned','curve',200),'version')
    starts=d[volume]
    require(len(starts)==len(d[rates])==3 and all(type(x) is int and 1<=x<=4 for x in starts),'dates')
    rows=[]
    for i,r in enumerate(d[rates],1):
        keys=[k for k,t in zip('ABC',starts) if t<=i]
        if rates=='paid':
            require(volume=='delivered' and (type(r) is int or r is None and not keys),'paid exposure')
            quote=r
        else:
            require(type(r) is int,'reference')
            quote=r+spread
        income=(quote or 0)*100*len(keys)
        cost=20000*len(keys)
        rows.append(dict(month=i,keys=keys,quote=quote,income=income,cost=cost))
    income=sum(x['income'] for x in rows)
    cost=sum(x['cost'] for x in rows)
    if purpose=='issue':require([income,cost]==d['signed'],'signed components')
    return dict(volume=volume,rates=rates,spread=None if rates=='paid' else spread,purpose=purpose,
                rows=rows,income=income,cost=cost,nii=income-cost)

def bridge(d,spread=200):
    issue=price(d,purpose='issue')
    cases=[price(d,v,r,spread) for v in ('planned','delivered') for r in ('curve','observed')]
    a,b,c,e=[k['nii'] for k in cases]
    require(len(d['ledger'])==3 and all(len(x)==2 and all(type(v) is int for v in x) for x in d['ledger']),'ledger')
    actual=sum(i-j for i,j in d['ledger'])
    delta=[[i-r['income'],j-r['cost']] for (i,j),r in zip(d['ledger'],cases[-1]['rows'])]
    return dict(cells=cases,score=actual-issue['nii'],volume=c-a,market=b-a,joint=e-c-b+a,
                residual=actual-e,monthly=delta,opening_difference=a-issue['nii'])

def run():
    d=read()
    out=dict(correct=bridge(d),candidate=bridge(d,150),bypass=price(d,'delivered','paid',150))
    try:price(d,'planned','observed',purpose='issue')
    except Hold as e:out['rejected']=str(e)
    return out
if __name__=='__main__':print(json.dumps(run(),indent=2))
