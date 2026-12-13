"""Independent multiplicity count and explicit time intervals, separate from proof.py."""
from itertools import product
from math import factorial,prod
from pathlib import Path
import json
r=json.loads(Path('evidence/proof.json').read_text())
cases=[]
for n in product(range(6),repeat=5):
    if sum(n)!=5 or sum(q*w for q,w in zip(n,[7,4,4,3,0]))!=18:continue
    cases.append([n,120//prod(factorial(q) for q in n)])
assert r['enumeration']==dict(all=3125,sum_pass=sum(x[1] for x in cases),full_pass=120)
assert r['coverage']['candidate']['issues']==dict(missing=['K3'],extra=[],repeated={'K2':2},changed=[],sum_break=False)
assert r['coverage']['replay']['status']=='reconstructed'
for q in r['queries']:
    t=q['cut'][11:16]
    plan,extra=('A0',500) if t<'11:44' else ('A1',600) if t<'11:47' else ('A2',900)
    assert (q['chosen']['version'],int(q['net']),int(q['gap']))==(plan,5400+extra,600-extra)
print('sum matches',len(cases),'multiplicities',sum(x[1] for x in cases),'sequences')
Path('evidence/proof_oracle.json').write_text(json.dumps(cases,indent=2))
