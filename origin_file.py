"""Reconstruct April from the origin archive with no access to the outcome files."""
import csv,hashlib,json
from desk import ROOT,require,Hold
from origin import rows,snapshot,receipt,totals,BASE,CUT,NOON
from proof import read,grant,attest,coverage
SOURCES=('forecast.csv','origin/packet.md','origin/engine.json','origin/receipts.json','origin/marks.csv',
         'origin/positions.csv','proof/plans.csv','proof/servicing.csv','proof/replay.csv','proof/packet.md')

def reconstruct(pos,marks,plans,register,candidate):
    x=snapshot(pos,marks)
    chosen=grant(plans,'11:45')
    attest(plans,next(p for p in pos if p['id']=='B'))
    population=coverage(register,candidate,x['loan'][0])
    require(population['status']=='reconstructed','constituent coverage')
    raw=(BASE/'engine.json').read_bytes()
    proof=receipt('F01',raw)
    require(raw==(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n').encode(),'consumer mismatch')
    t=totals(x)
    with (ROOT/'data'/'forecast.csv').open() as f:
        signed=[r for r in csv.DictReader(f) if r['forecast_id']=='F01']
    require(len(signed)==1,'forecast identity')
    f=signed[0]
    require([f[k] for k in ('origin_at','target_start','target_end','horizon','cohort_id','model','assumptions','mapping_version')]==
            [NOON,'2026-04-01','2026-05-01','1','D-ALL','Q1','A1','M1'],'scope')
    require((int(f['income']),int(f['expense']),proof['result'])==(t['income'],t['expense'],t['net']),'gross tie')
    core=dict(approved=f,cut=CUT,receipt=proof,inputs=x,terms=pos,
              mark=next(m for m in marks if m['version']==x['mark'][0]),grant=chosen['chosen'],
              reproduced=t)
    core['terms']=sorted(core['terms'],key=lambda p:p['id'])
    encoded=json.dumps(core,sort_keys=True,default=str,separators=(',',':')).encode()
    return dict(core=core,sha256=hashlib.sha256(encoded).hexdigest(),
                investigation=dict(coverage=population,plan_exclusions=chosen['excluded'],
                  limitation='upstream historical constituent use unproven',owner='Servicing and independent review',
                  outcome_request='D-ALL / April / M1 / first certified under P1',human_decision=None))

def report():
    result=reconstruct(rows('positions.csv'),rows('marks.csv'),read('plans'),read('servicing'),read('replay'))
    result['archive_sha256']={name:hashlib.sha256((ROOT/'data'/name).read_bytes()).hexdigest() for name in SOURCES}
    return result
if __name__=='__main__':print(json.dumps(report(),indent=2,default=str))
