"""Weir. A pinned September packet. Integer GBP thousands except charge in pounds."""
from pathlib import Path
from fractions import Fraction as F
from collections import Counter,defaultdict
from contextlib import closing
import csv,sqlite3,json
ROOT=Path(__file__).resolve().parent
def load(name='ledger'):
    with (ROOT/'data/weir'/(name+'.csv')).open(newline='') as f:
        rows=csv.reader(f)
        if next(rows)!=['entry','office','party','role','link','amount']:raise ValueError('header')
        return [(*r[:-1],int(r[-1])) for r in rows]
def charge(balance=1000000,bp=600,days=30):
    if any(type(n)!=int for n in (balance,bp,days)) or not 0<=days<=30 or min(balance,bp)<0:
        raise ValueError('terms')
    return F(balance*bp*days,360*10000)
def allocation(c):
    if type(c) not in (int,F) or c<0:raise ValueError('charge')
    return dict(branch=69-c,treasury=c,errors=[3-c,c-6],group=69)
def check_matches(order,slips):
    # Each slip is (agreement, component reference, signed amount).
    a,b=Counter(order),Counter(slips)
    return dict(missing=sorted((a-b).elements()),extra=sorted((b-a).elements()))
def naive(rows):
    return sum(r[-1] for r in rows if r[3] in ('loan','deposit'))
def bridge(rows,basis='group'):
    if basis not in ('group','branch'):raise ValueError('basis')
    rows=list(rows)
    for r in rows:
        if len(r)!=6 or any(type(v)!=str or not v.strip() for v in r[:5]) or type(r[-1])!=int:raise ValueError('schema')
    with closing(sqlite3.connect(':memory:')) as db:
        db.row_factory=sqlite3.Row
        db.executescript((ROOT/'weir.sql').read_text())
        db.executemany('INSERT INTO expected VALUES(?,?,?,?,?,?)',load('expected'))
        db.executemany('INSERT INTO packet VALUES(?,?,?,?,?,?,?)',[(i,*x) for i,x in enumerate(rows,1)])
        lines=[dict(x) for x in db.execute((ROOT/'weir_read.sql').read_text(),dict(basis=basis))]
    totals=[len(rows),sum(r[-1] for r in rows),sum(abs(r[-1]) for r in rows)]
    approved=[5,76,140]
    gaps=[x-y for x,y in zip(approved,totals)]
    buckets=defaultdict(int)
    issues=[]
    if any(gaps):issues.append(['delivery','reporting operations'])
    for line in lines:
        status=line['status']
        if line['seq'] is not None:buckets[status]+=line['amount']
        if status not in ('included','outside','excluded','internal'):
            owner='treasury control' if line['entry'] in ('A','B') else 'branch finance' if line['entry'] in ('F','D','L') else 'reporting operations'
            issues.append([line['entry'],status,owner])
    if sum(buckets.values())!=totals[1]:raise ArithmeticError('lost activity')
    result=dict(basis=basis,lines=lines,received=totals,gaps=gaps,buckets=dict(buckets),issues=issues,state='hold',actual=None,error=None,refer=None)
    if issues:return result
    target,plan=(69,72) if basis=='group' else (64,66)
    if buckets['included']!=target:raise ValueError('statement')
    return dict(result,state='compared',actual=target,error=target-plan,refer=abs(target-plan)>=3)
def cases():
    a=load()
    return dict(complete=a,missing=a[:3]+a[4:],both=a[:2]+a[4:],
        swap=[(*x[:4],'K6',x[-1]) if x[0]=='B' else x for x in a],duplicate=a+[a[2]],
        compensate=[(*x[:-1],x[-1]+(1 if x[0]=='L' else -1 if x[0]=='F' else 0)) for x in a])
if __name__=='__main__':
    print(json.dumps({k:dict(naive=naive(r),branch=bridge(r,'branch'),group=bridge(r)) for k,r in cases().items()},indent=2))
