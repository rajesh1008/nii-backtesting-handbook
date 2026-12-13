"""Independent paper schedules and signed amounts, compared to SQL interval selection."""
from datetime import datetime, timedelta
from pathlib import Path
import sys,json
sys.path.insert(0,'.')
from actuals import study,lookup
P='2026-05-04T08:00Z'
Q='2026-05-05T16:00Z'
C='2026-05-06T10:00Z'
D='2026-05-06T10:12Z'
R='2026-06-09T09:00Z'
fmt='%Y-%m-%dT%H:%MZ'
def oracle(world,t,p):
    cert=D if world=='delay' else C
    if p=='historical':return 'C' if t>=cert else None
    if p=='flash':return 'P' if t>=P else None
    if t>=R:return 'R'
    if t>=cert:return 'C'
    if p=='retrospective':return None
    if world=='extra' and t>=Q:return 'Q'
    return 'P' if t>=P else None

def audit():
    totals={'P':8600+400-2800,'Q':8600+400-2800-150,'C':8600+400-2800-200,'R':8600+300-2800-200}
    times={datetime.strptime(v,fmt)+timedelta(minutes=m) for v in [P,Q,C,D,R,'2026-05-06T11:00Z'] for m in range(-65,66)}
    times.update(datetime(2026,4,1)+timedelta(days=i) for i in range(71))
    result={}
    for world in ('base','delay','extra','late'):
        db=study(world)
        counts={}
        for dt in sorted(times):
            t=dt.strftime(fmt)
            for p in ('bulletin','flash','historical','retrospective'):
                rid=oracle(world,t,p)
                row=lookup(db,t,p)
                assert row.get('actual_release')==rid,(row,rid)
                if rid:
                    assert row['nii']==totals[rid] and row['net_error']==totals[rid]-6000
                    assert row['absolute_error']==abs(totals[rid]-6000)
                else:assert row['state']=='unavailable' and 'net_error' not in row
                k=p+' '+(rid or 'absent')
                counts[k]=counts.get(k,0)+1
        result[world]=counts
    return dict(cuts=len(times),comparisons=len(times)*16,matches=result)
if __name__=='__main__':
    a=audit()
    Path('evidence/history_oracle.json').write_text(json.dumps(a,indent=2))
    print(a)
