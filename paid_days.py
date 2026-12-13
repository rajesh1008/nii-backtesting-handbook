"""C020 calendar and price experiments. All results before rounding."""
from fractions import Fraction as F
import json
from desk import ROOT,require

def inputs():
    return json.loads((ROOT/'data/overnight/calendar.json').read_text())

def calendar(rows):
    end=1
    units=quotes=product=0
    for r in rows:
        require(type(r) in (list,tuple) and len(r)==4 and all(type(i) is int for i in r),'interval')
        a,b,x,p=r
        require(a==end and a<b<=361 and 0<=x<=100,'calendar')
        end=b
        units+=x*(b-a)
        quotes+=p*(b-a)
        product+=x*p*(b-a)
    require(end==361,'coverage')
    avg=F(units,360)
    price=F(quotes,360)
    expense=F(product*100,360)
    return dict(average_m=avg,quote_bp=price,expense=expense,
                paired_gbp=expense-avg*price*100,
                savings_bp=expense/(avg*100) if avg else None,book_bp=expense/10000)

def replace(stock,outgoing,incoming):
    # (quantity in £m, bp) by contract lot
    def total(items):
        require(type(items) is dict and all(type(k) is str and k and type(v) in (list,tuple)
                and len(v)==2 and all(type(n) is int for n in v) and v[0]>0 for k,v in items.items()),'lot')
        return sum(v[0] for v in items.values())
    size=total(stock)
    require(size>0 and type(outgoing) is dict and type(incoming) is dict and not (stock.keys() & incoming.keys()),'book')
    total(incoming)
    result=dict(stock)
    for k,n in outgoing.items():
        require(k in stock and type(n) is int and 0<n<=stock[k][0],'maturity')
        q,bp=stock[k]
        if n==q:del result[k]
        else:result[k]=(q-n,bp)
    result.update(incoming)
    require(total(result)==size,'replacement')
    return result,F(sum(q*p for q,p in result.values()),size)

def bands(pounds,mode='whole'):
    require(mode in ('whole','strict','excess') and type(pounds) in (list,tuple) and
            all(type(x) is int and x>=0 for x in pounds),'account')
    extra=sum(max(0,x-100000) if mode=='excess' else x*int(x>=100000+(mode=='strict')) for x in pounds)
    return 2*(sum(pounds)+extra) # pence

def sterling(halves):
    require(type(halves) is list and len(halves)==2 and all(type(r) is tuple and len(r)==3
        and all(type(v) is int for v in r) and r[0]>0 and r[2]>0 for r in halves),'FX basis')
    # m local units, bp, pence per unit
    balance=sum(F(q*fx*10000,2) for q,p,fx in halves)
    bill=sum(F(q*p*fx,2) for q,p,fx in halves)
    return balance,bill,bill*10000/balance

def saving(kept,price=230,fee=0,minimum=0):
    require(all(type(v) is int and v>=0 for v in (kept,price,fee,minimum)) and kept<=10,'offer')
    draw=10-kept
    require(not draw or draw>=minimum,'excess cash')
    return 2400000+fee-((90+kept)*price*100+draw*60000+(fee if draw else 0))

def run():
    a,p=replace({'old':(100,347)},{'old':20},{'first':(20,452)})
    b,q=replace(a,{'old':20},{'next':(20,412)})
    return dict(days={k:calendar(r) for k,r in inputs().items()},survivors=[a,p,b,q],
        pence={k:[bands(x,k) for x in ([100000,100000],[100001,99999],[180000,20000])]
               for k in ('whole','strict','excess')},
        crown=[sterling([(100,500,x)]*2) for x in (60,80)]+[sterling([(100,400,60),(100,600,80)])],
        saved=[saving(i) for i in range(11)])
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
