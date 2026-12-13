"""Period and claim conservation. Pounds. The September base excludes S."""
from collections import Counter
import json
def cards(sep,october):
    target=[('Sep','S'),('Sep','T'),('Oct','O')]
    seen=[('Sep',x) for x in sep]+[('Oct',x) for x in october]
    missing=Counter(target)-Counter(seen)
    extra=Counter(seen)-Counter(target)
    return dict(sep=93000+1000*len(sep),oct=82000+1000*len(october),
                missing=sorted(missing.elements()),extra=sorted(extra.elements()),ok=not (missing or extra))
def skerry(cash=103000,capital=90000,fee=600,paid=12400,start=2400,end=1800,writeoff=0,rolled=0,advice=11800,cost=4300):
    if any(type(x)!=int or x<0 for x in (cash,capital,fee,paid,start,end,writeoff,rolled,advice,cost)):raise ValueError('unsigned pounds')
    gap=cash-capital-fee-paid
    earned=end-start+paid+writeoff+rolled
    reason=[]
    if gap:reason.append('servicer')
    if earned!=advice:reason.append('accrual control')
    err=None if reason else earned-cost-8000
    return dict(owners=reason,cash_gap=gap,implied=earned,advice_gap=advice-earned,
                net=None if reason else earned-cost,error=err,refer=abs(err)>=500 if err is not None else None)
if __name__=='__main__':
    print(json.dumps(dict(boundary=[cards(*p) for p in [('SSTO',''),('SST','O'),('ST','O'),('SS','O'),('SSTO','O')]],
      specialist=[skerry(),skerry(writeoff=800),skerry(writeoff=800,advice=12600),skerry(rolled=900,advice=12700),skerry(cash=103001)]),indent=2))
