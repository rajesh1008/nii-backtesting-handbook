"""G19, positive whole GBP and annual interest pence before rounding."""
from desk import Hold,require
from fractions import Fraction as Q
import json
def crossing(start,end,old,new,limit=50,forward=True,early=False):
    for pair in (old,new):
        require(pair is not None,'missing evidence')
        require(type(pair) is tuple and len(pair)==2 and all(type(x) is int for x in pair)
                and 1<=pair[0]<=pair[1]<=200,'limits')
    require(type(limit) in (int,Q) and limit>=0 and type(forward) is bool and type(early) is bool,'instruction')
    def bill(m,replaced):
        lo,hi=new if replaced else old
        require(type(m) is int and lo<=m<=hi,'outside offer')
        return Q(m*(8-2*(m>(99 if replaced and early else 100))+replaced),2)
    f,a=bill(start,False),bill(end,True)
    lo=max(old[0],new[0],min(start,end) if forward else 1)
    hi=min(old[1],new[1],max(start,end) if forward else 200)
    paths={}
    for m in range(lo,hi+1):
        o,n=bill(m,False),bill(m,True)
        paths[m]=dict(levels=[f,o,n,a],use=o-f+a-n,terms=n-o)
    hits=[m for m,v in paths.items() if v['terms']>=limit]
    direct=[s for m,s in [(start,'terms first'),(end,'use first')] if m in paths]
    decision='combined only' if not paths else 'all' if len(hits)==len(paths) else 'some' if hits else 'none'
    return dict(total=a-f,paths=paths,direct=direct,qualifying=hits,decision=decision)
def run():
    rows={k:crossing(100,101,(1,x),(y,200)) for k,x,y in
          [('first',100,1),('second',200,101),('both',100,101)]}
    rows.update(normal=crossing(90,110,(1,105),(95,200)),repair=crossing(90,110,(1,105),(95,200),early=True))
    try:crossing(100,101,None,(1,200))
    except Hold as e:rows['missing']=str(e)
    return rows
if __name__=='__main__':print(json.dumps(run(),default=str,indent=2))
