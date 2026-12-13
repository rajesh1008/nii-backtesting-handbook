"""April variance laboratory. Positive amounts or signed cost contributions, GBP thousands."""
import csv,json
from desk import ROOT,require
from decision import handover
from actuals import load
def plan():
    db,_=load('base')
    t=tuple(db.execute("SELECT income,expense FROM forecast WHERE forecast_id='F01'").fetchone())
    require(t==(10000,4000),'plan')
    return t

def variance(i,c,basis='magnitude',forecast=(10000,4000)):
    require(basis in ('magnitude','contribution'),'unknown basis')
    require(type(i) is int and type(c) is int and i>=0,'amount')
    require(forecast==(10000,4000) and all(type(v) is int for v in forecast),'F01')
    cost=c if basis=='magnitude' else -c
    require(cost>=0,'cost convention')
    x,y=i-forecast[0],cost-forecast[1]
    gap=(i-cost)-(forecast[0]-forecast[1])
    require(gap==x-y,'bridge')
    total=abs(x)+abs(y)
    largest=max(abs(x),abs(y))
    return dict(errors=[x,y],contributions=[x,-y],gap=gap,total=total,largest=largest,
                squared=x*x+y*y,offset=(total-abs(gap))//2,
                perfect_cancellation=gap==0 and total>0,refer=largest>=1000)

def certified(row):
    ref=handover()['historical']
    require(row==ref and row['actual_release']=='C','historical receipt')
    v=variance(row['earned'],row['cost'],forecast=plan())
    require(v['gap']==row['net_error'] and v['refer']==(row['refer']=='Treasury'),'historical controls')
    return v

def bounds(gap,income,cost):
    require(type(gap) is int,'gap')
    for axis in income,cost:
        require(isinstance(axis,(tuple,list)) and len(axis)==2 and all(type(q) is int for q in axis)
                and axis[0]<=axis[1],'interval')
    require(income[0]>=-10000 and cost[0]>=-4000,'negative book amount')
    lo=max(income[0],cost[0]+gap)
    hi=min(income[1],cost[1]+gap)
    if lo>hi:return dict(state='inconsistent',count=0)
    return dict(state='unique' if hi==lo else 'range',count=hi-lo+1,
                income=[lo,hi],cost=[lo-gap,hi-gap])

def grid():
    return [variance(10000+x,4000+y) for x in range(-2000,2001,500) for y in range(-2000,2001,500)]

def run():
    with (ROOT/'data/slips/cases.csv').open() as f:
        examples={r['case']:variance(int(r['earned']),int(r['cost']),r['basis']) for r in csv.DictReader(f)}
    real=certified(handover()['historical'])
    require(real==examples['C']==examples['ledger'],'packet mismatch')
    return dict(official=real,examples=examples,grid=grid(),
                bounds=[bounds(400,(-1500,1500),(-1500,1500)),bounds(400,(-1000,500),(-700,900))])
if __name__=='__main__':print(json.dumps(run(),indent=2))
