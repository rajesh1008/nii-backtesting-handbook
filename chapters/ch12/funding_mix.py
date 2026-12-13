"""D19. Full year. Balances GBP millions, prices in bp, interest GBP thousands."""
from attribution import Q,require
import csv,json,re
from pathlib import Path
def read():
    with (Path(__file__).parent/'data/return19/deposits.csv').open() as f:
        r=csv.DictReader(f)
        require(r.fieldnames=='version product millions cost_bp asset_bp'.split(),'header')
        return list(r)
def load(rows=None):
    data={}
    for r in read() if rows is None else rows:
        require(type(r) is dict and set(r)==set('version product millions cost_bp asset_bp'.split())
                and all(type(v) is str for v in r.values()),'schema')
        k=(r['version'],r['product'])
        require(k[0] in ('plan','close') and k[1] in ('Everyday','Reserve') and k not in data,'identity')
        require(all(re.fullmatch(r'-?[0-9]{1,8}',r[s]) for s in ('millions','cost_bp','asset_bp')),'input')
        data[k]=tuple(int(r[s]) for s in ('millions','cost_bp','asset_bp'))
    require(len(data)==4,'coverage')
    return [book(*(data[v,i] for i in ('Everyday','Reserve')),control=100) for v in ('plan','close')]
def book(e,s,control):
    require(type(control) is int and control>0 and all(type(t) is tuple and len(t)==3 and all(type(x) is int for x in t) and t[0]>=0 for t in (e,s)),'units')
    require(e[0]+s[0]==control,'total')
    weights=tuple(Q(z[0],control) for z in (e,s))
    cost=(e[1],s[1])
    margin=(e[2]-e[1],s[2]-s[1])
    def avg(r):return sum(w*x for w,x in zip(weights,r))
    return dict(size=control,w=weights,cost=cost,margin=margin,cost_bp=avg(cost),
        margin_bp=avg(margin),expense_k=avg(cost)*control/10,net_k=avg(margin)*control/10)
def bridge(a,b,metric='cost'):
    require(metric in ('cost','margin'),'metric')
    pieces=[]
    for u,v,x,y in zip(a['w'],b['w'],a[metric],b[metric]):
        pieces.append([(v-u)*x,u*(y-x),(v-u)*(y-x)])
    m,p,j=map(sum,zip(*pieces))
    delta=b[metric+'_bp']-a[metric+'_bp']
    require(m+p+j==delta,'rate reconciliation')
    size=b['size']-a['size']
    return dict(mix=m,within=p,joint=j,change=delta,
        size_first_k=[Q(size*a[metric+'_bp'],10),Q(b['size']*delta,10)],
        size_last_k=[Q(a['size']*delta,10),Q(size*b[metric+'_bp'],10)])
def flows(e,s,f,g):
    require(all(type(i) is int and i>=0 for i in (e,s,f,g)) and e+s==f+g,'closed population')
    return [((f-x,e-f+x),(x,s-x)) for x in range(max(0,f-e),min(f,s)+1)]
def report():
    a,b=load()
    lower=book((60,0,520),(40,350,520),100)
    growth=book((90,0,520),(60,350,520),150)
    return dict(plan=a,actual=b,flat=bridge(a,b),cut=bridge(a,lower),growth=bridge(a,growth),
        margin=bridge(a,b,'margin'),sweep=[book((100-x,0,520),(x,400,520),100)['margin_bp']
            for x in range(101)],closed=flows(80,20,60,40),changed=flows(30,70,60,40))
if __name__=='__main__':print(json.dumps(report(),default=str,indent=2))
