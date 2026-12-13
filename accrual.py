"""A13. Closed evidence packet for one sterling contract. Amounts in pence."""
import csv,json,re
from pathlib import Path
from datetime import date
from fractions import Fraction as F
from desk import Hold,require
from february import charge
ROOT=Path(__file__).resolve().parent
P,R='principal_pence','rate_bp'
START,END='2028-02-01','2028-03-01'
def read():
    with (ROOT/'data/accrual/paired.csv').open(newline='') as stream:
        rows=csv.DictReader(stream)
        require(rows.fieldnames==['series','start','end','value','ref'],'header')
        return list(rows)

def day(x):
    try:
        d=date.fromisoformat(x)
    except (TypeError,ValueError) as ex:
        raise Hold('date') from ex
    require(x==d.isoformat(),'date format')
    return d

def price(rows,start=START,end=END,base=365):
    require(day(start)<day(end),'empty target')
    seen=set()
    cuts={start,end}
    data=[]
    for r in rows:
        require(isinstance(r,dict) and set(r)=={'series','start','end','value','ref'}
                and all(type(x) is str for x in r.values()),'schema')
        s,a,b,x,k=(r[z] for z in ('series','start','end','value','ref'))
        require(s in (P,R) and re.fullmatch(r'[A-Z][A-Z0-9]*',k) and k not in seen,'identity')
        require(day(start)<=day(a)<day(b)<=day(end),'span '+k)
        require(re.fullmatch(r'-?[0-9]{1,18}',x) and (s==R or int(x)>=0),'units '+k)
        seen.add(k)
        cuts.update([a,b])
        data.append((s,a,b,int(x),k))
    out=[]
    ordered=sorted(cuts)
    for a,b in zip(ordered,ordered[1:]):
        active={}
        for s in (P,R):
            hit=[(x,k) for t,l,h,x,k in data if t==s and l<=a<h]
            require(len(hit)==1,f'{a} {s} matches {len(hit)}')
            active[s]=hit[0]
        (p,i),(r,j)=active[P],active[R]
        out.append(dict(start=a,end=b,refs=[i,j],pence=charge(a,b,base,p,r)))
    return out

def bills(days,large,high):
    require(all(type(i) is int for i in (days,large,high)) and
            0<=large<=days and 0<=high<=days,'counts')
    return {k:180000*(days+large+high+k)
            for k in range(max(0,large+high-days),min(large,high)+1)}

def penny(x,rule='away'):
    require(rule in ('away','even') and type(x) in (int,F),'rounding')
    x=F(x)
    n,r=divmod(abs(x.numerator),x.denominator)
    up=2*r>x.denominator or (2*r==x.denominator and (rule=='away' or n%2==1))
    return (-1 if x<0 else 1)*(n+up)

def posted(parts,grain,rule):
    require(parts and grain in ('line','total') and all(type(x) in (int,F) for x in parts),'parts')
    return sum(penny(x,rule) for x in parts) if grain=='line' else penny(sum(parts),rule)

def run():
    rows=read()
    path=price(rows)
    bad=read()
    bad[1]['start']='2028-02-14'
    try:price(bad)
    except Hold as ex:reason=str(ex)
    else:raise AssertionError('overlap accepted')
    return dict(segments=path,total=sum(x['pence'] for x in path),hold=reason,
                attainable=bills(29,14,15),shortcut=F(43*44*180000,29),
                tie={g+r:posted([F(1,2)]*2,g,r) for g in ('line','total') for r in ('away','even')})

if __name__=='__main__':print(json.dumps(run(),indent=2,default=str))
