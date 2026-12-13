"""Chapter 10 institutional changes. Simulations under stated local rules only."""
import json
from fractions import Fraction as Q
import baseline,compare_months,marlow
from vintage import instant,need
def updates(y=6100,receipt='2026-05-06T10:00Z'):
    instant(receipt)
    need(receipt>='2026-05-06T10:00Z','premature')
    april=compare_months.comparison()['rows'][0]['actual']
    flash=compare_months.comparison(sensitivity=True)['rows'][0]['actual']
    march=compare_months.comparison()['rows'][1]['forecasts']['latest']
    return [(cut,values,[y-v for v in values]) for cut in ('2026-05-05T12:00Z','2026-05-06T12:00Z')
            for values in ([april,april] if receipt<=cut else [flash,march],)]
def quay(notice='2026-08-29T09:00Z',repaid=True,valid=True):
    desk=compare_months.lender(compare_months.load('lender.csv'))
    q=desk['forecast']
    y=desk['actual'] if repaid else q
    allow=valid and notice is not None and instant(notice)<=instant('2026-08-28T11:50Z')
    predicted=[q,q-200,q-500*allow]
    return dict(y=y,forecasts=predicted,errors=[y-v for v in predicted],eligible=allow)
def group(cut='2028-10-05T12:00Z',cost=0):
    instant(cut)
    need(cost in (0,3),'cost instruction')
    r=marlow.combine(associated=cost)
    p=[r['plan'],50+23*Q(75,100),50+23*Q(80,100)]
    result={}
    for name,at,y in [('reported','2028-10-04T10:00Z',r['external']),
        ('original','2028-10-05T12:00Z',r['same_pool']+p[0]),
        ('fixed','2028-10-05T12:00Z',r['fixed']+p[0])]:
        result[name]=[int((y-x)*1000) for x in p] if cut>=at else None
    return result
def penalties(w=1,final=False):
    need(type(w) in (int,Q) and w>=0,'exact non-negative')
    rows=[r for r in baseline.build() if not final or r['h']==1]
    return {k:sum(e if e>=0 else -w*e for e in [r['errors'][k] for r in rows]) for k in baseline.METHODS}
def rectangle(exclude=None,remove=None):
    panel=baseline.build()
    costs={}
    for vintage in ('June','final'):
        for method in ('last','model'):
            cells=[r for r in panel if (r['h']==1 if vintage=='final' else r['key'][0][5:7]=='06') and r['key'][1]!=exclude]
            costs[vintage+' '+method]=None if method=='model' and any(r['key']==remove for r in cells) else sum(abs(r['errors'][method]) for r in cells)
    return costs
if __name__=='__main__':
    print(json.dumps(dict(domestic=[updates(x) for x in (6100,5900,6120)]+[updates(receipt='2026-05-06T13:00Z')],
        notices=[quay(),quay('2026-08-28T11:55Z'),quay('2026-08-28T11:50Z'),quay(None,False),quay('2026-08-28T11:50Z',False)],
        group=[group('2028-10-02T12:00Z'),group('2028-10-04T10:00Z'),group(),group(cost=3)],
        penalty={str(w):[penalties(w),penalties(w,True)] for w in (0,Q(2,11),1,Q(7,4),Q(19,10),2)},
        four=[rectangle(),rectangle('2028-09'),rectangle(remove=baseline.t.LOST)]),default=str,indent=2))
