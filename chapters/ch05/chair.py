"""Synthetic exercises in authority. No live decisions or changes to the score."""
import csv,json
from desk import ROOT,require,Hold
from actuals import minute
DATA=ROOT/'data/chair'

def jobs():
    return json.loads((DATA/'jobs.json').read_text())

def history(case,cut,packet=None):
    p=jobs() if packet is None else packet
    a=p['approval']
    require(a==dict(time='2026-03-30T12:00Z',cost=4000,target='2026-04'),'approval')
    require(minute(cut)>=a['time'] and case in ('full','short','lost'),'question')
    hold=dict(state='hold',approved=a['cost'])
    if minute(p['retrieved'])>cut:return hold
    r=p['receipts'].get(case)
    if r is None:return hold
    s=p['source']
    version=r['selector']
    require(r['job']=='J30' and version in ('full','short') and r['source']==s['id']=='S27','link')
    require(max(minute(s['available']),minute(p['inventory'][version]))<=minute(r['time'])<=a['time']<=p['retrieved'],'order')
    require(all(type(x) is int for x in (s['routine'],s['accrual'],r['read'],r['allowance'],r['submitted'])),'money')
    amount=s['routine']+(s['accrual'] if version=='full' else 0)
    require(amount==r['read'] and amount+r['allowance']==r['submitted']==a['cost'],'receipt')
    return dict(state='traced',selector=version,approved=a['cost'],diagnostic=s['routine']+s['accrual']+r['allowance'])

def select(rows):
    seen=set()
    total=0
    for key,kind,amount in rows:
        require(isinstance(key,str) and key and key not in seen,'identity')
        seen.add(key)
        require(type(amount) is int and kind in ('charge','accrual','fee'),'entry')
        if kind!='fee':total+=amount
    require(seen,'empty')
    return total

def bills():
    with (DATA/'trial.csv').open() as f:return list(csv.DictReader(f))

def trial(short_price,excess_price,rows=None):
    require(all(type(x) is int and x>=0 for x in (short_price,excess_price)),'prices')
    totals=[0,0]
    seen=set()
    for r in bills() if rows is None else rows:
        t=r['target']
        require(t in ('2026-06','2026-07','2026-08') and t not in seen,'target')
        seen.add(t)
        m=int(t[-2:])
        require(r['origin']==f'2026-0{m-1}-20T12:00Z' and r['certificate']==f'2026-0{m+1}-05T12:00Z','trial cut')
        require(all(isinstance(r[k],str) and r[k].isascii() and r[k].isdigit() for k in ('routine','accrual','allowance','bill')),'trial units')
        base,extra,allow,bill=[int(r[k]) for k in ('routine','accrual','allowance','bill')]
        for i,start in enumerate((base,select([('D','charge',base),('A','accrual',extra)]))):
            gap=bill-start-allow
            totals[i]+=max(gap,0)*short_price+max(-gap,0)*excess_price
    require(len(seen)==3,'coverage')
    return totals

def schedule(first,second,revised=-100):
    require(all(type(v) is int for v in (first,second,revised)),'schedule')
    available=[(m,key,v) for m,key,v in ((first,'J1',200),(second,'J2',revised)) if m<=0]
    if not available:return dict(state='missing')
    last=max(r[0] for r in available)
    current=[r for r in available if r[0]==last]
    if len(current)>1:return dict(state='conflict')
    _,key,v=current[0]
    return dict(state='usable',source=key,cost=3600+v+200)

def discussion(t,end=675,purpose='discussion',current='K7',reviewed='K7',
               director=True,limitation=True,withdrawal=True,supported=True):
    """Minutes UTC on 7 May. One stipulated named meeting with an existing grant."""
    require(type(t) is int and 0<=t<1440 and type(end) is int and 600<end<=1440,'clock')
    return (600<=t<min(end,720) and purpose=='discussion' and current in ('K7','K8')
            and current==reviewed and all(x is True for x in (director,limitation,withdrawal,supported)))

def orders(third=35):
    from itertools import permutations
    require(type(third) is int and 0<=third<=60,'arrival')
    ready={'A':0,'B':0,'C':third,'T':40}
    trials=[]
    for path in permutations(ready):
        t=0
        done={}
        for job in path:
            t=max(t,ready[job])+15
            done[job]=t
        trials.append(done)
    return trials

def record(events):
    """Replay B12 from opening. Events are ordered tuples (minute,role,act,bundle).
    An accepted review attests to receipt of both analyses in this trusted exercise.
    """
    version=1
    state='open'
    dissent=False
    trail=[]
    last=-1
    for t,person,act,v in events:
        require(type(t) is int and last<t<1440 and type(v) is int,'event clock/version')
        last=t
        result='refused'
        if state=='closed':result='terminal'
        elif act=='replace' and person=='F' and v==version+1:
            version=v
            state='open'
            result='accepted'
        elif v!=version:result='stale'
        elif (person,act)==('M','test'):
            result='isolated'
        elif (person,act)==('I','object'):
            dissent=True
            state='open'
            result='accepted'
        elif (person,act)==('I','resolve') and dissent:
            dissent=False
            result='accepted'
        elif (person,act)==('I','recommend') and not dissent and state=='open':
            state='recommended'
            result='accepted'
        elif (person,act)==('K','vote') and state=='recommended' and not dissent:
            state='closed'
            result='accepted'
        trail.append([t,person,act,v,result,version,state,dissent])
    return dict(bundle=version,state=state,dissent=dissent,trail=trail)

def run():
    steps=[(1,'M','test',1),(2,'I','recommend',1),(3,'F','replace',2),
           (4,'K','vote',1),(5,'K','vote',2),(6,'I','recommend',2),(7,'K','vote',2)]
    return dict(history={case:[history(case,t) for t in ('2026-05-06T16:00Z','2026-05-07T09:00Z')] for case in ('full','short','lost')},
                trials=[trial(*p) for p in ((1,1),(2,1),(1,2))],
                schedules=[schedule(*p) for p in ((-120,1),(-120,0),(1,2),(0,0))],
                minutes={e:sum(discussion(t,e) for t in range(1440)) for e in (675,750)},
                orders={m:orders(m) for m in (35,30)},case=record(steps))
if __name__=='__main__':print(json.dumps(run(),indent=2))
