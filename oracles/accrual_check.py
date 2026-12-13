"""Independent day and factor checks. Run from repository root."""
import sys,json,itertools,csv
sys.path.insert(0,'.')
from decimal import Decimal,ROUND_HALF_UP,ROUND_HALF_EVEN
from fractions import Fraction as F
from pathlib import Path
from accrual import read,price,bills,penny,Hold
from clocks import earn
from transfers import moor,coast
counter={}
def boundary(n):return f'2028-02-{n:02}' if n<30 else '2028-03-01'
cases=0
for b,r,rate,base in itertools.product(range(2,30),range(2,30),[720,180,0,-360],[360,365]):
    rows=read()
    rows[0]['end']=rows[1]['start']=boundary(b)
    rows[2]['end']=rows[3]['start']=boundary(r)
    rows[3]['value']=str(rate)
    days=[(3650000000 if i<b else 1825000000)*(360 if i<r else rate) for i in range(1,30)]
    expected=F(sum(days),10000*base)
    assert sum(x['pence'] for x in price(rows,base=base))==expected
    cases+=1
counter['daily']=cases
records=0
for n in range(9):
    pairs={}
    for a,b in itertools.product(range(1<<n),repeat=2):
        total=sum((1+(a>>i&1))*(1+(b>>i&1))*180000 for i in range(n))
        pairs.setdefault((a.bit_count(),b.bit_count()),set()).add(total)
        records+=1
    for (h,r),s in pairs.items():assert s==set(bills(n,h,r).values())
counter['binary_calendars']=records
for i in range(-10000,10001):
    for mode,method in [('away',ROUND_HALF_UP),('even',ROUND_HALF_EVEN)]:
        assert penny(F(i,1000),mode)==int((Decimal(i)/1000).quantize(Decimal(1),rounding=method))
counter['roundings']=40002
cases=0
for a,b,p in itertools.product([-500,0,360,540],[-250,0,540],[1,365000000,3650000000]):
    u=F(a,3650000);v=F(b,3650000)
    for m,f in [('simple',3*u+v),('block',(1+3*u)*(1+v)-1),('daily',(1+u)**3*(1+v)-1)]:
        assert earn(m,p,a,b)==p*f
        cases+=1
counter['factor_checks']=cases
n=0
for a in range(1,14):
    for b in range(a,14):
        for c in range(1,14):
            try:out=moor(a,b,c)
            except Hold:assert c<a
            else:
                assert c>=a and all(min(row)>=0 and sum(row)==2 for row in out['half_units'])
                assert out['error']==200000*(13-c)-500000*(26-a-b)
            n+=1
counter['cash_paths']=n
for end,start in itertools.product(range(2,13),range(3,14)):
    report=coast(end,start)
    assert (report['status']=='matched')==((end,start)==(6,7))
    assert report['gbp_pence']==sum(288000 for i in range(3,end+1))+sum(270000 for i in range(start,13))
counter['allocations']=121
with open('data/journal.csv') as f:
    costs=[int(x['amount']) for x in csv.DictReader(f) if x['actual_release']=='C' and x['account'] in ('D','A')]
assert sorted(costs)==[-2800,-200]
counter['original_cost_k']=-sum(costs)
Path('evidence/accrual_check.json').write_text(json.dumps(counter,indent=2))
print(counter)

from timing import census,compatible
answers=census()
expect={}
for a in range(1,31):
    for b in range(1,31):
        cash=10440000+max(0,a-b)*360000-max(0,b-a)*180000
        expect.setdefault(cash,[]).append([a,b])
assert answers==expect
counter['openings']=sum(map(len,answers.values()))
counter['bills']=len(answers)
for blocks,unit,mode,total in [(10,1000000,'away',165),(101,100000,'away',28),(15,720000,'away',59),(15,720000,'even',29)]:
    match=compatible(answers,blocks,unit,mode)
    assert sum(map(len,match.values()))==total
    counter[f'{blocks}x{unit}_{mode}']=total
Path('evidence/accrual_check.json').write_text(json.dumps(counter,indent=2))
print(counter)
