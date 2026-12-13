"""All money thousands, exchange rates in integer pence per dollar."""
from fractions import Fraction as F
import json
def combine(pence=82,posted=78,west=10,east=10,acquired=8,associated=0):
    if any(type(x)!=int for x in (pence,posted,west,east,acquired,associated)) or min(pence,posted,west,east)<=0 or not 0<=associated<=20 or not 0<=acquired<=50:raise ValueError('units or bounds')
    if west!=east:return dict(state='hold MX',owner='treasury control',error=None)
    r=F(pence,100)
    q=F(4,5)
    local=80-32-west*F(posted,100)
    total=local+(50-20+east)*r
    translation=west*(F(posted,100)-r)
    external=total+translation
    plan=46+32*q
    inherited=50-20-acquired+associated
    at_plan=48+inherited*q
    common=48+inherited*r
    return dict(state='bridge',west=local,combined=total,internal_fix=translation,external=external,plan=plan,
        error=external-plan,same_pool=common-plan,fixed=at_plan-plan,
        new_at_close=(acquired-associated)*r,fx_old=inherited*(r-q),
        new_at_plan=(acquired-associated)*q,fx_all=30*(r-q))
if __name__=='__main__':
    print(json.dumps([combine(),combine(pence=80),combine(associated=3),combine(east=9)],default=str,indent=2))
