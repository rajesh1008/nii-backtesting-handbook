"""Full-year price schedule held fixed. Exact GBP and basis points."""
import json
from fractions import Fraction as F
from desk import require,ROOT,Hold

def load(name):
    return json.loads((ROOT/'data/overnight/returns.json').read_text())[name]

def bridge(d,customer=False):
    require(type(d) is dict and set(d)=={'rows','controls','rates','home'} and type(customer) is bool,'schema')
    rows,controls,rates,home=[d[k] for k in ('rows','controls','rates','home')]
    require(type(rows) is list and type(controls) is list and len(rows)==len(controls)==2 and
            type(rates) is dict and all(type(k) is str and k and type(v) is int for k,v in rates.items()),'book')
    require(type(home) is list and all(type(x) is str for x in home) and
            0<len(set(home))==len(home) and set(home)<=rates.keys(),'scope')
    views=[]
    for sheet,checks in zip(rows,controls):
        require(type(sheet) is list and type(checks) is list and len(checks)==2 and
                all(type(x) is int for x in checks),'sheet')
        amounts={}
        for row in sheet:
            require(type(row) is list and len(row)==3,'record')
            k,q,r=row
            require(type(k) is str and k not in amounts and type(q) is int and q>=0 and type(r) is int,'key or unit')
            amounts[k]=q,r
        missing=sorted(rates.keys()-amounts.keys())
        extra=sorted(amounts.keys()-rates.keys())
        require(not missing and not extra,f'missing {missing} unexpected {extra}')
        require(sum(q for q,r in amounts.values())==checks[0],'funding')
        require(sum(q*r*100 for q,r in amounts.values())==checks[1],'expense')
        require(all(r==rates[k] for k,(q,r) in amounts.items()),'quote')
        chosen=home if customer else rates
        base=sum(amounts[k][0] for k in chosen)
        require(base>0,'denominator')
        weights={k:F(amounts[k][0],base) for k in chosen}
        money={k:amounts[k][0]*rates[k]*100 for k in chosen}
        bill=sum(money.values())
        views.append(dict(base=base,w=weights,money=money,bill=bill,bp=F(bill,100*base)))
    a,b=views
    frozen={k:w*b['base'] for k,w in a['w'].items()}
    mix={k:b['money'][k]-frozen[k]*rates[k]*100 for k in frozen}
    growth=(b['base']-a['base'])*a['bp']*100
    require(growth+sum(mix.values())==b['bill']-a['bill'],'bridge')
    return dict(plan=a,actual=b,frozen_m=frozen,growth=growth,mix=mix,
                mix_bp=b['bp']-a['bp'],nii=a['bill']-b['bill'])

def changes():
    d=load('Larch')
    d['rows'][1].pop()
    yield 'missing',d
    d=load('Larch')
    d['rows'][1][-1][0]='Other'
    yield 'wrong line',d
    for name in ['uniform','proportional','balances','pairs','duplicate']:
        d=load('Otter')
        a,b=d['rows']
        if name=='uniform':
            d['rates']=dict.fromkeys(d['rates'],200)
            for row in a+b:row[2]=200
            d['controls']=[[200,4000000],[300,6000000]]
        elif name=='proportional':
            for r,m in zip(b,[105,135,60]):r[1]=m
            d['controls'][1][1]=5700000
        elif name=='balances':b[1][1],b[2][1]=b[2][1],b[1][1]
        elif name=='pairs':b[1][1:],b[2][1:]=b[2][1:],b[1][1:]
        else:b[2][0]='Current'
        yield name,d

def run():
    results={k:[bridge(load(k),c) for c in (False,True)] for k in ('Larch','Otter')}
    for k,d in changes():
        try:results[k]=bridge(d)
        except Hold as e:results[k]=str(e)
    return results
if __name__=='__main__':print(json.dumps(run(),indent=2,default=str))
