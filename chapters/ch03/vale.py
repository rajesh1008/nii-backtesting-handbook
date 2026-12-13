"""Assessor replay. Fixed Vale statement controls independently transcribed as net credits."""
import json
from desk import require
from actuals import minute
def evaluate(changed=False,delay=0):
    require(type(changed)==bool and type(delay)==int and delay in (0,1),'exam setting')
    data=[('V1','2026-07-02T09:00Z',1200,480,720),('V2','2026-07-03T10:00Z',1210,470,740),
          ('V3',f'2026-07-09T12:0{delay}Z',1210,410,800)]
    report={}
    for purpose,cut in [('brief','2026-07-02T09:30Z'),('performance','2026-07-09T12:00Z' if changed else '2026-07-06T12:00Z'),('research','2026-07-09T12:00Z')]:
        eligible=[r for r in data if minute(r[1])<=cut and ((purpose=='brief')==(r[0]=='V1'))]
        k,t,i,c,n=eligible[0 if purpose=='performance' and not changed else -1]
        require(i-c==n,'amount')
        report[purpose]=dict(issue=k,usable=t,cut=cut,income_error=i-1250,cost_error=c-450,gap=n-800)
    p=report['performance']
    return dict(forecast='V10',changed=changed,delay=delay,views=report,closure=False,
                refer=max(abs(p['income_error']),abs(p['cost_error']))>=40)
if __name__=='__main__':print(json.dumps([evaluate(),evaluate(True),evaluate(True,1)],indent=2))
