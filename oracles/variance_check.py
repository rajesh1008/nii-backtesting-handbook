"""Independent enumeration using decimal rounding, individual days and SQL levels."""
import sys,itertools,json,sqlite3,csv
from decimal import Decimal,ROUND_HALF_UP
from pathlib import Path
sys.path.insert(0,'.')
from precision import display,band,assess
from variance_lab import kestrel,larch,bridge

def audit():
    def rounded(x,s):
        return int((Decimal(x)/s).to_integral_value(rounding=ROUND_HALF_UP))*s
    intervals=panels=days=squares=0
    for s in range(1,13):
        values=range(-4*s,4*s+1)
        groups={v:[x for x in values if rounded(x,s)==v] for v in range(-3*s,4*s,s)}
        for key,items in groups.items():
            assert list(range(band(key,s)[0],band(key,s)[1]+1))==items
            assert all(display(x,s)==key for x in items)
            intervals+=1
        for i,c,n in itertools.product(groups,groups,[None,*groups]):
            pairs=[(x,y) for x in groups[i] for y in groups[c] if n is None or rounded(x-y,s)==n]
            for threshold in (1,s,s+1):
                result=assess(i,c,n,step=s,limit=threshold)
                inside=sum(-threshold<x<threshold and -threshold<y<threshold for x,y in pairs)
                assert result['possible']==len(pairs) and result['below']==inside
                panels+=1
    pairs=[(x,y) for x,y in itertools.product(range(-1100,-899),repeat=2)
           if (rounded(x,100),rounded(y,100),rounded(x-y,100))==(-1000,-1000,0)]
    for g in [None,*range(-100,101)]:
        valid=[(x,y) for x,y in pairs if g is None or x-y==g]
        a=assess(-1000,-1000,0,g)
        assert a['possible']==len(valid) and a['hits']==sum(min(x,y)<=-1000 for x,y in valid)
    db=sqlite3.connect(':memory:')
    db.execute('create table book(m,d,a int,X int,Y int,primary key(m,d))')
    with open('data/variance/larch.csv') as f:db.executemany('insert into book values(?,?,?,?,?)',list(csv.reader(f))[1:])
    for s in 'XY':
        m=db.execute(f'select avg(abs(p-q)) from (select sum(a) p,sum({s}) q from book group by m)').fetchone()[0]
        d=db.execute(f'select avg(abs(a-{s})) from book').fetchone()[0]
        assert (m,d)==(int(larch(s)['bank_mae']),int(larch(s)['desk_mae']))
    for k,b in itertools.product(range(31),(False,True)):
        principal=sum(120000 if day<=k else 0 for day in range(1,31))
        funding=sum(60000 if day<=k or not b else 0 for day in range(1,31))
        i=120+principal*48/360000
        c=130+funding*24/360000
        assert kestrel(k,b)==(i,c,i-c)
        days+=1
    for p,v,r,j,a in itertools.product(range(-3,4),repeat=5):
        out=bridge(p,v,r,j,a)
        assert out['interaction']==(j-r)-(v-p)==(j-v)-(r-p)
        assert p+sum(out['rate_first'])==p+sum(out['volume_first'])==a
        squares+=1
    return dict(bands=intervals,panels=panels,slide_cases=202,sql_services=2,loan_schedules=days,bridges=squares)
if __name__=='__main__':
    out=audit()
    Path('evidence/variance_check.json').write_text(json.dumps(out,indent=2))
    print(out)
