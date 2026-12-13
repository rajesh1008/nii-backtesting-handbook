"""Quay and Sound. Closed, separate hypothetical histories. GBP and annual bp."""
from fractions import Fraction as F
import json
from desk import ROOT,checkdate,require
TERMS={'Quay':(6,60,800,20,600,300,500),'Sound':(3,48,900,12,500,300,600)}

def read():
    return json.loads((ROOT/'data/continuity/notices.json').read_text())

def project(name='Quay',opening=None,amount=None,limit=60,delay=0):
    require(name in TERMS,'book')
    n,large,coupon,small,other,funding,reinvest=TERMS[name]
    require(type(limit) is int and limit>=0 and type(delay) is int and delay>=0,'destination')
    if opening is None:
        require(amount is None and delay==0,'unfunded placement')
        opening=n+1
        amount=0
    else:
        require(type(opening) is int and 1<=opening<=n,'opening')
        if amount is None:amount=large
        require(type(amount) in (int,F) and 0<=amount<=large,'principal')
    rows=[]
    for i in range(1,n+1):
        received=amount if i>=opening else 0
        loan=min(received,limit) if i>=opening+delay else 0
        cash=received-loan
        outstanding=large-received
        income=F(100,12)*(outstanding*coupon+small*other+loan*reinvest+cash*200)
        cost=F(100,12)*(large+small)*funding
        rows.append(dict(month=i,old=outstanding,cash=cash,new=loan,income=income,expense=cost,nii=income-cost))
    return dict(rows=rows,total=sum(r['nii'] for r in rows))

def compare(cut,item):
    label,key,received,verified,delivered,binding,used=item
    require(key=='Q60' and type(binding) is bool and type(used) is bool,'scope')
    for x in (cut,received,verified,delivered):
        require(type(x) is str and len(x)==17,'UTC minute')
        checkdate(x)
    require(received<=verified<=delivered,'sequence')
    eligible=binding and delivered<=cut
    original=project(opening=4 if used else None)['total']
    replay=project(opening=4 if eligible else None)['total']
    actual=project(opening=4,delay=1)['total']
    return dict(case=label,eligible=eligible,issued=original,replay=replay,actual=actual,
                score=actual-original,replay_error=actual-replay,exception=eligible!=used)

def expectation(p=F(3,5),limit=30):
    require(type(p) in (int,F) and 0<=p<=1,'probability')
    weighted=p*project(opening=4,limit=limit)['total']+(1-p)*project()['total']
    shortcut=project(opening=4,amount=p*60,limit=limit)['total']
    return weighted,shortcut,shortcut-weighted

def run():
    d=read()
    return dict(cases=[compare(d['cut'],x) for x in d['cases']],payment=project(opening=4,delay=1),
                sensitivity=[expectation(limit=i) for i in range(61)],
                sound=[project('Sound',o,limit=k) for o in (None,2) for k in (48,24)])
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
