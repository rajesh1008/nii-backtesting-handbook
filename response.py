"""O21 and D21, amounts in GBP, changes in bp, exact arithmetic."""
import json
from itertools import product
from fractions import Fraction as F
from desk import ROOT,Hold,require,checkdate
def read(name):
    return json.loads((ROOT/'data/response'/(name+'.json')).read_text())

def otter(d,hour):
    require(d['case']=='A' and d['year']==2028 and type(hour) is int and 9<=hour<=23,'scope')
    rows=d['term']
    require([r[0] for r in rows]==['first','second'] and [r[1] for r in rows]==[60,50],'terms')
    pending=[]
    bills=[]
    for key,m,start,arrival in rows:
        require(type(arrival) is int and 9<=arrival<=23,'receipt')
        if hour<arrival:
            pending.append(key)
            continue
        require(start is None or type(start) is int and start==5,'eligibility')
        bills.append(sum(F(m*(200 if start and i>=start else 100)*100,12) for i in range(1,13)))
    key,total,receipt=d['control']
    require(type(receipt) is int and 9<=receipt<=23,'control time')
    out={'hour':hour,'pending':pending,'control':total if hour>=receipt else None}
    if pending:return dict(out,status='WAIT terms')
    expected=bills+[2500000,0]
    out['bill']=sum(expected)
    if hour<receipt:return dict(out,status='WAIT control')
    require(key=='A' and total==out['bill'],'case or expense control')
    require(d['postings']==expected,'postings')
    return dict(out,status='reconciled',expense_delta=total-3800000)

def policy(d):
    require((d['product'],d['period'],d['issue'],d['used'])==
            ('Domestic Savings','2028Q2','2028-03-28T12:00Z','P'),'issue record')
    found=[r for r in d['cards'] if r['id']==d['used']]
    require(len(found)==1,'reference')
    c=found[0]
    require(c['role']=='forecast' and all(c[k]==d[k] for k in ('period','product')),'authority')
    times=[c[k] for k in ('input','made','approved','received')]+[d['issue']]
    for t in times:
        require(type(t) is str and len(t)==17,'UTC minute')
        checkdate(t)
    require(times==sorted(times),'chronology')
    require(c['tenths']==[6,0,0],'issued rule')
    return c['tenths']

def validate(m,w,start):
    require(type(m) in (list,tuple) and len(m)>=3 and all(type(x) is int for x in m),'two prior changes and target')
    require(type(start) is int and type(w) in (tuple,list) and len(w)==3 and
            all(type(x) is int and x>=0 for x in w) and sum(w)<=10,'rule')

def path(m,w=(2,3,1),start=100,floor=None,mode='paid',state=False):
    validate(m,w,start)
    require(mode in ('paid','target') and (floor is None or type(floor) is int and (mode=='target' or start>=floor)),'floor')
    last=start
    history=[]
    for i in range(2,len(m)):
        change=F(sum(m[i-j]*k for j,k in enumerate(w)),10)
        proposed=last+change
        paid=proposed if floor is None else max(proposed,floor)
        last=paid if mode=='paid' else proposed
        history.append((paid,last) if state else paid)
    return history

def slow(m,w=(2,3,1),start=100):
    validate(m,w,start)
    def cumulative(age):
        return sum(w[:max(0,age+1)])
    return [start+sum(F(x*(cumulative(t-i)-cumulative(1-i)),10)
                      for i,x in enumerate(m)) for t in range(2,len(m))]

def grid():
    return [w for w in product(range(11),repeat=3) if sum(w)<=10]

def fit(m,changes,loss='decision',candidates=None):
    require(len(m)==len(changes)+2 and all(type(x) is int for x in changes) and
            loss in ('decision','bill','end'),'fit')
    def cost(w):
        y=path(m,w,0)
        if loss=='end':return abs(y[-1]-sum(changes))
        if loss=='bill':return sum(abs(v-sum(changes[:i+1]))*1000 for i,v in enumerate(y))
        return sum((v-u-x)**2 for u,v,x in zip([0]+y,y,changes))
    values={w:cost(w) for w in grid() if candidates is None or w in candidates}
    require(values,'empty set')
    best=min(values.values())
    return best,sorted(w for w,v in values.items() if v==best)

def pooled(plus,lo,hi):
    require(type(plus) is int and 0<=plus<=120,'amount')
    return F((120-plus)*lo+plus*hi,120)

def run():
    d=read('otter')
    out={'otter':[otter(d,t) for t in (9,10,11)]}
    d['control']=['O20',4700000,11]
    try:otter(d,11)
    except Hold as e:out['old']=str(e)
    else:raise AssertionError
    cards=read('cards')
    out['approved']=policy(cards)
    cards['cards'][0]['input']='2028-04-02T00:00Z'
    try:policy(cards)
    except Hold as e:out['late']=str(e)
    else:raise AssertionError
    out['reversal']=path([0,0,100,-50,0,0])
    out['alternatives']=[fit([20]*5+[0]*i,[12]*3+[8,2][:i]) for i in range(3)]
    out['loss']={key:fit([0,0,100,0,0],[24,24,12],key) for key in ('decision','bill','end')}
    out['minimum']={k:path([0,0,-100,0,0,100,0,0],start=20,floor=10,mode=k,state=True) for k in ('paid','target')}
    out['branches']=[pooled(*x) for x in [(66,140,340),(30,200,400),(48,170,370)]]
    return out
if __name__=='__main__':print(json.dumps(run(),indent=2,default=str))
