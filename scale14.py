"""R14 variations. Monetary inputs GBP thousands except for Strait's South local USD thousands."""
from itertools import product
from fractions import Fraction as F
from rowan import Hold,require
def possible(pieces,weight=1):
    require(type(weight) is int and weight>0 and all(type(x) is int and x>0 for x in pieces)
            and sum(pieces)==10,'partition')
    shares={0}
    for x in pieces:
        shares|={a+x for a in shares}
    return {x:((1+weight)*(10-x),2*x) for x in sorted(shares)}

def strait(keys=3,second=False):
    require(type(keys) is int and keys in (1,2,3),'key')
    rows=[('0047','N','a',50),('0180','N','a',-20),('0180','S','b',20),('0047','S','b',-5)]
    if second:rows.append(('0047','N','z',3))
    hits=[sum(r[:keys]==s[:keys] for s in rows) for r in rows]
    translated=[F(r[3])*(F(4,5) if r[1]=='S' else 1) for r in rows]
    return dict(hits=hits,expanded=sum(x*n for x,n in zip(translated,hits)),
                confirmed=sum(translated),held=any(v!=1 for v in hits))

def bracken(share=F(1,4),remit=64):
    require(remit is None or type(remit) in (int,F) and 40<=remit<=72,'remit')
    if share is None:
        return dict(state='hold rights',range=[22,54] if remit is None else [94-remit]*2)
    require(type(share) in (int,F) and 0<=share<=1,'share')
    retained=48+32*share
    due=120-retained
    return dict(retained=retained,due=due,earnings=retained-26,error=retained-60,
                state='tied' if remit==due else 'hold notice')

def queue(amounts,flags):
    require(all(type(x) is int for x in amounts.values()),'money')
    require(all(i in amounts and type(reason) is str and reason.strip() for i,reason in flags),'flag')
    require(len(flags)==len(set(flags)),'repeated flag')
    keys={i for i,r in flags}
    return dict(requests=len(flags),items=len(keys),gross=sum(abs(amounts[i]) for i in keys),
                signed=sum(amounts[i] for i in keys),clear=sum(v for i,v in amounts.items() if i not in keys))

if __name__=='__main__':
    import json
    print(json.dumps(dict(paths=[possible(p,w) for p in ([6,3,1],[4,4,2]) for w in (1,2)],
        identity=[strait(k,s) for s in (False,True) for k in (1,2,3)],
        shares=[bracken(),bracken(None,None),bracken(None)],
        queue=queue({'A':90,'B':10,'D':-40},[('B','label'),('B','link'),('D','label')])),default=str,indent=2))
