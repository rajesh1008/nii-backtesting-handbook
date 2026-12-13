"""Pure isolated reconciliation. No durable state or downstream delivery."""
from desk import require,Hold

def index(rows):
    out={}
    for key,amount in rows:
        require(type(key) is str and key and key not in out and type(amount) is int,'invalid or duplicate')
        out[key]=amount
    return out

def reconcile(expected,incoming):
    try:
        require(expected is not None,'no statement')
        want=index(expected)
        require(incoming is not None,'no supplement')
        got=index(incoming)
        require(got==want,'population or amount')
        return dict(state='ready',cost=2800+sum(got.values()),count=len(got))
    except Hold as e:return dict(state='hold',reason=str(e))

def run():
    one=[('M',200)]
    two=one+[('R',-200)]
    return [reconcile(a,b) for a,b in [(one,one),(one,None),(one,one),([],[]),(two,two),(two,[]),(None,[])]]
if __name__=='__main__':
    import json
    print(json.dumps(run(),indent=2))
