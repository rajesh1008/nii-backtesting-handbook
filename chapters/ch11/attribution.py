"""Investigation 1. Ticket inputs in pounds, bp and actual days. Results in pence."""
from fractions import Fraction as Q
from itertools import combinations,permutations
from math import prod
from pathlib import Path
from datetime import datetime
import csv,json,re
from desk import Hold,require

ROOT=Path(__file__).resolve().parent/'data/attribution'
KEYS='BRT'
HEADER='ticket side version known_utc gbp bp days basis control_pence'.split()
def read(name='branch'):
    with (ROOT/(name+'.csv')).open(newline='') as f:
        rows=csv.DictReader(f)
        require(rows.fieldnames==HEADER,'header')
        return list(rows)

def stamp(s):
    try: t=datetime.strptime(s,'%Y-%m-%dT%H:%MZ')
    except (TypeError,ValueError) as e:raise Hold('time') from e
    require(t.strftime('%Y-%m-%dT%H:%MZ')==s,'time format')
    return t

def quote(gbp,bp,days=365,basis=365):
    require(all(type(x) is int for x in (gbp,bp,days,basis)) and gbp>=0 and
            basis in (360,365) and days>=0,'units')
    return (100*gbp,Q(bp,10000),Q(days,basis))

def plain(b0,r0,b1,r1):
    return ((b1-b0)*r0,b0*(r1-r0),(b1-b0)*(r1-r0))

def expand(start,end,sign=1):
    require(type(sign) is int and sign in (-1,1),'side')
    for x in (start,end):
        require(type(x) is tuple and len(x)==3 and type(x[0]) is int and x[0]>=0
                and type(x[1]) is Q and type(x[2]) is Q and x[2]>=0,'quote')
    d=[b-a for a,b in zip(start,end)]
    pieces={}
    for size in range(1,4):
        for sub in combinations(KEYS,size):
            pieces[''.join(sub)]=sign*prod(d[i] if k in sub else start[i] for i,k in enumerate(KEYS))
    require(sum(pieces.values())==sign*(prod(end)-prod(start)),'expansion')
    return pieces

def assign(parts,order):
    require(type(order) is str and sorted(order)==list(KEYS),'order')
    require(set(parts)=={'B','R','T','BR','BT','RT','BRT'},'terms')
    out=dict.fromkeys(KEYS,0)
    for name,x in parts.items():
        out[max(name,key=order.index)]+=x
    return out

def routes(parts):
    return {''.join(p):assign(parts,''.join(p)) for p in permutations(KEYS)}

def mean(parts):
    rows=routes(parts)
    return {k:sum(r[k] for r in rows.values())*Q(1,6) for k in KEYS}

def portion(b,r,j,weight=None):
    if weight is None:
        require(abs(b)+abs(r)>0,'no weights')
        weight=Q(abs(b),abs(b)+abs(r))
    require(type(weight) in (int,Q) and 0<=weight<=1,'weight')
    return b+weight*j,r+(1-weight)*j

def branch(rows=None,cut='2028-01-05T10:00Z'):
    rows=read() if rows is None else rows
    pair={}
    for row in rows:
        require(type(row) is dict and set(row)==set(HEADER) and all(type(v) is str for v in row.values()),'schema')
        k,v=row['ticket'],row['version']
        require(k in ('L','D') and v in ('F','C') and (k,v) not in pair,'identity')
        require(row['side']=={'L':'receipt','D':'cost'}[k],'direction')
        t=stamp(row['known_utc'])
        require(t<=stamp(cut) and (t<=stamp('2026-12-30T12:00Z') if v=='F'
                else t>=stamp('2028-01-01T00:00Z')),'time gate')
        require(all(re.fullmatch(r'-?[0-9]{1,15}',row[f]) for f in HEADER[4:]),'missing or malformed')
        require(row['basis']==row['days']=='365','period')
        sign=1 if k=='L' else -1
        pair[k,v]=(quote(int(row['gbp']),int(row['bp'])),sign*int(row['control_pence']))
    require(len(pair)==4,'coverage')
    out={}
    for k in ('L','D'):
        (a,f),(b,c)=pair[k,'F'],pair[k,'C']
        s=1 if k=='L' else -1
        p=expand(a,b,s)
        gap0=f-s*prod(a)
        gap1=c-s*prod(b)
        out[k]=dict(plan=f,close=c,terms=p,BR=assign(p,'BRT'),RB=assign(p,'RBT'),
                    plan_gap=gap0,close_gap=gap1,unexplained=gap1-gap0,
                    state='hold' if gap0 or gap1 else 'checked')
    return out

def questions(book,order='BR',limit=48):
    require(set(book)=={'L','D'} and all(r['state']=='checked' for r in book.values()),'hold')
    require(order in ('BR','RB') and type(limit) is int and limit>0,'instruction')
    cells={k+d:v[order][d] for k,v in book.items() for d in 'BR'}
    net={d:sum(cells[k+d] for k in book) for d in 'BR'}
    return dict(entries=cells,net=net,local=[k for k,x in cells.items() if abs(x)>=limit],
                central=[k for k,x in net.items() if abs(x)>=limit])

def report():
    book=branch()
    with (ROOT/'draft.csv').open() as f:
        draft={r['ticket']:[r[x] for x in ('B','R','J')] for r in csv.DictReader(f)}
    review={}
    for k,v in draft.items():
        row=book[k]
        expected=[row['terms'][x] for x in ('B','R','BR')]
        supplied=[int(x) if x else None for x in v]
        review[k]=dict(submitted=supplied,gap=row['close']-row['plan']-sum(x for x in supplied if x is not None),
                       state='checked' if expected==supplied else 'return')
    altered=read()
    altered[1]['control_pence']='553'
    return dict(draft=review,book=book,volume_first=questions(book),rate_first=questions(book,'RB'),
                disputed=branch(altered)['L'],relative=portion(40,100,10),
                quiet=expand(quote(100000000,500),quote(101000000,495)))
if __name__=='__main__':
    print(json.dumps(report(),indent=2,default=str))
