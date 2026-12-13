"""Larch, Kestrel and Mere. All results descriptive, no closure."""
import csv,json
from fractions import Fraction
from desk import require,ROOT
from actuals import minute

def larch(service,rows=None):
    require(service in ('X','Y'),'service')
    if rows is None:
        with (ROOT/'data/variance/larch.csv').open() as f:
            rows=[dict(month=r['month'],desk=r['desk'],**{k:int(r[k]) for k in ['actual','X','Y']}) for r in csv.DictReader(f)]
    months=['2026-01','2026-02']
    desks=['East','West']
    errors={}
    for row in rows:
        require(set(row)=={'month','desk','actual','X','Y'},'fields')
        k=row['month'],row['desk']
        require(k not in errors and k[0] in months and k[1] in desks,'desk month')
        require(all(type(row[t]) is int for t in ('actual','X','Y')),'integer NII')
        errors[k]=row['actual']-row[service]
    require(len(errors)==4,'coverage')
    bank=[sum(errors[m,d] for d in desks) for m in months]
    return dict(gaps=bank,bank_mae=str(Fraction(sum(map(abs,bank)),len(bank))),
                desk_mae=str(Fraction(sum(map(abs,errors.values())),len(errors))),
                months=len(bank),desk_months=len(errors))

def kestrel(days,cancellable):
    require(type(days) is int and 0<=days<=30 and type(cancellable) is bool,'terms')
    earned=120+16*days
    cost=130+4*(days if cancellable else 30)
    return earned,cost,earned-cost

def notice(at,actual_days=15,cancellable=True):
    # One stipulated authenticated notice for repayment at opening 16 June.
    require('2026-05-27T00:00Z'<=minute(at)<='2026-05-29T23:59Z','notice range')
    plan=kestrel(15 if at<='2026-05-28T12:00Z' else 30,cancellable)
    actual=kestrel(actual_days,cancellable)
    error=actual[2]-plan[2]
    return dict(plan=plan,actual=actual,error=error,refer=abs(error)>=150)

def bridge(plan,volume,rate,joint,actual):
    require(all(type(z) is int for z in (plan,volume,joint,actual)) and
            (rate is None or type(rate) is int),'exact amounts')
    first=[volume-plan,joint-volume,actual-joint]
    second=None if rate is None else [rate-plan,joint-rate,actual-joint]
    require(sum(first)==actual-plan and (second is None or sum(second)==sum(first)),'bridge')
    return dict(original=actual-plan,volume_first=first,rate_first=second,
                interaction=None if rate is None else joint-volume-rate+plan)

def run():
    return dict(larch={s:larch(s) for s in 'XY'},
                kestrel=[notice('2026-05-28T12:0'+str(t)+'Z',15,c) for c in (True,False) for t in (1,0)],
                mere=[bridge(50,47,r,46,45) for r in (None,49,48)])

def drift(version='S11',late=False,cut='2026-10-05T12:00Z',move=False):
    """Paper variants. Never emits disposition or rewrites historical sources."""
    require(version in ('S11','S12') and type(late) is bool and type(move) is bool,'trial')
    require(not late or version=='S12','late variation')
    require('2026-10-05T00:00Z'<=minute(cut)<='2026-10-05T23:59Z','review day')
    at='2026-10-05T12:01Z' if late else '2026-10-05T11:50Z'
    if cut<at:return dict(state='hold')
    ledger=dict(L=3900,H=-100,D=-1050,A=-150 if version=='S11' else -151,F=70)
    require(sum(ledger.values())==(2670 if version=='S11' else 2669),'certificate')
    income=ledger['L']+(0 if move else ledger['H'])
    cost=-(ledger['D']+ledger['A']+(ledger['H'] if move else 0))
    x,y=income-4200,cost-1600
    require(x-y==sum(ledger.values())-ledger['F']-2600,'control')
    return dict(state='invalid classification' if move else 'performance',version=version,
                amounts=[income,cost],errors=[x,y],gap=x-y,
                flags=[k for k,v in [('income',x),('cost',y)] if abs(v)>=400])

if __name__=='__main__':
    print(json.dumps(dict(run(),drift=[drift(v,move=m) for v in ('S11','S12') for m in (False,True)]+
                     [drift('S12',True),drift('S12',True,'2026-10-05T12:01Z')]),indent=2))
