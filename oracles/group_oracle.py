"""Minute-level direct hand timetable. Independent of datetime conversion and calendar selection."""
import sys
sys.path.insert(0,'.')
from group_run import logs,collect,report
import json
from pathlib import Path
def oracle(n,holiday):
    a='A25' if holiday or n<660 else ('A28' if n>=840 else None)
    b='B25' if n<900 else ('B28' if n>=906 else None)
    if not a or not b:return None
    return [a,b],{'A25':2300,'A28':2400}[a]+{'B25':1600,'B28':1900}[b]
r=logs()
counts={}
for minute in range(1440):
    t=f'{minute//60:02}:{minute%60:02}'
    for change in (None,'13:59','14:01'):
        x=collect(r,t,change)
        expected=oracle(minute,change is not None and change<=t)
        got=None if x['status']=='hold' else (x['base']['issues'],x['net'])
        assert got==expected,(t,change,got,expected)
        k=(change or 'C1')+' '+str(x.get('net','hold'))
        counts[k]=counts.get(k,0)+1
v=report()
assert v['receipt']['signed_net']==4000-72000*3//100//12==3820
assert v['scored']==dict(actual=3900,raw_gap=-100,signed_gap=80,income_gap=-100,cost_gap=-180)
print(sum(counts.values()),'matched',counts)
Path('evidence/group_grid.json').write_text(json.dumps(counts,indent=2))
