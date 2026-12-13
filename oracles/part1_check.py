"""Independent small-domain checks. Invoke from NII root with normal assertions enabled."""
from pathlib import Path
from itertools import product
from datetime import date,timedelta
from fractions import Fraction
import sys,json,re
sys.path.insert(0,'.')
from chair import record,discussion,orders,trial
from february import split
from assessor.exam1.generate import paper

def assess(path):
    # Alphabet limited to valid role/verb pairs plus an invalid self-recommendation.
    # Last relevant blocker and most recent positive/negative opinion define permissions.
    acts='moarvfx'
    codes=[('M','test'),('I','object'),('I','resolve'),('I','recommend'),
           ('K','vote'),('F','replace'),('M','recommend')]
    labels=dict(zip(acts,codes))
    steps=[]
    for i,ch in enumerate(path):
        steps.append((i,*labels[ch],1+path[:i+1].count('f')))
    r=record(steps)
    closed=False
    for i,ch in enumerate(path):
        if not closed:
            s=path[:i+1]
            objections=s.rfind('o')>s.rfind('a')
            # An opinion after replacement/objection survives only if given after any outstanding objection cleared.
            j=s.rfind('r')
            valid=j>max(s.rfind('f'),s.rfind('o')) and s[:j].rfind('o')<=s[:j].rfind('a')
            closed=valid and ch=='v'
            expected=('closed' if closed else 'recommended' if valid else 'open')
            bundle=1+s.count('f')
        assert r['trail'][i][-3:]==[bundle,expected,objections],(path,i,r)
    return int(closed)

def audit():
    paths=7**5
    closed=sum(assess(''.join(chars)) for chars in product('moarvfx',repeat=5))
    for t in range(1440):
        for e in (675,750):
            assert discussion(t,e)==(t in range(600,675 if e==675 else 720))
            assert not discussion(t,e,'transaction')
    # Sixty minutes leave exactly four uninterrupted slots.
    for i in range(61):
        ways=sum(max(s.values())<=60 for s in orders(i))
        expected=6 if i==0 else 4 if i<=15 else 2 if i<=30 else 0
        assert ways==expected,(i,ways)
    for a,b in product(range(21),repeat=2):
        assert trial(a,b)==[400*a,100*a+300*b]
    start=date(2028,2,1)
    schedules=0
    for day,repayment,base in product(range(30),(0,1,1825000000,3649999999,3650000000),(360,365)):
        when=start+timedelta(days=day)
        daily=[Fraction((3650000000-(repayment if d>=day else 0))*36,1000*base) for d in range(29)]
        assert split(when.isoformat(),repayment,base)==(sum(daily[:day]),sum(daily[day:]))
        schedules+=1
    assert 4700+100-1450-150+80==3280 and 4700+100-1450+150+80==3580
    assert 3450-50-920-80+60==2460
    for i in range(1,100):
        sheet,change,answers=paper(i)
        plan,cost,limit,loan,hedge,dep,fee,adj,ctrl=map(int,re.search(
            r'income (\d+) and positive cost (\d+).*above (\d+).*loan \+(\d+), hedge (-\d+), deposit −(\d+), fee \+(\d+).*further \+(\d+).*Control \+(\d+)',sheet).groups())
        assert loan+hedge-plan==dep+adj-cost==-limit
        assert loan+hedge-dep-adj+fee==ctrl
        changed=loan+hedge-dep+adj+fee
        assert change.endswith(str(changed)+'.')
        assert list(answers.values())==[loan+hedge,dep+adj,ctrl-fee,dep-adj,changed-fee-plan+cost]
    return dict(paths=paths,prefixes=paths*5,ending_closed=closed,meeting_minutes=2880,
                arrival_variants=61,price_pairs=441,day_schedules=schedules,retest_variants=99)
if __name__=='__main__':
    a=audit()
    Path('evidence/part1_check.json').write_text(json.dumps(a,indent=2))
    print(a)
