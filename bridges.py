"""Rowan split in pounds. Port bridge in thousands. Independent fixtures."""
from rowan import ROOT,require,Hold
from fractions import Fraction
import csv,json

def split(move=21,draw=21):
    require(type(move) is type(draw) is int and 1<=move<=31 and 1<=draw<=31,'opening')
    cuts=sorted({1,move,draw,31})
    return [(a,b,'Home' if a<move else 'Flex',(b-a)*(200 if a<draw else 600))
            for a,b in zip(cuts,cuts[1:])]

def allocate(parts,move=21,parent=10000):
    require(type(move) is int and 1<=move<=31 and type(parent) is int,'contract')
    totals=dict(Home=0,Flex=0,pending=0)
    start=1
    for a,b,tag,x in parts:
        require(type(a) is type(b) is type(x) is int and x>=0 and start==a<b<=31,'coverage')
        require(tag in totals,'product')
        require(tag=='pending' or (tag=='Home' and b<=move) or (tag=='Flex' and a>=move),'rights')
        totals[tag]+=x
        start=b
    require(start==31 and sum(totals.values())==parent,'parent')
    return totals

def port():
    with (ROOT/'data/rowan/port.csv').open(newline='') as f:
        rows=csv.DictReader(f)
        require(rows.fieldnames==['line','account','facility','role','amount','link'],'header')
        out=[]
        for r in rows:
            r['amount']=int(r['amount'])
            out.append(r)
        return out

def bridge(rows,kplan=1):
    require(type(kplan) is int and kplan>=0,'plan')
    ids={r['line']:r for r in rows}
    require(len(ids)==len(rows)==8 and set(ids)=={f'P{i}' for i in range(1,9)},'population')
    control=[('W','L7','income',12,'T7'),('E','L7','income',8,'T7'),
             ('K','K','income',2,'original'),('K','K','income',-1,'P3'),
             ('S','S','cost',-6,'deposit'),('W','INT','internal',3,'I6'),
             ('E','INT','internal',-3,'I6'),('F','F','fee',2,'fee')]
    for i,want in enumerate(control,1):
        r=ids[f'P{i}']
        require(type(r['amount']) is int and tuple(r[k] for k in ('account','facility','role','amount','link'))==want,'control '+str(i))
    raw=sum(r['amount'] for r in rows)
    gross=sum(abs(r['amount']) for r in rows)
    external=[r for r in rows if r['role'] in ('income','cost')]
    actual=sum(r['amount'] for r in external)
    require(raw==17 and gross==37 and actual==raw-ids['P8']['amount']==15,'bridge')
    plan={'L7':20,'K':kplan,'S':-6}
    result={}
    for view,keep in [('all',set(plan)),('office',{'K','S'}),('live',{'S'}),('continuing',{'L7','S'})]:
        p=sum(plan[i] for i in keep)
        a=sum(r['amount'] for r in external if r['facility'] in keep)
        result[view]=dict(planned=p,actual=a,error=a-p,out_plan=sum(plan.values())-p,
                          out_actual=actual-a,lines=sorted(r['line'] for r in external if r['facility'] in keep))
    return dict(raw=raw,gross=gross,views=result)

if __name__=='__main__':
    print(json.dumps(dict(split=allocate(split()),changed=allocate(split(22),22),
        initial=bridge(port()),exception=bridge(port(),4)),indent=2))
