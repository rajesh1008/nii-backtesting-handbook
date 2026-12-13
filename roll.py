"""Controlled contamination, target excluded. Exact enumerations, seed for one illustration."""
from baseline import read,F,instant,need,itertools
import random,json
def source():
    return read('learn.csv','period receipt net')
def avg(a):
    need(len(a)>0,'empty fit')
    return F(sum(a),len(a))
def experiment(h,rows=None,seed=17):
    need(type(h)==int and h in (1,2),'horizon')
    rows=source() if rows is None else sorted(rows)
    need([m for m,_,_ in rows]==['2028-%02d'%i for i in range(1,11)],'calendar')
    for m,d,y in rows:
        need(instant(d).day>0 and m<d[:7] and d<='2028-11-30T12:00Z' and type(y)==int,'notice')
    rng=random.Random(seed)
    results=[]
    for target in range(5,11):
        month='2028-%02d'%target
        cut='2028-%02d-27T11:30Z'%(target-h)
        test=rows[target-1][2]
        eligible=[r for r in rows if r[1]<=cut]
        need(bool(eligible),'no history')
        pool=[r for r in rows if r[0]!=month]
        def fit(sample):
            pred=avg([x[2] for x in sample])
            return dict(months=sorted(x[0] for x in sample),future=sorted(x[0] for x in sample if x[1]>cut),
                        prediction=pred,loss=abs(test-pred))
        n=len(eligible)
        honest=fit(eligible)
        randomised=fit(rng.sample(pool,n))
        possible=[fit(s) for s in itertools.combinations(pool,n)]
        results.append(dict(target=month,cut=cut,actual=test,valid=honest,random=randomised,
            expected=avg([x['loss'] for x in possible]),choices=len(possible),
            clean=sum(not s['future'] for s in possible)))
    return dict(h=h,seed=seed,rows=results,valid=avg([x['valid']['loss'] for x in results]),
                random=avg([x['random']['loss'] for x in results]),expected=avg([x['expected'] for x in results]))
def rotations():
    x=[59,58,62,67]*2
    return [sum((i+1)*abs(y-x[i+j]) for i,y in enumerate((61,60,64,69))) for j in range(4)]
if __name__=='__main__':
    print(json.dumps(dict(rotations=rotations(),studies=[experiment(h) for h in (1,2)]),indent=2,default=str))
