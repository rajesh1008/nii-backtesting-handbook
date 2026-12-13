"""LP1. Assessed exercise. No historical score write interface."""
from fractions import Fraction
from group_run import ROOT,csv,require,Hold,json
from origin import amount,minute
P=ROOT/'data'/'lender'
KEYS={'mark':('LN','2026-06-29'),'plan':('Lantern-R','2026-07'),'cost':('Lantern','2026-07')}
DRAWS=(('P',120000),('Q',120000))
def read():
    with (P/'archive.csv').open() as f:return list(csv.DictReader(f))
def utc(t):return minute('2026-06-29T'+t+'Z')
def select(rows,kind,cut):
    valid=[]
    rejected={}
    for r in rows:
        if r['kind']!=kind:continue
        k=r['id']
        if (r['scope'],r['period'])!=KEYS[kind] or r['ccy']!='GBP':rejected[k]='scope'
        elif r['state']!='approved':rejected[k]='no approval'
        else:
            t=max(utc(r['received']),utc(r['released']))
            if t>utc(cut):rejected[k]='late'
            else:valid.append((t,k,amount(r['value'])))
    require(valid,'missing '+kind)
    valid.sort(reverse=True)
    require(len(valid)==1 or (kind!='cost' and valid[0][0]!=valid[1][0]),'ambiguous '+kind)
    for t,k,v in valid[1:]:rejected[k]='superseded'
    t,k,v=valid[0]
    return dict(issue=k,available=t,value=v,rejected=rejected)

def compute(rows,draws=DRAWS,mark_cut='11:30'):
    require(sorted(draws)==list(DRAWS),'draw coverage')
    require(len(set(r['id'] for r in rows))==len(rows) and all(r['id'] for r in rows),'issue identity')
    picks={k:select(rows,k,mark_cut if k=='mark' else '11:30') for k in KEYS}
    rate,plan,charge=[picks[k]['value'] for k in ('mark','plan','cost')]
    require(charge==50 and picks['cost']['issue']=='S' and plan>=0,'terms')
    income=sum(Fraction(v*(rate+200),120000) for _,v in draws)+Fraction(plan*600,120000)
    cost=Fraction(180000*400,120000)
    return dict(picks=picks,income=income,base_cost=cost,engine=income-cost,cost=cost+charge,adjusted=income-cost-charge)

def assess(rows,certificate=None):
    x=compute(rows)
    archive=json.loads((P/'sealed.json').read_text()) if certificate is None else certificate
    e,s,a=[archive[k] for k in ('engine','signed','actual')]
    require((e['map'],e['funding'],sorted(e['draws']))==('M7',['U',180000,400],[list(d) for d in DRAWS]),'engine controls')
    require((s['id'],s['chair'],s['supplements'])==('L7','committee chair',['S']),'signature')
    require(utc('11:30')<utc(e['time'])<utc(s['applied'])<utc(s['time'])==utc('11:40'),'chronology')
    require((a['id'],a['certified'])==('J7','2026-08-04T09:00Z'),'outcome version')
    require(s['income']==e['income'] and s['cost']==e['cost']+50,'supplement tie')
    match=(all([x['picks'][k]['issue'],x['picks'][k]['value']]==e[k] for k in ('mark','plan'))
           and (x['income'],x['base_cost'],x['cost'])==(e['income'],e['cost'],s['cost']))
    actual=a['income']-a['cost']
    signed=s['income']-s['cost']
    error=actual-signed
    return dict(expected=x,signed=signed,actual=actual,income_gap=a['income']-s['income'],cost_gap=a['cost']-s['cost'],
        historical_error=error,engine_gap=actual-(e['income']-e['cost']),referral='lending controller' if abs(error)>=50 else None,
        process='supported' if match else 'independent challenge',replacement_allowed=False)

def report():
    r=read()
    alt=[dict(x,received='11:30') if x['id']=='M2' else x for x in r]
    later=compute(r,mark_cut='11:40')
    try:compute(r,DRAWS[:1]*2)
    except Hold as e:reason=str(e)
    else:raise AssertionError('duplicate passed')
    return dict(unit='GBP000',original=assess(r),changed=assess(alt),diagnostic=later,
                diagnostic_gap=assess(r)['actual']-later['adjusted'],blocked=reason)
if __name__=='__main__':print(json.dumps(report(),indent=2,default=str))
