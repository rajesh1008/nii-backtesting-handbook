from pathlib import Path
import sys,itertools,json
sys.path.insert(0,'.')
from slips import grid,bounds
def audit():
    rows=grid()
    assert len(rows)==81
    for r,(income,cost) in zip(rows,itertools.product(range(8000,12001,500),range(2000,6001,500))):
        a=income-10000
        b=4000-cost
        assert r['contributions']==[a,b] and r['gap']==income-cost-6000
        assert r['refer']==(income<=9000 or income>=11000 or cost<=3000 or cost>=5000)
        assert r['offset']==(min(abs(a),abs(b)) if a*b<0 else 0)
        assert r['squared']==(r['total']**2+(abs(a)-abs(b))**2)//2
    intervals=list(itertools.combinations_with_replacement(range(-4,5),2))
    tests=0
    for i,c,g in itertools.product(intervals,intervals,range(-9,10)):
        pairs=[(x,y) for x in range(i[0],i[1]+1) for y in range(c[0],c[1]+1) if x-y==g]
        got=bounds(g,i,c)
        assert got['count']==len(pairs)
        if pairs:
            assert tuple(v[0] for v in [got['income'],got['cost']])==pairs[0]
            assert tuple(v[1] for v in [got['income'],got['cost']])==pairs[-1]
        tests+=1
    zero=[r for r in rows if r['gap']==0]
    return dict(bound_checks=tests,grid=len(rows),net_zero=len(zero),offsetting=sum(r['perfect_cancellation'] for r in zero),referred=sum(r['refer'] for r in zero))
if __name__=='__main__':
    r=audit()
    print(r)
    Path('evidence/slip_check.json').write_text(json.dumps(r,indent=2))
