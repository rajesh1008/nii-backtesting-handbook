"""D, BB1 / PP1. Evidence for reconstruction only. Monetary scale GBP thousands."""
import csv, json, sqlite3, itertools
from collections import Counter
from contextlib import closing
from desk import ROOT, Hold, require, checkdate
from origin import rows, amount, minute, DAY, historical, totals

BASE=ROOT/'data'/'proof'
SCOPE=('D','ALL','2026-04','GBP','B')
FIELDS=('entity','segment','month','ccy','item')
def read(name):
    with (BASE/(name+'.csv')).open() as f:
        return list(csv.DictReader(f))

def time(t):
    return minute(DAY+'T'+t+'Z')

def unique(data,key):
    ids=[r[key] for r in data]
    require(all(ids) and len(ids)==len(set(ids)),key+' missing or repeated')

def expected(source):
    unique(source,'facility')
    due,excluded={},{}
    for r in source:
        k=r['facility']
        a,b=r['start'],r['end']
        for t in (a,b):
            require(len(t)==10,'date precision')
            checkdate(t)
        require(a<b and r['kind'] in ('planned','booked'),'scope')
        v=amount(r['principal'])
        require(v>=0,'principal')
        known=time(r['received'])
        if known>time('11:45'):excluded[k]='late'
        elif r['kind']=='planned':excluded[k]='plan'
        elif b<='2026-04-01':excluded[k]='ended'
        elif a>='2026-05-01':excluded[k]='future'
        else:
            require(a<='2026-04-01' and b>='2026-05-01','partial accrual '+k)
            require(known<=time('11:15'),'refresh L '+k)
            due[k]=v
    return due,excluded

def bridge(due,delivery,total):
    counts=Counter(k for k,v in delivery)
    return dict(missing=sorted(due.keys()-counts.keys()),extra=sorted(counts.keys()-due.keys()),
                repeated={k:n for k,n in counts.items() if n>1},
                changed=sorted({k for k,v in delivery if k in due and due[k]!=v}),
                sum_break=sum(v for _,v in delivery)!=total)

def coverage(source,delivery,total):
    due,excluded=expected(source)
    unique(delivery,'line')
    pairs=[]
    for r in delivery:
        require(r['pool']=='L' and r['facility'],'wrong destination or blank facility')
        value=amount(r['principal'])
        require(value>=0,'negative')
        pairs.append((r['facility'],value))
    issues=bridge(due,pairs,total)
    ok=not any(issues.values())
    return dict(status='reconstructed' if ok else 'hold',
                owner='independent review' if ok else 'Servicing and Treasury data control',
                expected=due,excluded=excluded,issues=issues,lines=delivery,
                principal=sum(x[1] for x in pairs),historical_constituents='unproven')

def grant(records,cut):
    unique(records,'version')
    eligible,reason={},{}
    instant=time(cut)
    for r in records:
        k=r['version']
        if tuple(r[f] for f in FIELDS)!=SCOPE:
            reason[k]='outside scope'
            continue
        if r['state']=='draft':
            require(r['approved']=='-','draft approval')
            reason[k]='draft'
            continue
        require(r['state']=='approved','state')
        since=max(time(r['approved']),time(r['received']))
        if since>instant:
            reason[k]='later'
            continue
        require(amount(r['principal'])>=0,'negative plan')
        amount(r['bp'])
        eligible[k]=(since,r)
    require(eligible,'no eligible grant')
    for k,(t,r) in eligible.items():
        parent=r['replaces']
        if parent!='-':
            require(parent in eligible,'missing predecessor')
            require(eligible[parent][0]<t,'tie or reversed chain')
            require(parent not in reason,'branch')
            reason[parent]='replaced by '+k
    live=sorted(eligible.keys()-reason.keys())
    require(len(live)==1,'competing grants '+','.join(live))
    k=live[0]
    return dict(cut=instant,chosen=eligible[k][1],available=eligible[k][0],excluded=reason)

def attest(records,position):
    chosen=grant(records,'11:45')['chosen']
    require(position['id']=='B' and position['kind']=='planned','expected B')
    require((chosen['version'],chosen['principal'],chosen['bp'],time(chosen['approved']),time(chosen['received']))==
            ('A1',position['balance'],position['rate_bp'],position['approved'],position['received']),'signed plan conflict')
    return chosen['version']

def enumerate_files(due):
    result=Counter()
    for candidate in itertools.product(due.items(),repeat=len(due)):
        issues=bridge(due,candidate,sum(due.values()))
        result['all']+=1
        result['sum_pass']+=not issues['sum_break']
        result['full_pass']+=not any(issues.values())
    return dict(result)

def sql_check(items):
    # Two deliveries in the suspect file give K2 the same economic line.
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('create table sent(line text primary key, facility text, principal integer)')
        db.executemany('insert into sent values (?,?,?)',[(r['line'],r['facility'],amount(r['principal'])) for r in items])
        q='select facility,principal from sent where line<=? {} select facility,principal from sent where line>?'
        return {op:db.execute(q.format(op),('02','02')).fetchall() for op in ['UNION','UNION ALL']}

def report():
    src,plans=read('servicing'),read('plans')
    pos=rows('positions.csv')
    signed=historical(pos,rows('marks.csv'))
    x=signed['snapshot']
    y=signed['totals']['net']+signed['error']
    b=next(r for r in pos if r['id']=='B')
    proof=attest(plans,b)
    checks={name:coverage(src,read(name),x['loan'][0]) for name in ('candidate','replay')}
    diagnostics=[]
    for cut in ['11:43','11:44','11:45','11:46','11:47','12:00']:
        event=grant(plans,cut)
        a=event['chosen']
        net=totals(dict(x,plan=[amount(a['principal']),amount(a['bp'])]))['net']
        diagnostics.append(dict(**event,net=net,gap=y-net))
    failures={}
    for name,change in [('orphan',dict(replaces='X')),('rival',dict(replaces='-')),
                        ('early',{}),('branch',dict(replaces='A0'))]:
        altered=[dict(a,received='11:45',**change) if a['version']=='A2' else a for a in plans]
        try:attest(altered,b)
        except Hold as e:failures[name]=dict(reason=str(e),owner='Treasury',status='hold')
        else:raise AssertionError(name)
    return dict(forecast='F01',unit='GBP thousands',historical_net=signed['totals']['net'],
                historical_error=signed['error'],coverage=checks,plan=proof,queries=diagnostics,
                rejections=failures,enumeration=enumerate_files(checks['replay']['expected']),
                sql=sql_check(read('candidate')))

if __name__=='__main__':print(json.dumps(report(),indent=2,default=str))
