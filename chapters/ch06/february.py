"""F28. Exact simple interest in pence, no intermediate rounding."""
from datetime import date
from fractions import Fraction
from desk import require,Hold

def charge(start,end,base,principal=3650000000,rate_bp=360):
    require(type(base) is int and base in (360,365),'basis')
    require(type(principal) is int and principal>=0 and type(rate_bp) is int,'units')
    try:
        a,b=map(date.fromisoformat,(start,end))
    except (ValueError,TypeError) as e:raise Hold('day') from e
    require(a.isoformat()==start and b.isoformat()==end and b>=a,'interval')
    return Fraction(principal*rate_bp*(b-a).days,10000*base)

def run():
    return {e:{base:str(charge('2028-02-01',e,base)) for base in (365,360)}
            for e in ('2028-02-29','2028-03-01')}

def split(day,payment=1825000000,base=365):
    require(type(payment) is int and 0<=payment<=3650000000,'payment')
    return (charge('2028-02-01',day,base),
            charge(day,'2028-03-01',base,3650000000-payment))

if __name__=='__main__':
    import json
    print(json.dumps(dict(constant=run(),segments={day:[str(z) for z in split(day)]
            for day in ('2028-02-02','2028-02-15','2028-02-16','2028-03-01')}),indent=2))
