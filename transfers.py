"""A13 variations. Exact pence except Coast (whole dollars, sterling pence)."""
import json
from accrual import price,P,R,require,F,penny
from february import charge

def sheet(month,bounds,values,rates,base):
    start,end=bounds
    rows=[]
    for s,series in [(P,values),(R,rates)]:
        for i,(a,b,x) in enumerate(series):
            rows.append(dict(series=s,start=month+a,end=month+b,value=str(x),ref=s[0].upper()+str(i)))
    return price(rows,month+start,month+end,base)

def north(flat=False,short=False,overlap=40000):
    require(type(overlap) is int and 0<=overlap<=200000,'allocation')
    end='2026-04-30' if short else '2026-05-01'
    start='2026-04-01'
    raw=charge(start,end,360,6000000000,400) if flat else (
         charge(start,'2026-04-21',360,7200000000,400)+charge('2026-04-21',end,360,3600000000,400))
    net=penny(raw)-100*overlap
    require(net>=0,'larger than due')
    return dict(gross=penny(raw),manual=net,expense=280000000+net)

def coast(last=7,first=7,hill_fx=75):
    require(all(type(x) is int for x in (last,first,hill_fx)) and
            2<=last<=12 and 3<=first<=13 and hill_fx>0,'office')
    issues=[]
    for d in range(3,13):
        actual=[x for x,yes in [('Coast',d<=last),('Hill',d>=first)] if yes]
        want='Coast' if d<7 else 'Hill'
        if actual!=[want]:issues.append([d,actual,want])
    a,b=3600*(last-2),3600*(13-first)
    return dict(usd=[a,b],gbp_pence=a*80+b*hill_fx,issues=issues,status='hold' if issues else 'matched')

def moor(half=5,exit_day=10,place=7,approved=True):
    require(type(half) is type(exit_day) is type(place) is int and
            1<=half<=exit_day<=13 and 1<=place<=13,'event order')
    require(place==13 or (approved is True and place>=half),'authority or cash')
    days=[]
    for d in range(1,13):
        loan=2-int(d>=half)-int(d>=exit_day)
        investment=int(d>=place)
        days.append([loan,2-loan-investment,investment])
    earned=sum(x*500000 for x,_,_ in days)
    placed=sum(z*200000 for _,_,z in days)
    return dict(half_units=days,loan=earned,placement=placed,error=earned+placed-12000000)

def jetty(withdraw=28,unit=None,cleared=False):
    require(unit=='bp' and cleared is True,'terms')
    require(type(withdraw) is int and withdraw in (27,28,29),'date')
    d='2028-02-'+str(withdraw)
    a,b,c='2028-02-26','2028-02-29','2028-03-02'
    schedule=sheet('',(a,c),[(a,d,3600000000),(d,c,1800000000)],[(a,b,300),(b,c,500)],360)
    return sum(x['pence'] for x in schedule)

def run():
    return dict(north=[north(f,s) for f in (True,False) for s in (False,True)],
        coast=[coast(7,7),coast(7,8),coast(6,7),coast(6,7,80)],
        moor=[moor(),moor(5,13,13),moor(13,13,13)],
        jetty=[jetty(x,'bp',True) for x in (27,28,29)])
if __name__=='__main__':print(json.dumps(run(),indent=2,default=str))
