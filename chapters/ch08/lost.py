"""Conditional loss range on deleted D15 tickets. Same-target slots stay distinct."""
import json

Y=(60,64,69,64,69,69)
def possible(y=Y,total=398,low=60,high=74):
    if any(type(x)!=int for x in (*y,total,low,high)) or low>high:raise ValueError('integer bounds')
    states={(0,0):(1,())}
    for i,v in enumerate(y):
        nxt={}
        rest=len(y)-i-1
        for (used,loss),(n,witness) in states.items():
            for f in range(max(low,total-used-rest*high),min(high,total-used-rest*low)+1):
                k=used+f,loss+abs(v-f)
                count,path=nxt.get(k,(0,witness+(f,)))
                nxt[k]=(n+count,path)
        states=nxt
    return {l:(n,w) for (s,l),(n,w) in sorted(states.items()) if s==total}
def detail():
    p=possible()
    return dict(paths=sum(n for n,_ in p.values()),losses=p,extra_control=possible(Y[:2],135))
if __name__=='__main__':print(json.dumps(detail(),indent=2))
