"""G18. Full year. GBP whole pounds, results in pence before settlement."""
from attribution import Q,require
import json

def rate(n,add):
    require(type(n) is int and 0<=n<=200 and type(add) is int and add in (0,50),'schedule')
    return (400 if n<=100 else 300)+add
def earn(n,add,method='all'):
    bp=rate(n,add)
    require(method in ('all','excess'),'method')
    if method=='all':return Q(n*bp,100)
    return Q(min(n,100)*(400+add)+max(n-100,0)*(300+add),100)

def explain(principal=101,add=50):
    start,end=earn(100,0),earn(principal,add)
    def four(v,r):
        return dict(corners=[start,v,r,end],balance_first=[v-start,end-v],
                    price_first=[r-start,end-r],joint=end-v-r+start)
    return dict(schedule=four(earn(principal,0),earn(100,add)),
                observed=four(Q(principal*rate(100,0),100),Q(100*rate(principal,add),100)))
if __name__=='__main__':
    print(json.dumps(dict(base=explain(),unchanged=explain(add=0),
            excess=earn(101,0,'excess')),default=str,indent=2))
