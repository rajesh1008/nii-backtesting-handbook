"""D, May 2026. Synthetic signed packet. Run from any directory. GBP thousands."""
import csv
import json
from datetime import datetime
from fractions import Fraction
from pathlib import Path
from desk import Hold, require, classify_break, compute_losses

DATA=Path(__file__).resolve().parent/'data'/'may'
EARLY='2026-06-04T10:30Z'
LATE='2026-06-04T11:05Z'
ORIGIN='2026-04-29T12:00Z'
DESKS=('East','West')
# The three certified control lines in the packet, separate from the observations.
CONTROLS={'F02':(9500,500,4000),'G02':(9300,500,4000),'CM':(9500,500,4000)}

def stamp(value):
    fmt='%Y-%m-%dT%H:%MZ'
    try:
        dt=datetime.strptime(value,fmt)
    except (ValueError,TypeError) as error:
        raise Hold('time format') from error
    require(dt.strftime(fmt)==value,'time format')
    return dt

def read(root,name,fields):
    with (root/name).open(encoding='utf-8',newline='') as f:
        reader=csv.DictReader(f)
        require(reader.fieldnames==fields.split(),'unexpected columns')
        for row in reader:
            require(None not in row and all(row.values()),'empty value')
            yield row

def money(v):
    require(v.isascii() and v.isdecimal(),'expected unsigned integer in this packet')
    return int(v)

def prepare(root):
    legs={k:{} for k in CONTROLS}
    for r in read(root,'legs.csv','source desk loan hedge cost'):
        k,d=r['source'],r['desk']
        require(k in legs and d in DESKS and d not in legs[k],'unexpected or duplicate desk')
        legs[k][d]=tuple(money(r[t]) for t in ('loan','hedge','cost'))
    for k,book in legs.items():
        require(set(book)==set(DESKS),'desk coverage')
        require(tuple(map(sum,zip(*book.values())))==CONTROLS[k],'signed totals')
    return legs

def net(book):
    return {desk:loan+hedge-cost for desk,(loan,hedge,cost) in book.items()}

def score(plan,actual):
    require(set(plan)==set(actual)==set(DESKS),'unpaired desks')
    errors={d:actual[d]-plan[d] for d in DESKS}
    amount=sum(map(abs,errors.values()))
    # Preserve a possible half-thousand rather than rounding it to a whole thousand.
    mean=Fraction(amount,len(errors))
    return {'desk_errors':errors,'absolute_sum':amount,'desk_count':len(errors),
            'mean_absolute_desk_error':str(mean),'bank_error':sum(errors.values()),
            'bank_count':1,'absolute_bank_error':abs(sum(errors.values()))}

def replay(root,cm,cut):
    moves=list(read(root,'transfer.csv','authority facility origin_desk reported_desk decision_at effective_on available_at'))
    require(len(moves)==1,'signed move count')
    m=moves[0]
    require(m['authority']=='T9' and m['facility']=='V17' and m['effective_on']=='2026-05-01','transfer scope')
    require(stamp(ORIGIN)<stamp(m['decision_at'])<stamp('2026-05-01T00:00Z') and
            stamp('2026-06-04T11:00Z')<=stamp(m['available_at'])<=cut,'transfer timing')
    old,new=m['origin_desk'],m['reported_desk']
    require((old,new)==DESKS,'assignment')
    totals={d:0 for d in DESKS}
    entries=set()
    facilities={}
    for r in read(root,'detail.csv','entry_id facility desk interest'):
        i,d,f=r['entry_id'],r['desk'],r['facility']
        require(d in totals and i not in entries and f not in facilities,'detail key')
        amount=money(r['interest'])
        entries.add(i)
        facilities[f]=(i,d,amount)
        totals[d]+=amount
    require(len(entries)==5 and all(totals[d]==cm[d][0] for d in DESKS),'loan tie-out')
    require(m['facility'] in facilities,'missing transferred facility')
    entry,owner,amount=facilities[m['facility']]
    require((entry,owner)==('J17',new),'posting mismatch')
    actual=net(cm)
    actual[old]+=amount
    actual[new]-=amount
    require(sum(actual.values())==sum(net(cm).values()),'conservation')
    return actual,amount

def report(cut=LATE,root=DATA):
    at=stamp(cut)
    require(at>=stamp('2026-06-04T10:00Z'),'before certified close')
    books=prepare(root)
    plans={k:net(books[k]) for k in ('F02','G02')}
    cm=net(books['CM'])
    reported={k:score(plan,cm) for k,plan in plans.items()}
    f,a=CONTROLS['F02'],CONTROLS['CM']
    losses=compute_losses(f[0]+f[1],f[2],a[0]+a[1],a[2])
    require(losses['net_error']==reported['F02']['bank_error'],'bank tie-out')
    alerts=[d for d,v in reported['F02']['desk_errors'].items() if abs(v)>=1500]
    output={'cut':cut,'unit':'GBP thousand','close':'CM','approved':'F02',
            'reported':reported,'P1':classify_break(losses)[0],'S1_referrals':alerts,
            'state':'open with segment controller' if alerts else 'routine review',
            'supplement':{'state':'unavailable','next':'Request T9 and the interest postings'}}
    if at>=stamp('2026-06-04T11:00Z'):
        try:
            alternate,value=replay(root,books['CM'],at)
            output['supplement']={'state':'diagnostic only','evidence':['T9','J17'],
              'reassigned_interest':value,'original_desk_NII':alternate,
              'scores':{k:score(plan,alternate) for k,plan in plans.items()}}
        except (Hold,OSError) as e:
            output['supplement']={'state':'hold','reason':str(e),'next':'Finance to reconcile T9 and CM'}
    return output

if __name__=='__main__':
    print(json.dumps([report(EARLY),report(LATE)],indent=2))
