"""Independent enumeration and paper controls. Run from NII."""
import sys,json,itertools,collections
from fractions import Fraction as F
from pathlib import Path
sys.path.insert(0,'.')
from lost import possible
from vintage import distance,visible,review,migrated
from triangle import panel,feed,order
from other_desks import loan,group
from rate_cut import pick
from inlet import solve
stats={}
def triples(targets):
    buckets=collections.Counter()
    for a,b,c in itertools.product(range(60,75),repeat=3):
        buckets[a+b+c,abs(a-targets[0])+abs(b-targets[1])+abs(c-targets[2])]+=1
    return buckets
out=collections.Counter()
for (i,e),m in triples((60,64,69)).items():
    for (j,d),n in triples((64,69,69)).items():
        if i+j==398:out[e+d]+=m*n
p=possible()
assert {k:v[0] for k,v in p.items()}==out
for loss,(_,w) in p.items():
    assert sum(w)==398 and sum(abs(a-b) for a,b in zip(w,(60,64,69,64,69,69)))==loss
assert set(out)==set(range(3,58,2))
stats['lost_files']=sum(out.values())
stats['triple_counts']=dict(sorted(out.items()))
stats['calendar']=0
months=[f'{y}-{m:02}' for y in range(2027,2031) for m in range(1,13)]
for i,m in enumerate(months):
    for j,t in enumerate(months):
        assert distance(m+'-20T12:00Z',t)==j-i
        stats['calendar']+=1
stats['subsets']=0
original=feed()
assert sorted(k for k,_,_ in original)==order()
expected=[1,-1,-10,3,-2,1,5,-1,-1,1]
for bits in itertools.product([True,False],repeat=10):
    returns=[row for b,row in zip(bits,original) if b]
    x=panel(returns=list(reversed(returns)))
    assert len(x)==10 and [r['error'] for r in x]==[e if b else None for b,e in zip(bits,expected)]
    assert [r['delivery'] for r in x]==['on time' if b else 'missing' for b in bits]
    stats['subsets']+=1
for k in range(1,32):
    assert loan(k)==sum(600 if i<k else 100 for i in range(1,31))-5000
stats['settlement']=31
for i in range(101):
    for key in 'AB':
        assert group(key,fx=F(i+50,100))['error']==F(7600+55*(i+50)-12000,100)
stats['translation']=202
for m in range(120):
    cut='2028-05-29T%02d:%02dZ'%(12+m//60,m%60)
    assert pick(cut)==(['R1','4000'] if m<67 else ['R2','5000'])
    assert pick(cut,clock='issued')[1]==('4000' if m<60 else '5000')
stats['minutes']=120
for first,second in [('GP','GA'),('GA','GP')]:
    db=migrated((first,second))
    assert [r['ref'] for r in visible(db,'2028-07-02T09:09Z')]==[first]
    assert {k:v['error'] for k,v in review(db).items()}=={'GA':56-52,'GP':56-60}
    db.close()
stats['orders']=2
x=solve()['rows']
assert [r['error'] for r in x]==[1,-2,2,-1,-2,None]
assert sum(r['refer'] for r in x if r['state']=='score')==3
stats['inlet_rows']=len(x)
Path('evidence/vintage_check.json').write_text(json.dumps(stats,indent=2))
print(stats)
