"""Independent pencil schedules, explicit totals. Run from project root."""
from pathlib import Path
import json,sys,itertools
sys.path.insert(0,'.')
from decision import group,paired,CALL,latest,events,predictions
def audit():
    checks=0
    for study,first,mixed,rev in [('one',['1/3','1'],['1','1/3'],['4/3','0']),('two',['1','0'],['1/3','2/3'],['0','1'])]:
        d=paired(study)
        assert [list(r['mae'].values()) for r in (d['first'],latest(study,CALL),d['restated'])]==[first,mixed,rev]
        for mask in itertools.product([False,True],repeat=6):
            rows=[r for r,keep in zip(predictions(study),mask) if keep]
            a=paired(study,plans=rows)
            assert (a['comparison']=='ready')==all(mask) and not a['closure']
            assert a['reversal']==(True if all(mask) else None)
            checks+=1
    correct={tuple(q) for q in paired('one')['explain']}
    page=latest('one',CALL)['chosen']
    mixed={(t,k) for t,k,o,v in predictions('one') if abs(page[t][2]-v)>=1}
    assert correct & mixed=={('2026-03','A'),('2026-03','B')}
    assert correct-mixed=={('2026-01','B'),('2026-02','B')}
    assert mixed-correct=={('2026-01','A'),('2026-02','A')}
    def minutes(q):
        a=sum(team=='A' for _,team in q)
        b=len(q)-a
        return [a*30+b*120,a*30+int(b>0)*120]
    effort={'correct':minutes(correct),'mixed':minutes(mixed)}
    assert effort=={'correct':[390,150],'mixed':[210,210]}
    exact=[]
    for m in range(60):
        r=group(f'2026-05-06T10:{m:02d}Z')
        expected=2400+1600 if m<20 else None if m<30 else 2400+1580
        assert r['current'].get('nii')==expected and r['historical']['gap']==-120 and r['preliminary']['gap']==-200
        exact.append(expected)
    variants=0
    for start in range(16,24):
        for end in range(25,34):
            rows=events()
            for j,m in ((4,0),(5,start),(7,end)):
                rows[j]['time']=f'2026-05-06T10:{m:02d}Z'
            for minute in range(15,35):
                answer=group(f'2026-05-06T10:{minute:02d}Z',rows)
                assert answer['current'].get('gap')==(0 if minute<start else None if minute<end else -20)
                variants+=1
    return dict(queue_minutes=effort,paired_masks=checks,group_minute_results=exact,stop_comparisons=variants)
if __name__=='__main__':
    a=audit()
    Path('evidence/decision_check.json').write_text(json.dumps(a,indent=2))
    print(a)
