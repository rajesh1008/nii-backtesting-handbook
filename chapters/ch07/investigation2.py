"""Original and amended assignments. Neither diagnostic can issue a performance score."""
import json
from rowan import load,add_claim,report,raw,ORIGIN,REVIEW,Hold,require
PLANS={'P':(100,0,40),'Q':(90,10,40)}
def compare(db,review=REVIEW,purpose='origin',cut=None):
    source=report(db,review,purpose,cut)
    totals=source['totals']
    require(source['lines'][2]['status']=='assigned','cost missing')
    h,f=totals['Home'],totals['Flex']
    u=totals['pending']
    scores={}
    for name,(home,flex,cost) in PLANS.items():
        dx,dy=h-home,f-flex
        scores[name]=dict(assigned_distance=abs(dx)+abs(dy),
            with_pending=abs(dx)+abs(dy)+abs(u),bank_error=source['bank']-(home+flex-cost),
            complete_distance=None if source['exceptions'] else abs(dx)+abs(dy))
    return dict(source=source,scores=scores)

def contest(x):
    require(type(x) is int and 0<=x<=10,'amount')
    return {'P':2*(10-x),'Q':2*x}

def run():
    db=load()
    base=compare(db)
    future=compare(db,purpose='diagnostic')
    db.execute("delete from rule where ref='RB'")
    assert base==compare(db)
    add_claim(db)
    alt=compare(db,purpose='diagnostic')
    assert base==compare(db)
    try:compare(db,cut=REVIEW)
    except Hold as e:refusal=str(e)
    else:raise AssertionError('accepted future map')
    return dict(frozen=base,home=future,flex=alt,refusal=refusal,
                sensitivity=[contest(i) for i in range(11)])
if __name__=='__main__':print(json.dumps(run(),indent=2))
