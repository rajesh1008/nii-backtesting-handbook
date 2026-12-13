"""Independent comparisons for R14. Run from project root."""
import sys,json,itertools
from pathlib import Path
sys.path.insert(0,'.')
from rowan import load,report,ORIGIN,REVIEW
from scale14 import possible
from bridges import allocate,split,bridge,port
from investigation2 import compare
from gill import read,reconcile,CHANGE
from fractions import Fraction as F
counts={}
db=load()
db.execute("delete from rule where ref='RB'")
base=compare(db)
dates=['2028-03-30T11:59Z',ORIGIN,'2028-03-30T12:01Z',REVIEW,'2028-05-05T12:01Z']
n=0
for receipt,start,end,entity,other in itertools.product(dates,['2028-04-01','2028-04-30','2028-05-01'],['2028-04-30','2028-05-01','2028-06-01'],['R','S'],[None,'Home','Flex','Savings']):
    if start>=end:continue
    db.execute("delete from rule where account='B'")
    db.execute("insert into rule values('B1',?,'B',?,?,?,'Home')",(entity,start,end,receipt))
    if other:db.execute("insert into rule values('B2','R','B','2028-04-01','2028-05-01',?,?)",(receipt,other))
    for purpose,limit in [('origin',ORIGIN),('diagnostic',REVIEW)]:
        got=report(db,purpose=purpose)
        choices=[]
        if receipt<=limit:
            if entity=='R' and start!='2028-05-01' and end!='2028-04-30':choices.append('Home')
            if other:choices.append(other)
        expected='missing' if not choices else 'ambiguous' if len(choices)>1 else 'role' if choices[0]=='Savings' else 'assigned'
        assert got['lines'][1]['status']==expected
        assert got['assigned']==(60 if expected=='assigned' else 50)
        if receipt>ORIGIN:assert compare(db)==base
        n+=1
counts['classification']=n
n=0
for a,b in itertools.product(range(1,32),repeat=2):
    raw=[200 if d<b else 600 for d in range(1,31)]
    result=allocate(split(a,b),a,sum(raw))
    assert result['Home']==sum(raw[:a-1]) and result['Flex']==sum(raw[a-1:])
    n+=1
counts['split_days']=n
n=0
for mask in range(512):
    cuts=[0]+[i+1 for i in range(9) if mask>>i&1]+[10]
    pieces=[j-i for i,j in zip(cuts,cuts[1:])]
    for w in (1,2,3):
        ref={}
        for assignment in itertools.product((0,1),repeat=len(pieces)):
            x=sum(pick*amt for pick,amt in zip(assignment,pieces))
            home=90+x;flex=10-x
            ref[x]=(w*abs(home-100)+abs(flex),abs(home-90)+abs(flex-10))
        assert possible(pieces,w)==ref
        n+=1
counts['atomic_loss']=n
for k in range(51):
    views=bridge(port(),k)['views']
    assert [(v['planned'],v['actual']) for v in views.values()]==[(14+k,15),(k-6,-5),(-6,-6),(14,14)]
    for v in views.values():assert v['error']+v['out_actual']-v['out_plan']==1-k
counts['port_plans']=51
assert reconcile(read())['full']==56-25
assert reconcile(read(),CHANGE,True)['assigned']==30+16-4+14-25
counts['gill']=2
Path('evidence/rowan_check.json').write_text(json.dumps(counts,indent=2))
print(counts)
