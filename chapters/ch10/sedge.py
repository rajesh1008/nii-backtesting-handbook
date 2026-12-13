"""Examiner only. Sedge and Rill fixed classroom packets, integer GBP."""
from pathlib import Path
import csv,json
from fractions import Fraction as Q
from datetime import date,timedelta
from vintage import need,instant,distance
D=Path(__file__).resolve().parent/'exam2'
END='2028-06-03T10:00Z'
DELAY='2028-04-26T11:30Z'
def load(name):
    with (D/(name+'.csv')).open(newline='') as f:
        return list(csv.DictReader(f))
def independent():
    day=date(2028,4,1)
    income={'2028-04':0,'2028-05':0}
    while day<date(2028,6,1):
        outstanding=1200000-360000*(day>=date(2028,5,16))
        income[day.isoformat()[:7]]+=Q(outstanding*6,36000)
        day+=timedelta(days=1)
    return income
def reconcile(rows,month):
    prefix,expected,roles,fee=('A',[5,4500,8900],['Loan','D','S','T4','T4'],1800) if month=='2028-04' else ('M',[5,4300,7580],['Loan','E','D','T4','T4'],1240)
    data=sorted([r for r in rows if r['period']==month],key=lambda r:r['id'])
    amounts=[int(x['gbp']) for x in data]
    ranks=[(r['id'],r['office'],r['code']) for r in data]
    total=[len(data),sum(amounts),sum(map(abs,amounts))]
    valid=[(prefix+str(i+1),'LLLLF'[i],code) for i,code in enumerate(roles)]
    advice=int(independent()[month])
    issues=[]
    if total!=expected:issues.append('delivery control')
    if ranks!=valid:issues.append('identity or map')
    if amounts!=[advice,-fee,300,-400,400]:issues.append('amounts or pair')
    return dict(raw=data,received=total,expected=expected,issues=issues,net=None if issues else sum(amounts[:2]))
def totals(scores):
    used=[v for v in scores if None not in v]
    return [sum(map(abs,x)) for x in zip(*used)] if used else None
def exam(at=END,h9=None,ledger=None):
    instant(at)
    if h9 is not None:instant(h9)
    need(at>='2028-04-26T12:00Z','review after both meetings')
    data=load('ledger') if ledger is None else ledger
    releases={'2028-04':'2028-05-03T10:00Z','2028-05':END}
    need(all(r['period'] in releases for r in data),'period')
    actual={m:reconcile(data,m) if d<=at else dict(net=None,issues=['await certificate']) for m,d in releases.items()}
    history=load('cert')
    if h9 is not None:
        need(h9[:7]>'2027-05','history')
        history[1]['received']=h9
    result=[]
    orders=load('promises')
    need([(r['origin'],r['target']) for r in orders]==[('2028-03-26T12:00Z','2028-04'),('2028-03-26T12:00Z','2028-05'),('2028-04-26T12:00Z','2028-05')],'order')
    for r in orders:
        o,m=r['origin'],r['target']
        cut=o[:11]+'11:30Z'
        pool={x['month']:int(x['gbp']) for x in history if instant(x['received'])<=instant(cut)}
        yr='2027'+m[4:]
        last=max(pool)
        v=[int(r['model']),pool[last],pool.get(yr),int(r['budget'])]
        y=actual[m]['net']
        e=[None if y is None or x is None else y-x for x in v]
        result.append(dict(key=(o,m),h=distance(o,m),cut=cut,last=last,season=yr,values=v,errors=e,
            issues=actual[m]['issues']+([] if yr in pool else ['year unavailable, archive clerk'])))
    scores=[r['errors'] for r in result]
    return dict(ledger=actual,rows=result,common=[r['key'] for r in result if None not in r['errors']],
        total=totals(scores),pair=totals([[s[0],s[-1]] for s in scores]),
        state='hold' if any(None in s for s in scores) else 'complete')
def rill(unit='GBP',ledger=(3100,-900,50),at='2029-08-02T10:00Z'):
    instant(at)
    need(at>='2029-06-25T12:00Z','review')
    if at<'2029-08-02T10:00Z':return dict(state='await',total=None)
    loan=Q(730000*5*31,36500)
    if tuple(ledger)!=(loan,-900,50) or sum(ledger)!=2250 or sum(map(abs,ledger))!=4050:
        return dict(state='hold',owner='finance',total=None)
    y=sum(ledger[:2])
    s=[[y-m,y-z,y-2250,y-2300 if unit=='GBP' else None] for m,z in [(2000,2100),(2150,2400)]]
    return dict(state='complete' if unit=='GBP' else 'hold',owner=None if unit=='GBP' else 'planning',
                errors=s,total=totals(s),three=totals([r[:3] for r in s]))
if __name__=='__main__':
    print(json.dumps(dict(original=exam(),early=exam('2028-06-03T09:59Z'),delay=exam(h9=DELAY),
        minute=exam(h9='2028-04-26T11:31Z'),lost=exam(ledger=load('ledger')[:-2]),
        retest=[rill(),rill(None),rill(ledger=(3100,-900))]),indent=2))
