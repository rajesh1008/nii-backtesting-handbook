"""Independent literal expectations and exhaustive checks for Part II. Run in NII."""
from pathlib import Path
import sys,json,itertools as it,math
from fractions import Fraction as Q
sys.path.insert(0,'.')
import baseline as b,roll,switching as s,sedge as e
if not __debug__:raise RuntimeError('assertions required')
proof={}
# Columns transcribed from meeting papers, not produced by score().
model=[60,61,74,66,62,63,64,65,70,68]
m=[7,8,9,10,8,9,10,9,10,10]
o=[6,6,6,6,7,7,7,8,8,9]
keys=[(f'2028-{oi:02}-27T12:00Z',f'2028-{mi:02}') for oi,mi in zip(o,m)]
outcome=[61,60,64,69]
expected=[]
for i,k in enumerate(keys):
    t=m[i]-7
    vals=[model[i],[58,59,61,60][o[i]-6],[59,58,62,67][t],[60,62,64,66][t]]
    expected.append([outcome[t]-v for v in vals])
panel=b.build()
assert [x['key'] for x in panel]==keys
assert [list(x['errors'].values()) for x in panel]==expected
assert b.sqlscore(panel)==[(*k,1,*map(abs,v)) for k,v in zip(keys,expected)]
# Removing any subset of model tickets must preserve every ordered key with the right blank.
n=0
for mask in it.product((False,True),repeat=10):
    available={k for k,a in zip(keys,mask) if a}
    p=b.build(returns=[x for x in b.t.feed() if x[0] in available])
    a=b.score(p)
    assert a['keys']==[k for k in keys if k in available]
    assert [r['key'] for r in p]==keys and a['n']==len(available)
    assert a['missing']==[k for k in keys if k not in available]
    totals=[sum(abs(e[j]) for k,e in zip(keys,expected) if k in available) for j in range(4)]
    assert (a['total'] is None and not available) or list(a['total'].values())==totals
    assert (a['coverage']=='complete')==all(mask)
    assert b.score(p,('year','last'))['n']==10
    n+=1
proof['ticket_masks']=n
loss=[sum(abs(x[j]) for x in expected) for j in range(4)]
assert loss==[26,58,20,17]
proof['loss']=loss
proof['horizon_totals']=[]
for h in (1,2,3,4):
    v=[x for x,a,c in zip(expected,o,m) if c-a==h]
    proof['horizon_totals'].append([sum(abs(x[j]) for x in v) for j in range(4)])
assert [v[0] for v in proof['horizon_totals']]==[5,3,15,3]
assert [k for k,x in zip(keys,expected) if 9-abs(x[0])+abs(x[3])<0]==[keys[2]]
for time,omitted in [('2028-07-27T11:30Z',[2]),('2028-07-27T11:31Z',[2,5]),('2028-09-01T00:00Z',[2,5,7])]:
    p=b.build(b.trial(time))
    assert b.score(p)['missing']==[keys[i] for i in omitted]
    assert b.score(p,('model','budget'))['total']==dict(model=26,budget=17)
proof['h9_trials']=3
assert roll.rotations()==[20,56,74,54]
# Uniform draws. Exchangeability and the location of each realised extreme give the expectation.
for h in (1,2):
    r=roll.experiment(h)
    assert r['expected']==Q(2*4*20+4*6*20,9*6)
    assert r['valid']=={1:Q(505,42),2:Q(90,7)}[h]
    total=0
    for i,t in enumerate(r['rows'],5):
        k=i-h-1
        assert t['choices']==math.comb(9,k) and t['clean']==1
        total+=math.comb(9,k)
        assert t['valid']['months']==[f'2028-{j:02}' for j in range(1,k+1)]
        assert t['expected']==Q((4 if i<7 else 6)*20,9)
        chosen=t['random']['months']
        assert t['target'] not in chosen and len(set(chosen))==k
        assert t['random']['prediction']==10+Q(20*sum(int(j[-2:])>=7 for j in chosen),k)
    proof['draws_h'+str(h)]=dict(training_sets=total,valid=str(r['valid']),random=str(r['random']),expected=str(r['expected']))
assert [r['random']['months'] for r in roll.experiment(1)['rows']][0]==['2028-08','2028-09','2028-10']
for i in range(121):
    w=Q(i,40)
    assert list(s.penalties(w).values())==[11+15*w,58,20,13+4*w]
    f=s.penalties(w,True)
    assert f['budget']==4+2*w and f['year']==8
proof['cost_grid']=121
assert list(s.rectangle().values())==[22,15,16,5]
assert list(s.rectangle('2028-09').values())==[16,5,13,4]
for y in range(5900,6401):
    first,second=s.updates(y)
    for i,mid in enumerate([6100,6150]):
        assert (abs(first[2][i])>abs(second[2][i]))==(y<mid)
proof['domestic_outcomes']=501
for v in it.product(['early','late','none','withdraw'],repeat=5):
    cost=[0,0]
    for code in v:
        r=s.quay('2026-08-28T11:50Z' if code in ('early','withdraw') else None,code in ('early','late'))
        for j in (0,1):cost[j]+=abs(r['errors'][j+1])
    assert cost==[300*(v.count('early')+v.count('late'))+200*(v.count('none')+v.count('withdraw')),500*(v.count('late')+v.count('withdraw'))]
proof['notice_sets']=4**5
for cost in (0,3):
    r=s.group(cost=cost)
    for y,z in zip([72600,48000+820*(22+cost),48000+800*(22+cost)],['reported','original','fixed']):
        assert r[z]==[y-71600,y-67250,y-68400]
# Separate exam calculations from split periods and the manually reconstructed financial instruction.
assert 1200000*6*30//36000-1800==4200
assert (1200000*15+840000*16)*6//36000-1240==4000
assert [x['errors'] for x in e.exam()['rows']]==[[-100,300,50,200],[100,100,-50,-200],[-100,-400,-50,-200]]
for delay,count,t in [(None,3,[300,800,150,600]),(e.DELAY,2,[200,700,100,400]),('2028-04-26T11:31Z',1,[100,300,50,200])]:
    a=e.exam(h9=delay)
    assert len(a['common'])==count and a['total']==t and a['pair']==[300,600]
raw=e.load('ledger')
for i in range(10):
    assert e.exam(ledger=raw[:i]+raw[i+1:])['state']=='hold'
assert e.rill()['errors']==[[200,100,-50,-100],[50,-200,-50,-100]]
assert e.rill(None)['total'] is None
proof['exam_deletions']=10
print(proof)
Path('evidence/baseline_check.json').write_text(json.dumps(proof,indent=2))
