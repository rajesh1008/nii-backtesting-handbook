"""Q18. Direct revaluation and comparison with allocation. Output pounds."""
from attribution import ROOT,expand,quote,routes,mean,stamp,require,Hold,Q,KEYS
from accrual import day
import csv,json,re

cols='version available_utc draw stop gbp bp basis control_gbp'.split()
def read():
    with (ROOT/'quay.csv').open() as f:
        rows=csv.DictReader(f)
        require(rows.fieldnames==cols,'columns')
        return list(rows)

def walk(a,b,order):
    require(type(order) is str and sorted(order)==list(KEYS),'order')
    state=list(a)
    def price():
        gbp,bp,n=state
        return Q(gbp*bp*n,3600000)
    trail=[dict(move='start',inputs=tuple(state),level=price())]
    amounts={}
    for k in order:
        i=KEYS.index(k)
        state[i]=b[i]
        amounts[k]=price()-trail[-1]['level']
        trail.append(dict(move=k,inputs=tuple(state),level=price()))
    return amounts,trail

def draw(rows=None,cut='2028-04-05T12:00Z'):
    records={}
    for r in read() if rows is None else rows:
        require(isinstance(r,dict) and set(r)==set(cols) and all(type(v) is str for v in r.values()),'schema')
        v=r['version']
        require(v in ('F','C') and v not in records,'duplicate or version')
        t=stamp(r['available_utc'])
        require(t<=stamp(cut) and (t<=stamp('2028-02-25T12:00Z') if v=='F' else
            t>=stamp('2028-04-02T00:00Z')),'cut')
        require(r['basis']=='360' and r['stop']=='2028-04-02' and
                '2028-03-01'<=r['draw']<r['stop'],'window')
        n=(day(r['stop'])-day(r['draw'])).days
        require(all(re.fullmatch(r'-?[0-9]{1,12}',r[k]) for k in ('gbp','bp','control_gbp')),'amount')
        x=int(r['gbp']),int(r['bp']),n
        require(x[0]>0,'principal')
        records[v]=x,int(r['control_gbp'])-Q(x[0]*x[1]*n,3600000)
    require(len(records)==2,'coverage')
    (a,g0),(b,g1)=records['F'],records['C']
    p={k:Q(z,100) for k,z in expand(quote(*a,360),quote(*b,360)).items()}
    table=routes(p)
    paths={}
    for order,amounts in table.items():
        direct,paths[order]=walk(a,b,order)
        require(direct==amounts,'order '+order)
    return dict(state='hold' if g0 or g1 else 'checked',terms=p,orders=table,
                mean=mean(p),paths=paths,plan_gap=g0,close_gap=g1,residual=g1-g0)

if __name__=='__main__':
    moved=read()
    moved[1]['draw']='2028-03-02'
    print(json.dumps(dict(base=draw(),late=draw(moved),tie=walk((360000,400,30),(396000,440,32),'RBT'),
                          tie2=walk((360000,400,30),(396000,440,32),'BRT')),default=str,indent=2))
