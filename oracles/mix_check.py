"""Independent small-case arithmetic and event checks. Run at project root."""
import sys,json,itertools
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,'.')
import overnight as n,paid_days as p,fixed_book as f

def check():
    trace={}
    for m in range(60):
        r=n.report(n.load(),m)
        assert r['deliveries']==sum(m>=i for i in (2,5,6,7,9))
        assert r['postings']==sum(m>=i for i in (2,5,6,7))
        assert (r['status']=='BALANCED')==(m>=11)
    trace['cuts']=60
    d=n.load()
    orders=0
    for order in itertools.permutations(d['messages']):
        x=n.report(dict(d,messages=list(order)),11)
        assert x['gross']==25+5 and x['net']==40-20
        orders+=1
    trace['orders']=orders
    for i in range(1,361):
        path=[(1,i,20,360)] if i>1 else []
        a=p.calendar(path+[(i,361,56,360)])
        assert a['expense']==720000+3600*(361-i)
    trace['starts']=360
    for name,rows in p.inputs().items():
        paid=[(q,r) for a,b,q,r in rows for i in range(a,b)]
        calc=p.calendar(rows)
        assert len(paid)==360
        assert sum(F(q*r*5,18) for q,r in paid)==calc['expense']
        assert sum((q-calc['average_m'])*(r-calc['quote_bp'])*F(5,18) for q,r in paid)==calc['paired_gbp']
    trace['daily']=1080
    bottom=10**8
    top=0
    for i in range(200001):
        bill=p.bands([i,200000-i])
        assert bill==sum(x*(4 if x>=100000 else 2) for x in (i,200000-i))
        bottom=min(bottom,bill)
        top=max(top,bill)
    assert (bottom,top)==(600002,800000)
    trace['allocations']=200001
    trace['range_pence']=[bottom,top]
    for k in range(11):
        assert p.saving(k)==37000*k-270000
    trace['retention']=11
    assert (347*60+452*20+412*20)==38100
    assert (347*80+412*20)==36000
    assert p.run()['survivors'][-1]==381
    assert p.run()['crown'][2][1]==1200000+2400000
    for name,amounts,quotes in [('Larch',[[60,60,0],[40,60,20]],[0,300,600]),('Otter',[[70,90,40],[140,110,50]],[0,200,500])]:
        for customer in (True,False):
            last=2 if customer else 3
            a,b=[v[:last] for v in amounts]
            prices=quotes[:last]
            weighted=sum((F(j,sum(b))-F(i,sum(a)))*r for i,j,r in zip(a,b,prices))
            c=f.bridge(f.load(name),customer)
            assert c['mix_bp']==weighted
            assert sum(c['mix'].values())==weighted*sum(b)*100
            assert c['nii']==sum((i-j)*r*100 for i,j,r in zip(a,b,prices))
            trace[name+(' customers' if customer else ' all')]=[str(weighted),c['nii']]
    return trace
if __name__=='__main__':
    data=check()
    Path('evidence/mix_check.json').write_text(json.dumps(data,indent=2)+'\n')
    print(data)
