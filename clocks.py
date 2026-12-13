"""T13. Four dated uses of two fictional observations. Exact pence."""
import json
from datetime import datetime
from accrual import ROOT,F,require,Hold,penny

def tape():return json.loads((ROOT/'data/accrual/t.json').read_text())

def at(t):
    fmt='%Y-%m-%dT%H:%MZ'
    try:d=datetime.strptime(t,fmt)
    except (ValueError,TypeError) as ex:raise Hold('UTC timestamp') from ex
    require(d.strftime(fmt)==t,'UTC format')
    return d

def view(rows,cut,first=False,begin=4,stop=8):
    t=at(cut)
    require(type(first) is bool and type(begin) is type(stop) is int and 4<=begin<stop<=8,'window')
    obs={}
    ids=set()
    for row in rows:
        require(type(row) is list and len(row)==6,'schema')
        ref,date,v,bp,pub,receipt=row
        require(type(ref) is str and ref.strip() and ref not in ids,'id')
        ids.add(ref)
        require(date in ('2028-02-04','2028-02-07') and type(v) is int and v in (1,2)
                and type(bp) is int,'price')
        floor='2028-02-0'+('7' if date.endswith('04') else '8')+'T09:00Z'
        require(at(floor)<=at(pub)<=at(receipt),'clock')
        key=date,v
        require(key not in obs,'duplicate observation')
        obs[key]=row
    out=[]
    for d in range(begin,stop):
        date='2028-02-04' if d<7 else '2028-02-07'
        eligible=[v for a,v in obs if a==date and at(obs[a,v][-1])<=t]
        if eligible:
            require(1 in eligible,'missing predecessor')
            ref,_,_,bp,*_=obs[date,1 if first else max(eligible)]
        else:ref,bp=None,300
        out.append(dict(day=d,ref=ref,bp=bp,pence=1000*bp))
    n=sum(r['ref'] is not None for r in out)
    total=sum(r['pence'] for r in out)
    return dict(days=out,observed=n,estimate=total,complete=total if n==len(out) else None)

def earn(mode,principal=3650000000,fri=360,mon=540,pay=0):
    require(mode in ('simple','block','daily'),'mode')
    require(all(type(x) is int for x in (principal,fri,mon,pay)) and
            0<=pay<=principal and min(fri,mon)>-10000,'inputs')
    balance=F(principal)
    earned=F(0)
    for i,bp in enumerate([fri]*3+[mon]):
        if i==3:
            if mode=='block':balance+=earned
            balance-=pay
            require(balance>=0,'unfunded payment')
        add=balance*bp/3650000
        earned+=add
        if mode=='daily':balance+=add
    return earned

def carry(parts,exact=0,paid=0):
    require(type(exact) in (F,int) and type(paid) is int and penny(exact)==paid,'state')
    log=[]
    for x in parts:
        require(type(x) in (F,int),'money')
        exact+=x
        target=penny(exact)
        log.append((exact,target,target-paid,exact-target))
        paid=target
    return log

def run():
    cuts=['2028-02-07T09:08Z','2028-02-07T09:12Z','2028-02-08T09:05Z','2028-02-08T11:00Z']
    return dict(timeline=[view(tape(),t) for t in cuts],first=view(tape(),cuts[-1],True),
                interest={m:[str(earn(m)),penny(earn(m))] for m in ('simple','block','daily')},
                carry=carry([F(1,2)]*5))
if __name__=='__main__':print(json.dumps(run(),indent=2,default=str))
