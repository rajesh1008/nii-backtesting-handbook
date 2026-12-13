"""K19. All interest amounts in pounds. Whole June, fixed 360 denominator."""
import json
from pathlib import Path
from attribution import Q,stamp,require,Hold
from accrual import day
DAYS=tuple(f'2028-06-{i:02}' for i in range(1,31))
def read():return json.loads((Path(__file__).parent/'data/return19/kiln.json').read_text())
def price(rows):
    by={}
    for d,b0,b1,r0,r1 in rows:
        require(d in DAYS and d not in by,'date')
        require(all(type(x) is int for x in (b0,b1,r0,r1)) and min(b0,b1)>=0,'input')
        by[d]=[Q(b*r,3600000) for b,r in ((b0,r0),(b1,r0),(b0,r1),(b1,r1))]
    for d in DAYS: require(d in by,'missing '+d)
    return list(map(sum,zip(*by.values())))
def calendar(x):
    require(set(x)==set('principal plan_bp notice repay effective new_bp certificate'.split()) and
        type(x['principal']) is int and x['principal']>0 and type(x['certificate']) is int and
        all(type(x[k]) is int for k in ('plan_bp','new_bp')),'packet')
    require(all(x[k] in DAYS+('2028-07-01',) for k in ('repay','effective')),'outside June')
    b=x['principal']
    return [(d,b,b if d<x['repay'] else 0,x['plan_bp'],x['plan_bp'] if d<x['effective'] else x['new_bp']) for d in DAYS]
def review(x):
    f,v,r,a=price(calendar(x))
    when=stamp(x['notice'])
    require(when<stamp(x['repay']+'T00:00Z'),'notice chronology')
    timely=when<=stamp('2028-05-31T12:00Z')
    z=x['certificate']
    return dict(levels=[f,v,r,a],volume_first=[v-f,a-v],rate_first=[r-f,a-r],joint=a-v-r+f,
                residual=z-a,issued_error=z-f,available_estimate=v if timely else f,notice_review=timely,
                status='hold' if z!=a else 'priced')
def run():
    x=read()
    missing=calendar(x)
    del missing[10]
    try:price(missing)
    except Hold as e: failure=str(e)
    return dict(base=review(x),early=review(dict(x,notice='2028-05-31T12:00Z')),
                later_price=review(dict(x,effective=x['repay'])),deleted=failure)
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
