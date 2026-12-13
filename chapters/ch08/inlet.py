"""Inlet answer. Keep away from the first attempt. Dated records from the packet."""
from vintage import distance,instant
import json
PAPERS={'IO':('2028-10-20',[(17,7),(20,8),(19,6)]),'IN':('2028-11-20',[(18,7),(24,7)]),
        'IS':('2028-11-20',[(16,7)])}
CLOSE={'2028-11':('2028-12-02',18,7),'2028-12':('2029-01-02',18,8),'2029-01':('2029-02-02',21,6)}
def solve(at='2029-02-02T10:00Z',late=False,unit=True):
    instant(at)
    if type(late)!=bool or type(unit)!=bool:raise ValueError('switch')
    book=[('K','IO','15:50'),('L','IN','16:01' if late else '16:00'),('M','IS','16:01'),('P','IN','16:04')]
    deliveries=[(t,k,PAPERS[k][0]+'T'+hh+'Z') for t,k,hh in book if PAPERS[k][0]+'T'+hh+'Z'<=at]
    rows=[]
    for key in ('IO','IN','IS'):
        day,values=PAPERS[key]
        origin=day+'T12:00Z'
        if origin>at:continue
        times=[d for t,k,d in deliveries if k==key]
        for target,(a,b) in zip(list(CLOSE)[-len(values):],values):
            cert,i,c=CLOSE[target]
            ok=unit or key!='IN'
            net=a-b if ok else None
            decision='scenario' if key=='IS' else 'unit hold' if not ok else 'await' if at<cert+'T09:00Z' else 'score'
            err=i-c-net if decision=='score' else None
            rows.append(dict(paper=key,origin=origin,target=target,h=distance(origin,target),net=net,
                     timely=bool(times and min(times)<=day+'T16:00Z') if at>=day+'T16:00Z' else None,
                     state=decision,error=err,refer=abs(err)>=2 if err!=None else None))
    return dict(receipts=deliveries,rows=rows)
def screen():
    return [i-c-f for (_,i,c),f in zip(CLOSE.values(),[10,11,9])]
if __name__=='__main__':print(json.dumps(dict(base=solve(),screen=screen(),late=solve(late=True),unit=solve(late=True,unit=False)),indent=2))
