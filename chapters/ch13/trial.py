"""I21. Synthetic one-month rolling forecasts. UTC. No network or random seed."""
from fractions import Fraction as F
from desk import ROOT,require,checkdate
import json
from copy import deepcopy

def previous(i):return '2028-12' if i==1 else f'2029-{i-1:02}'
def stamp(i,day,h=12):return f'2029-{i:02}-{day:02}T{h:02}:00Z'

def generate(scenario):
    require(scenario in ('stable','half','freeze'),'scenario')
    ref=price=300
    data=[]
    for i,x in enumerate([100,100,-100,-100,100,100,-100,-100,100,100],1):
        size=(20 if ref<400 else 80) if i<=4 or scenario=='stable' else (50 if scenario=='half' else 0)
        change=size if x>0 else -size
        data.append(dict(month=i,base=price,ref=ref,view=x,filed=previous(i)+'-25T11:00Z',
                         market=x,customer=change,checked=stamp(i,20),certified=stamp(i+1,5),gbp=1000*(price+change)))
        price+=change
        ref+=x
    return data

def read_trial(name='stable'):
    require(name in ('stable','half','freeze'),'fixture')
    return json.loads((ROOT/'data/response'/(name+'.json')).read_text())

def valid(t):
    require(type(t) is str and len(t)==17,'minute')
    checkdate(t)
    return t

def beta(rows):
    den=sum(r['market']**2 for r in rows)
    return F(sum(r['market']*r['customer'] for r in rows),den) if den else None

def forecast(data,target):
    require(type(target) is int and 5<=target<=10,'target')
    cut=previous(target)+'-25T12:00Z'
    rows={}
    for r in data:
        i=r['month']
        require(type(i) is int and 1<=i<=10,'month')
        if i>target:continue
        require(i not in rows,'duplicate')
        rows[i]=r
    require(set(rows)==set(range(1,target+1)),'history')
    now=rows[target]
    require(valid(now['filed'])<=cut and all(type(now[k]) is int for k in ('base','ref','view')),'snapshot')
    train=[]
    for i in range(1,target):
        r=rows[i]
        require(valid(r['checked'])>=stamp(i,1,0),'release')
        if r['checked']<=cut:
            require(all(type(r[k]) is int for k in ('ref','market','customer','base')),'pair')
            require(r['base']+r['customer']==rows[i+1]['base'] and
                    r['ref']+r['market']==rows[i+1]['ref'],'opening')
            train.append(r)
    high=now['ref']>=400
    subset=[r for r in train if (r['ref']>=400)==high]
    b=[0,beta(train),beta(subset)]
    return dict(target=target,issue=cut,filed=now['filed'],view=now['view'],upper=high,
        trained=[(r['month'],r['checked']) for r in train],group=[r['month'] for r in subset],
        beta=b,levels=[now['base']+v*now['view'] if v is not None else None for v in b])

def walk(data,asof='2029-11-05T12:00Z'):
    valid(asof)
    out=[]
    for i in range(5,11):
        if previous(i)+'-25T12:00Z'>asof:continue
        p=forecast(data,i)
        r=next(r for r in data if r['month']==i)
        cert=valid(r['certified'])
        require(cert>=stamp(i+1,1,0),'early certificate')
        if cert<=asof:
            require(type(r['gbp']) is int and r['gbp']==1000*(r['base']+r['customer']),'ledger')
            p.update(actual=r['gbp'],cert=cert)
        out.append(p)
    return out

def scores(records,fallback=False):
    totals=[0,0,0]
    used=[]
    absent=[]
    for r in records:
        if 'actual' not in r:continue
        levels=list(r['levels'])
        if None in levels:
            absent.append(r['target'])
            if not fallback:continue
            levels=[levels[0] if x is None else x for x in levels]
        totals=[v+abs(1000*x-r['actual']) for v,x in zip(totals,levels)]
        used.append(r['target'])
    return dict(used=used,missing=absent,absolute=totals if used else None,
                mean=[F(v,len(used)) for v in totals] if used else None)

def run():
    out={}
    for k in ('stable','half','freeze','late','wrong'):
        data=read_trial(k if k in ('half','freeze') else 'stable')
        if k=='late':data[0]['checked']=stamp(4,26)
        if k=='wrong':data[5]['view']=-100
        rec=walk(data)
        out[k]=dict(rows=rec,common=scores(rec),fallback=scores(rec,True))
    return out
if __name__=='__main__':print(json.dumps(run(),indent=2,default=str))
