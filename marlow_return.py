"""M19. Assumed authenticated offices and prior plan. All receipt times UTC."""
from attribution import stamp,portion,Q,Hold,require
from pathlib import Path
import csv,json,re
def read():
    with (Path(__file__).parent/'data/return19/group.csv').open() as f:
        r=csv.DictReader(f)
        require(r.fieldnames=='key ccy plan close available'.split(),'header')
        return list(r)
def group(rows=None,cut='2028-01-05T12:00Z'):
    expected={'loan':'USD','in':'USD','out':'USD','entry':'GBP','cost':'GBP','fx':'pence_per_USD'}
    by={}
    seen=set()
    for r in read() if rows is None else rows:
        require(type(r) is dict and set(r)==set('key ccy plan close available'.split()) and
                all(type(x) is str for x in r.values()),'schema')
        k=r['key']
        require(k in expected and k not in seen and r['ccy']==expected[k],'key or unit')
        seen.add(k)
        if stamp(r['available'])>stamp(cut):continue
        require(all(re.fullmatch('-?[0-9]{1,10}',r[f]) for f in ('plan','close')),'amount')
        by[k]=int(r['plan']),int(r['close'])
    missing=sorted(set(expected)-by.keys())
    if set(missing)-{'entry'}:return dict(state='hold',missing=missing)
    require(all(x>0 and x==-y for x,y in zip(by['in'],by['out'])),'pair')
    require(by['loan']==(4000,5500) and max(by['cost'])<=0,'bill')
    u,v=[Q(z,100) for z in by['fx']]
    require(min(u,v)>0,'conversion')
    c0,c1=by['cost']
    opening=4000*u+c0
    common=5500*u+c1
    current=5500*v+c1
    full=None
    if not missing:
        require(by['entry'][0]==0,'scope')
        full=current+by['entry'][1]
    return dict(state='common' if missing else 'full',missing=missing,
        levels=[opening,common,current,full],currency_last=[400*u,1100*u,5500*(v-u)],
        currency_first=[4000*(v-u),400*v,1100*v])
def split(rows=((40,100,10),(-80,-50,-20)),limit=48):
    require(rows and type(limit) in (int,Q) and limit>0 and all(len(t)==3 and all(type(x) is int for x in t) for t in rows),'inputs')
    local=tuple(map(sum,zip(*(portion(*t) for t in rows))))
    central=portion(*map(sum,zip(*rows)))
    return {k:dict(values=v,referred=[abs(x)>=limit for x in v]) for k,v in [('local',local),('central',central)]}
def mere(grid=((48,49,45),(51,50,48),(47,47,46))):
    require(len(grid)==3 and all(len(x)==3 and all(type(y) is int or y is None for y in x) for x in grid),'matrix')
    def path(i,j,price):
        a,b=grid[i][i],grid[j][j]
        c=grid[i][j] if price else grid[j][i]
        require(type(a) is int and type(b) is int,'level')
        return None if c is None else [c-a,b-c]
    return {str(i)+str(j):dict(price=path(i,j,True),volume=path(i,j,False)) for i,j in [(0,1),(1,2),(0,2)]}
if __name__=='__main__':
    print(json.dumps(dict(cuts=[group(cut='2028-01-05T'+s+'Z') for s in ('10:30','11:00','12:00')],
        shares=split(),second=split([(6,2,4),(-2,-2,-1)],2),mere=mere()),default=str,indent=2))
