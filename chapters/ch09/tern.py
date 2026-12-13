"""Reference solution for the independent packet. Run only after submitting."""
import csv,json
from collections import Counter
from weir import ROOT
from vintage import instant
def records():
    with (ROOT/'data/weir/tern.csv').open(newline='') as f:
        c=csv.reader(f)
        if next(c)!=['id','office','other','code','ref','gbp000']:raise ValueError('header')
        return [(*r[:-1],int(r[-1])) for r in c]
def assess(rows,scope='Harbour',at='2028-10-04T11:00Z'):
    instant(at)
    members={'Harbour':'PH','Channel':'PS'}[scope]
    if at<'2028-10-02T10:00Z':return {'state':'pending','error':None}
    cert=at>='2028-10-04T11:00Z'
    if not cert and scope!='Harbour':return {'state':'pending','error':None}
    control=[('P','Buyer','I','L',50),('P','Saver','E','D',-10),('P','H','F','X',-6),
             ('P','S','F','Y',-3),('P','Buyer','V','B',4),('P','Buyer','C','L',-2),
             ('H','P','F','X',6),('H','Saver','E','G',-1),('S','P','F','Y',3)]
    expected={f'{j:02d}':r for j,r in enumerate(control,1) if cert or j!=6}
    rows=list(rows)
    counts=Counter(r[0] for r in rows)
    missing=sorted(expected.keys()-counts.keys())
    exceptions=[(k,'missing') for k in missing]
    dest=[]
    for row in rows:
        k,o,c,role,link,a=row
        if type(a)!=int:raise ValueError('unit')
        if counts[k]!=1 or row[1:]!=expected.get(k):
            kind='unresolved'
            exceptions.append((k,kind))
        elif o not in members:kind='outside'
        elif role=='V':kind='service'
        elif role=='F' and c in members:kind='inside'
        else:kind='external'
        dest.append((k,kind,a))
    total=sum(x[-1] for x in rows)
    gross=sum(abs(x[-1]) for x in rows)
    result=dict(raw=total,gross=gross,rows=dest,exceptions=exceptions)
    if exceptions or (total,gross)!=((41,85) if cert else (43,83)):
        return dict(result,state='hold',error=None,refer=None)
    amount=sum(x for k,b,x in dest if b=='external')
    plan=30+(6 if scope=='Harbour' else 2)
    return dict(result,state='certified' if cert else 'preliminary',amount=amount,
                error=amount-plan,refer=abs(amount-plan)>=2 if cert else None)
if __name__=='__main__':
    r=records()
    print(json.dumps([assess([x for x in r if x[0]!='06'],at='2028-10-02T10:00Z')]+
     [assess(x,s) for s in ('Harbour','Channel') for x in (r,r[:6]+r[7:],r[:6]+[(*r[6][:4],'Y',6)]+r[7:])],indent=2))
