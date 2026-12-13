"""D15. Generate the order independently. Amounts are GBP thousands for DN."""
from vintage import need,instant,distance,DATA
import csv,json
from fractions import Fraction
from itertools import groupby
END='2028-11-03T12:00Z'
LATE='2028-10-04T09:00Z'
LOST=('2028-06-27T12:00Z','2028-09')
def order():
    return [(f'2028-{o:02}-27T12:00Z',f'2028-{t:02}') for o in range(6,10) for t in range(o+1,11)]
def feed():
    with (DATA/'d.csv').open(newline='') as f:
        rows=csv.reader(f)
        need(next(rows)==['origin','Jul','Aug','Sep','Oct'],'header')
        records=list(rows)
        need(all(len(r)==5 for r in records),'ticket width')
        return [((o,'2028-%02d'%t),int(v),o[:11]+'12:05Z') for o,*vs in records
                for t,v in enumerate(vs,7) if v!='']
def certs():
    with (DATA/'cert.csv').open(newline='') as f:
        rows=csv.reader(f)
        need(next(rows)==['target','release','known','actual'],'certificate header')
        return [(t,k,d,int(x)) for t,k,d,x in rows]
def due(t):
    return '2028-%02d-03T10:00Z'%(int(t[-2:])+1)
def panel(at=END,returns=None,closes=None,decision=None):
    """Trial dates only. decision is a timestamp of independently accepted historical recovery."""
    instant(at)
    if decision is not None:instant(decision)
    need(decision is None or decision>=LATE,'recovery time')
    promises={}
    for key,money,rc in feed() if returns is None else returns:
        need(key in order() and type(money)==int and instant(rc)>=instant(key[0]),'ticket')
        if rc<=at:promises.setdefault(key,[]).append((rc,money))
    actual={}
    for t,k,d,x in certs() if closes is None else closes:
        need(t in {v for _,v in order()} and k=='J%dD'%int(t[-2:]) and type(x)==int,'certificate')
        need(instant(d)>=instant(due(t)),'premature certificate in D15')
        if d<=at:
            need(t not in actual,'duplicate close')
            actual[t]=(k,x)
    result=[]
    for key in order():
        o,t=key
        cutoff=o[:11]+'13:00Z'
        hits=promises.get(key,[])
        first=min(hits)[0] if hits else None
        values={m for _,m in hits}
        flag='future' if at<o else 'open' if at<cutoff else 'missing'
        if first:flag='on time' if first<=cutoff else 'late'
        if len(values)>1:flag='conflict'
        recovered=bool(flag=='late' and key==LOST and first==LATE and decision and decision<=at and values=={74})
        y=actual.get(t)
        value=next(iter(values)) if len(values)==1 else None
        err=y[1]-value if y and (flag=='on time' or recovered) else None
        result.append(dict(origin=o,target=t,h=distance(o,t),forecast=value,delivery=flag,
              arrivals=len(hits),recovered=recovered,release=y[0] if y else 'missing' if at>=due(t) else 'future',error=err))
    return result
def summary(rows):
    e=[x['error'] for x in rows if x['error'] is not None]
    return dict(n=len(e),signed=sum(e),absolute=sum(map(abs,e)),mae=str(Fraction(sum(map(abs,e)),len(e))) if e else None)
def collapse(rows,field='target'):
    out=[]
    for _,g in groupby(sorted(rows,key=lambda x:x[field]),key=lambda x:x[field]):
        out.append(max(g,key=lambda x:x['origin']))
    return out
def altered():
    return [(k,x,LATE if k==LOST else t) for k,x,t in feed()]
if __name__=='__main__':
    at='2028-10-03T12:00Z'
    base=panel()
    late=altered()
    print(json.dumps(dict(full=base,all=summary(base),last=summary(collapse(base)),
        on_time=summary(panel(END,late)),october=panel(at,late),
        absent=panel(at,late,certs()[:2]),recovered=panel(END,late,decision='2028-10-04T10:00Z'),
        by_horizon={h:summary([x for x in base if x['h']==h]) for h in range(1,5)}),indent=2))
