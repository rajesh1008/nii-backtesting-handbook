"""Two origins, fixed synthetic controller packet B2. No extrapolation."""
from pathlib import Path
import csv,json
from fractions import Fraction
from desk import seed,review,require
from zero_twice import prepare,ORIGIN,stamp,net
from contextlib import closing
HERE=Path(__file__).resolve().parent
def load(name):
    with (HERE/'data'/'review'/name).open() as f: return list(csv.DictReader(f))
def value(row):return int(row['income'])-int(row['cost'])
def comparison(rows=None,sensitivity=False):
    if rows is None:rows=load('months.csv')
    by={r['period']:r for r in rows}
    require(len(by)==len(rows)==len({r['release'] for r in rows}),'duplicate close')
    for r in rows:
        require(r['period']<r['known_at'][:7] and int(r['loan_end'])>0 and int(r['funding_end'])>0,'balance or cut')
        stamp(r['known_at'])
    with closing(seed()) as db:
        apr=db.execute('SELECT * FROM forecast WHERE forecast_id="F01"').fetchone()
        cert=review(db)['trace'][1][2]
        alt=review(db,'flash')['trace'][1][2]
    may=prepare(HERE/'data'/'may')
    mi=sum(l+h for l,h,c in may['CM'].values())
    mc=sum(c for l,h,c in may['CM'].values())
    targets=[('2026-04',apr['origin_at'],apr['income']-apr['expense'],'C',cert['income'],cert['expense'],'2026-02'),
             ('2026-05',ORIGIN,sum(net(may['F02']).values()),'CM',mi,mc,'2026-03')]
    result=[]
    for target,origin,plan,release,i,c,expected in targets:
        actual=by[target]
        require((actual['release'],int(actual['income']),int(actual['cost']))==(release,i,c),'actual controls')
        valid=[r for r in rows if stamp(r['known_at'])<=stamp(origin) and r['period']<target]
        latest=max(valid,key=lambda r:r['period'],default=None)
        annual=next((r for r in valid if r['period']=='2025'+target[4:]),None)
        if not annual or not latest or latest['period']!=expected:
            result.append(dict(target=target,origin=origin,missing='annual' if not annual else 'latest'))
            continue
        y=i-c
        if sensitivity and target=='2026-04':
            y=alt['income']-alt['expense']
            release='P'
        forecasts=dict(plan=plan,latest=value(latest),annual=value(annual))
        result.append(dict(target=target,origin=origin,release=release,actual=y,
            latest=latest['release'],annual=annual['release'],forecasts=forecasts,
            errors={k:y-v for k,v in forecasts.items()}))
    paired=sum('errors' in r for r in result)
    means={k:str(Fraction(sum(abs(r['errors'][k]) for r in result),paired)) for k in ('plan','latest','annual')} if paired==2 else None
    return dict(paired=paired,required=2,rows=result,mae=means,unit='GBP thousands')
def lender(rows,notice='2026-08-29T09:00Z',*,control=6850,reduction=500):
    expected={'N1':('2026-09','loan'),'N2':('2026-09','loan'),'N3':('2026-09','loan'),
              'F4':('2026-09','fixed_cost'),'F5':('2026-09','accrued_cost'),
              'S6':('2026-09','service')}
    if len(rows)!=8 or len(set(r['id'] for r in rows))!=8 or sum(int(r['signed_thousands']) for r in rows)!=control:
        return dict(status='hold',owner='funding controller' if not any(r['claim']=='F5' for r in rows) else 'Finance')
    records={(r['claim'],r['period'],r['kind']):int(r['signed_thousands']) for r in rows}
    required={(k,*v) for k,v in expected.items()}|{('N1','2026-09','principal'),('N3','2026-10','collection')}
    require(set(records)==required,'lender population')
    booked={k:records[k,*v] for k,v in expected.items() if k!='S6'}
    require(all((v>0)==k.startswith('N') and v!=0 for k,v in booked.items()),'direction')
    require(records['N3','2026-10','collection']==booked['N3'],'collection mismatch')
    plan=dict(N1=1600,N2=1300,N3=300,F4=-1100,F5=-200)
    z=sum(booked.values())
    return dict(status='open',actual=z,forecast=sum(plan.values()),historical=z-sum(plan.values()),
                diagnostic=z-(sum(plan.values())-reduction),
                referrals=[k for k,v in booked.items() if k.startswith('N') and abs(v-plan[k])>=400],
                investigation='check input timeline' if stamp(notice)<=stamp('2026-08-28T12:00Z') else 'post-origin action')
def changed_case(reduction):
    require(reduction in (399,400),'unsupported test version')
    rows=load('lender.csv')
    next(r for r in rows if r['claim']=='N2')['signed_thousands']=str(1300-reduction)
    controls={400:6950,399:6951}
    return lender(rows,control=controls[reduction],reduction=reduction)

def experiments():
    rows=load('lender.csv')
    return dict(certified=comparison(),mixed=comparison(sensitivity=True),
                missing=comparison([r for r in load('months.csv') if r['period']!='2025-05']),
                boundary=changed_case(400),below=changed_case(399),clean=lender(rows),without_F5=lender([r for r in rows if r['id']!='L5']),
                early=lender(rows,'2026-08-28T11:55Z'))
if __name__=='__main__':print(json.dumps(experiments(),indent=2))
