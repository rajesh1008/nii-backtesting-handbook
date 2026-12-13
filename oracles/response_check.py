"""I21 cross-check. Compare paid levels with independent superposition and
direct least squares with incremental group means on the equal-move file."""
import sys,itertools,json
sys.path.insert(0,'.')
from pathlib import Path
from fractions import Fraction as Q
import response as r,trial as t
def check():
    out={}
    n=0
    for v in itertools.product((-100,-50,0,50,100),repeat=6):
        assert r.path(v)==r.slow(v)
        n+=1
    out['paths_with_prehistory']=n
    n=0
    for v in itertools.product((-100,0,100),repeat=6):
        m=[0,0,*v]
        for key in ('paid','target'):
            x=r.path(m,start=20,floor=10,mode=key,state=True)
            for j in range(1,len(v)):
                restart=r.path(m[j:],start=int(x[j-1][1]),floor=10,mode=key,state=True)
                assert restart==x[j:]
                n+=1
            if key=='target':assert [a for a,b in x]==[max(10,z) for z in r.slow(m,start=20)]
    out['restarts']=n
    sets=[(a,b,c) for a in range(7) for b in range(7) for c in range(7) if a+b+c==6]
    assert sorted(sets)==r.fit([20]*5,[12]*3)[1]
    assert all(sum(r.path([20,20,0,0,0],w))==300+6*w[1]+10*w[2] for w in sets)
    out['busy']=len(sets)
    out['otter']=sum([4*50000,8*100000,500000,2500000])
    assert out['otter']==r.otter(r.read('otter'),11)['bill']
    assert 1900000-1000000-700000==2200000-1300000-700000==out['otter']-3800000
    for name in ('stable','half','freeze'):
        d=t.read_trial(name)
        records=t.walk(d)
        sums=[0,0,0]
        counts=[0,0,0]
        totals=[0,0,0]
        start=300
        ratios=[20,80,80,80]+{'stable':[20,80,80,80,20,80],'half':[50]*6,'freeze':[0]*6}[name]
        for j,y in enumerate(ratios):
            side=-1 if j%4 in (2,3) else 1
            group=1 if j%4==0 else 2
            if j>=4:
                estimates=[0,Q(sums[0],counts[0]),Q(sums[group],counts[group])]
                rec=records[j-4]
                assert [start+side*x for x in estimates]==rec['levels']
                assert rec['actual']==(start+side*y)*1000
                totals=[a+abs(x-y)*1000 for a,x in zip(totals,estimates)]
            for i in (0,group):
                counts[i]+=1
                sums[i]+=y
            start+=side*y
        assert totals==t.scores(records)['absolute']
        out[name]=totals
    out['common_freeze_before']=65000+52000
    out['common_freeze_after']=out['common_freeze_before']+Q(260000,6)
    actual=t.walk(t.read_trial('freeze'))
    for i,key in [(2,'before'),(3,'after')]:
        assert sum(abs(row['levels'][1]*1000-row['actual']) for row in actual[:i])==out['common_freeze_'+key]
    return out
if __name__=='__main__':
    result=check()
    Path('evidence/response_check.json').write_text(json.dumps(result,default=str,indent=2)+'\n')
    print(result)
