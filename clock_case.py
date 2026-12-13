"""CC1. Retests use fresh records. Clock offsets are finite, discrete and bounded."""
from datetime import datetime,timedelta
from proof import read, grant, time, amount, require, Hold, json, unique
from origin import historical, rows, totals, select, DAY

def examine(plans,case):
    unique(plans,'version')
    matches=[p for p in plans if p['version']=='A2']
    require(len(matches)==1,'missing A2')
    a=matches[0]
    lo,hi=map(amount,(case['fast_min'],case['fast_max']))
    require(0<=lo<=hi<=4,'outside CC1 evidence')
    gate=case['access']
    trace=[]
    for minutes in range(lo,hi+1):
        observed=datetime.strptime(time(a['received']),'%Y-%m-%dT%H:%MZ')
        corrected=(observed-timedelta(minutes=minutes)).strftime('%H:%M')
        event=dict(fast=minutes,raw=a['received'],corrected=corrected,access=gate)
        try:
            require(gate!='?','access record missing')
            usable=max(time(gate),time(corrected))
            event['available']=max(usable,time(a['approved']))
            pending=[dict(p,received=usable[11:16]) if p['version']=='A2' else p for p in plans]
            event['plan']=grant(pending,'11:45')['chosen']['version']
        except Hold as e:event['hold']=str(e)
        trace.append(event)
    decisions={e.get('plan') for e in trace}
    outcome='consistent' if decisions=={'A1'} else 'conflict' if decisions=={'A2'} else 'unresolved'
    return dict(case=case['case'],status=outcome,trace=trace,
                owner='independent review' if outcome=='consistent' else 'Treasury and operations')

def report():
    plans=read('plans')
    m=rows('marks.csv')
    signed=historical(rows('positions.csv'),m)
    x=signed['snapshot']
    later=grant(plans,'12:00')['chosen']
    late_mark=select(m,DAY+'T12:07Z')
    sensitivity=[]
    for rates,plan in [(False,False),(True,False),(False,True),(True,True)]:
        z=dict(x)
        if rates:z['mark']=list(late_mark)
        if plan:z['plan']=[amount(later['principal']),amount(later['bp'])]
        sensitivity.append(dict(mark=z['mark'][0],version=later['version'] if plan else 'A1',
                                terms_match=z==x,totals=totals(z)))
    return dict(cut='2026-03-30T11:45Z',unit='GBP thousands',retests=[examine(plans,c) for c in read('clocks')],
                substitutions=sensitivity)

if __name__=='__main__':print(json.dumps(report(),indent=2,default=str))
