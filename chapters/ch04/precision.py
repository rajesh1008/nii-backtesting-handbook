"""Whole signed units. Nearest multiple, halfway away from zero."""
from desk import require
from slips import grid
import json

def display(x, step):
    require(type(x) is int and type(step) is int and step>0,'integer units and step')
    q,r=divmod(abs(x),step)
    return (-1 if x<0 else 1)*step*(q+int(2*r>=step))

def band(shown,step):
    require(display(shown,step)==shown,'display multiple')
    radius=(step-1)//2
    return (shown-radius-int(shown>0 and step%2==0),
            shown+radius+int(shown<0 and step%2==0))

def assess(income,cost,net,exact=None,step=100,limit=1000):
    """Signed errors, directly rounded. None for net removes that constraint."""
    require(type(limit) is int and limit>0,'limit')
    require(exact is None or type(exact) is int,'exact')
    a,b=band(income,step)
    c,d=band(cost,step)
    lo,hi=(a-d,b-c) if net is None else band(net,step)
    if exact is not None:
        lo,hi=max(lo,exact),min(hi,exact)
    def ways(g,l,h,m,n):
        return max(0,min(h,n+g)-max(l,m+g)+1)
    total=inside=0
    for g in range(lo,hi+1):
        total+=ways(g,a,b,c,d)
        inside+=ways(g,max(a,1-limit),min(b,limit-1),max(c,1-limit),min(d,limit-1))
    state='conflict' if not total else 'refer' if not inside else 'below' if total==inside else 'undecided'
    return dict(possible=total,below=inside,hits=total-inside,state=state)

def run():
    cards=grid()
    for r in cards:
        p=sum(max(0,v) for v in r['contributions'])
        n=p-r['gap']
        assert min(p,n)==r['offset'] and 2*r['offset']+abs(r['gap'])==r['total']
    return dict(cards=len(cards),slide=[assess(-1000,-1000,0,g) for g in (None,-40,-50)],
                derived=assess(-1000,-1000,None,-50))
if __name__=='__main__': print(json.dumps(run(),indent=2))
