"""C22. GBP millions of principal, annual bp, exact GBP payments."""
from fractions import Fraction as F
import json
from desk import ROOT,require,Hold

def read():
    return json.loads((ROOT/'data/continuity/register.json').read_text())

def cohort(d):
    opening=d['opening']
    require(type(opening) is dict and opening and all(type(a) is str and a and type(x) is int and x>0 for a,x in opening.items()),'opening')
    live=dict(opening)
    used=set(live)
    old=set(live)
    for key,action,q in d['events']:
        require(type(q) is int and q>0 and type(key) is str and key,'event')
        if action=='external_close':
            require(live.get(key)==q,'departure')
            del live[key]
            old.discard(key)
        elif action=='external_new':
            require(key not in used,'contract key')
            live[key]=q
            used.add(key)
        else:raise Hold('unrecognised action')
    require(live==d['reported'],'closing control')
    return dict(count=F(len(old),len(opening)),money=F(sum(opening[k] for k in old),sum(opening.values())),stock=sum(live.values()))

def bounds(q,changes):
    require(type(q) is int and q>=0,'amount')
    low=high=balance=q
    for x in changes:
        require(type(x) is int and balance+x>=0,'path')
        balance+=x
        low=max(0,low+min(0,x))
        high=min(high,balance)
    return low,high

def risk(n,events):
    require(type(n) is int and n>0,'population')
    alive=n
    unknown=0
    s=F(1)
    trace=[]
    for lost,censored in events:
        require(all(type(v) is int and v>=0 for v in (lost,censored)) and lost+censored<=alive,'risk set')
        if alive:s*=F(alive-lost,alive)
        elif unknown:s=None
        alive-=lost+censored
        unknown+=censored
        trace.append(dict(estimate=s,lower=F(alive,n),upper=F(alive+unknown,n),next=alive))
    return trace

def expense(levels,rate=420,limit=120,overflow=None):
    require(len(levels)==4 and all(type(x) in (str,int,F) for x in levels),'quarter')
    a=[F(x) for x in levels]
    require(a[0]==120 and all(x>=y>=0 for x,y in zip(a,a[1:])),'original funds')
    require(type(limit) is int and 0<=limit<=120 and type(rate) is int and
            (overflow is None or type(overflow) is int),'offer')
    bills=[]
    for old in a[:-1]:
        amount=120-old
        over=max(0,amount-limit)
        require(not over or overflow is not None,'unfunded')
        bills.append((old*180+min(amount,limit)*rate+over*(overflow or 0))*F(100,12))
    return dict(months=bills,total=sum(bills),closing_need=120-a[-1])

def group(day=31,internal=360):
    # day 31 denotes no access during the month
    require(type(day) is int and 1<=day<=31 and type(internal) is int,'authority')
    ext=F(day-1,30)
    domestic=45000-105000*ext-30*F(internal*100,12)*(1-ext)
    overseas=F(60000000*(240*ext-300),120000*2)+30*F(internal*100,12)*(1-ext)
    return domestic,overseas,domestic+overseas

def run():
    d=read()
    result=dict(cohort=cohort(d),bounds=[bounds(30,x) for x in d['paths']],curve=risk(6,d['risk']),
        plan=expense(d['plan']),actual=expense(d['actual']),limited=expense(d['actual'],420,45,600),
        group={k:group(k) for k in (1,2,31)})
    try:expense(d['actual'],420,45)
    except Hold as e:result['hold']=str(e)
    return result
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
