"""Alternative calculations for G19, M19, K19 and D19. No external API."""
import sys,json
sys.path.insert(0,'.')
from fractions import Fraction as F
from itertools import product
from pathlib import Path
import offers as o,marlow_return as m,kiln as k,funding_mix as f
from desk import Hold
def run():
    stats={}
    trials=0
    for ceiling,floor,early in product(range(90,111),range(90,111),(False,True)):
        result=o.crossing(90,110,(1,ceiling),(floor,200),early=early)
        expected={}
        for n in range(1,201):
            if n>ceiling or n<floor:continue
            old=4*n if n<=100 else 3*n
            new=n*F(9 if n<(100 if early else 101) else 7,2)
            expected[n]=[360,old,new,385]
        assert {n:p['levels'] for n,p in result['paths'].items()}==expected
        assert result['qualifying']==[n for n,v in expected.items() if v[2]-v[1]>=50]
        for p in result['paths'].values():assert p['use']+p['terms']==25
        trials+=1
    stats['offer_pairs']=trials
    rows=m.read()
    for mask in range(64):
        r=m.group([x for j,x in enumerate(rows) if mask&(1<<j)])
        assert r['state']==('full' if mask==63 else 'common' if mask==47 else 'hold')
    stats['group_subsets']=64
    for x,y in product(range(70,91),repeat=2):
        data=m.read()
        data[-1].update(plan=str(x),close=str(y))
        z=m.group(data)
        assert z['levels']==[40*x-2000,55*x-2500,55*y-2500,55*y-2100]
        for key in ['currency_first','currency_last']:
            assert sum(z[key])==55*y-40*x
    stats['factor_pairs']=441
    assert m.split()['local']['values']==(-F(4500,91),F(4500,91))
    assert m.split()['central']['values']==(-F(400,9),F(400,9))
    z=m.mere()
    assert z['01']['price']+z['12']['price']==[1,1,-2,-2]
    assert z['02']['price']==[-3,1]
    hits=set()
    for n,h in product(range(31),repeat=2):
        days=k.DAYS+('2028-07-01',)
        x=k.review(dict(k.read(),repay=days[n],effective=days[h]))
        last=40*n+20*max(n-h,0)
        hits.add(last)
        assert x['levels']==[1200,40*n,1800-20*h,last]
        assert x['joint']==-20*(30-max(h,n))
        assert sum(x['volume_first'])+x['residual']==-695
    assert 505 not in hits and all(i%20==0 for i in hits)
    stats.update(calendars=961,distinct_bills=len(hits))
    temp=k.calendar(k.read())
    temp[7]=('2028-06-08',360000,390000,400,600)
    assert k.price(temp)==[1200,F(1210,3),1700,505]
    for j in range(30):
        try:k.price(temp[:j]+temp[j+1:])
        except Hold as e:assert str(e)=='missing '+k.DAYS[j]
        else:raise AssertionError(j)
    stats['lost_days']=30
    for n in range(101):
        net=(100-n)*52+12*n
        margin=net/10
        assert f.report()['sweep'][n]==margin
        assert (net<4200)==(n>25)
    stats['margin_points']=101
    count=0
    for a,b,quote in product(range(101),range(101),(0,350,400)):
        start=f.book((100-a,0,500),(a,400,500),100)
        end=f.book((100-b,0,520),(b,quote,520),100)
        r=f.bridge(start,end)
        assert r['mix']==(b-a)*4 and r['within']==F(a*(quote-400),100)
        assert r['joint']==F((b-a)*(quote-400),100)
        assert 10*r['change']==F(quote*b,10)-40*a
        count+=1
    stats['share_pairs']=count
    for e in range(101):
        expected=set()
        for stay in range(81):
            if 0<=e-stay<=20:expected.add(((stay,80-stay),(e-stay,20-e+stay)))
        assert set(f.flows(80,20,e,100-e))==expected
    stats['closing_registers']=101
    assert F(20000000*400+40000000*400,3600000)==F(20000,3)
    return stats
if __name__=='__main__':
    ans=run()
    Path('evidence/return_check.json').write_text(json.dumps(ans,indent=2))
    print(ans)
