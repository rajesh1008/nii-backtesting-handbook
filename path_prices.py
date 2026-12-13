"""April daily exercise. Whole pounds of principal, bp, interest in pounds."""
from attribution import ROOT,Q,require,Hold
from itertools import product
import csv,json,re
def read():
    with (ROOT/'april.csv').open() as f:
        rows=csv.reader(f)
        require(next(rows,[])=='day forecast_gbp forecast_bp actual_gbp actual_bp'.split(),'header')
        return list(rows)
def panel(rows=None):
    data={}
    for row in read() if rows is None else rows:
        require(len(row)==5 and row[0] in ('2028-04-10','2028-04-11') and row[0] not in data,'day')
        require(all(type(x) is str and re.fullmatch(r'-?[0-9]{1,12}',x) for x in row[1:]),'numeric')
        data[row[0]]=tuple(map(int,row[1:]))
    require(len(data)==2,'incomplete')
    return tuple(zip(*(data[k] for k in sorted(data))))
def price(b,r):
    require(len(b)==len(r)>0 and all(type(x) is int and x>=0 for x in b) and
        all(type(x) is int for x in r),'daily inputs')
    return sum(Q(x*y,3600000) for x,y in zip(b,r))
def compare(b0,r0,b1,r1):
    original,volume,rate,both=(price(b,r) for b,r in ((b0,r0),(b1,r0),(b0,r1),(b1,r1)))
    require(sum(b0)>0 and sum(b1)>0,'no earned rate')
    return dict(daily=[original,volume,rate,both],
                weighted=[original,original*sum(b1)/sum(b0),both*sum(b0)/sum(b1),both],
                interaction=both-volume-rate+original,
                adjustment=both-Q(sum(b1)*sum(r1),len(r1)*3600000))
def trial():
    b0,r0,b,r=panel()
    counts=dict(equal=0,high=0,low=0)
    for x in product((360000,540000,720000),repeat=2):
        for y in product((200,400,600),repeat=2):
            d=compare(b0,r0,x,y)
            error=d['weighted'][2]-d['daily'][2]
            counts['equal' if not error else 'high' if error>0 else 'low']+=1
    return dict(base=compare(b0,r0,b,r),swap=compare(b0,r0,b,r[::-1]),rate_only=counts)
def entry(bp):
    require(bp is None or type(bp) is int,'offer')
    if bp is None:
        return dict(gain=5,price_error_bp=None,split=None)
    return dict(gain=5,price_error_bp=500-bp,split=[Q(bp,100),0,5-Q(bp,100)])
if __name__=='__main__':
    print(json.dumps(dict(trial=trial(),opening=[entry(x) for x in (400,0,None)]),default=str,indent=2))
