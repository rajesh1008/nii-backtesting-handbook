"""C016 alternative checks. Run from NII, Python with assertions enabled."""
import sys,json,itertools as it
from fractions import Fraction as Q
from pathlib import Path
sys.path.insert(0,'.')
import weir,weir_time,marlow,boundary,tern
if not __debug__:raise RuntimeError('enable assertions')
out={}
rows=weir.load()
expect={'L':96,'F':7,'D':-27,'A':-5,'B':5}
assert {k:a for k,*_,a in rows}==expect
for mode in ('group','branch'):
    n=0
    for bits in it.product((False,True),repeat=5):
        r=[x for x,y in zip(rows,bits) if y]
        a=weir.bridge(r,mode)
        v=[expect[x[0]] for x in r]
        assert a['received']==[len(v),sum(v),sum(map(abs,v))]
        assert (a['actual'] is None)==(len(r)<5)
        assert sorted(l['entry'] for l in a['lines'] if l['seq'] is None)==sorted(set(expect)-{x[0] for x in r})
        n+=1
    out[mode+'_subsets']=n
    n=0
    for r in it.permutations(rows):
        a=weir.bridge(r,mode)
        assert a['actual']==(96-27 if mode=='group' else 71-7)
        assert a['error']==(-3 if mode=='group' else -2)
        assert all(r[l['seq']-1][0]==l['entry'] for l in a['lines'])
        n+=1
    out[mode+'_orders']=n
n=0
for bp in range(0,1201,5):
    for days in range(31):
        daily=Q(100*bp,360)
        value=sum([daily]*days)
        assert value==weir.charge(bp=bp,days=days)
        r=weir.allocation(Q(value,1000))
        assert sum(r['errors'])==-3 and r['branch']+r['treasury']==69
        n+=1
out['price_trials']=n
for day,time,expected in [(2,'09:15',67),(3,'10:20',70),(4,'11:05',69),(9,'09:00',68)]:
    assert weir_time.at(f'2028-10-{day:02}T{time}Z')['group']==expected
out['cuts']=4
n=0
for p,q,c in it.product(range(70,91),range(70,91),range(9)):
    r=marlow.combine(p,q,associated=c)
    ex=Q(4800+30*p,100)
    assert r['external']==ex and r['external']==r['combined']+Q(10*q-10*p,100)
    assert 100*r['fixed']==(48-46)*100+(42-(20-c)-32)*80
    assert r['error']==r['fixed']+r['fx_old']+r['new_at_close']==r['fixed']+r['fx_all']+r['new_at_plan']
    n+=1
out['fx_trials']=n
assert 6000-1250*Q(4,5)==5000 and 6000-1500*Q(4,5)==4800
n=0
for counts in it.product(range(3),repeat=6):
    slips=[k*v for k,v in zip('STOSTO',counts)]
    r=boundary.cards(''.join(slips[:3]),''.join(slips[3:]))
    assert r['ok']==(counts==(1,1,0,0,0,1))
    assert r['sep']+r['oct']==175000+1000*sum(counts)
    n+=1
out['claim_multisets']=n
n=0
for paid,to_principal,w in it.product(range(0,12401,100),range(0,901,100),[0,800]):
    # Create stock from a fixed advice, reverse via candidate. No negative balances.
    end=2400+11800-paid-w-to_principal
    r=boundary.skerry(cash=90600+paid,paid=paid,rolled=to_principal,writeoff=w,end=end)
    assert r['net']==7500 and r['refer']
    n+=1
out['stock_trials']=n
assert 14200+10000-12400==1800+10000
totals=[69+7*x-7*y for x,y in it.product(range(2),repeat=2)]
assert all(abs(k-72)>=3 for k in totals)
out['possible_earnings']=totals
rr=tern.records()
n=0
for scope,offices,exp,plan,gross in [('Harbour','PH',48-11-3,49-11-2,66),('Channel','PS',48-10-6,49-10-7,68)]:
    for mask in it.product(range(2),repeat=9):
        r=[x for x,keep in zip(rr,mask) if keep]
        a=tern.assess(r,scope)
        assert (a['state']=='certified')==all(mask)
        if not all(mask):assert a['error'] is None
        n+=1
    a=tern.assess(rr,scope)
    assert sum(x[-1] for x in rr if x[1] in offices and x[3]!='V')==a['amount']==exp
    assert a['error']==exp-plan
    assert sum(abs(m) for _,d,m in a['rows'] if d=='external')==gross
    # Exercise all 36 pairwise transpositions including moves between offices.
    for i,j in it.combinations(range(9),2):
        swapped=rr[:]
        swapped[i],swapped[j]=rr[j],rr[i]
        assert tern.assess(swapped,scope)['amount']==exp
out.update(tern_scope_subsets=n,tern_transpositions=72)
out['drawer']=[34-m for m in (36,37,34+5)]
assert out['drawer']==[-2,-3,-5]
print(out)
Path('evidence/weir_check.json').write_text(json.dumps(out,indent=2))
