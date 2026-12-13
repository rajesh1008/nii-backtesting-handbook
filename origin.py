"""NX2 and DA1 teaching reconstructions. All input times are UTC, minute precision."""
from contextlib import closing
from fractions import Fraction
import csv, hashlib, io, json, re, sqlite3
from desk import ROOT, Hold, require, checkdate, seed, review
from compare_months import lender, load
BASE=ROOT/'data'/'origin'
DAY='2026-03-30'
CUT=DAY+'T11:45Z'
NOON=DAY+'T12:00Z'
AUG='2026-08-28T'
REGISTRY=dict(L='booked',B='planned',H='hedge',F='funding')

def rows(file):
    with (BASE/file).open() as src:
        return list(csv.DictReader(src))

def minute(t):
    require(isinstance(t,str) and len(t)==17,'UTC minute')
    checkdate(t)
    return t

def amount(s):
    require(isinstance(s,str) and re.fullmatch('-?[0-9]+',s),'missing or non-integral amount')
    return int(s)

def receipt(key,blob):
    control=json.loads((BASE/'receipts.json').read_text())[key]
    time={'Q1':AUG+'11:51Z','F01':DAY+'T11:46Z'}[key]
    require(minute(control['read_at'])==time,'unexpected read time')
    require((len(blob),hashlib.sha256(blob).hexdigest())==
            (control['length'],control['sha256']),'input mismatch')
    return control

def notice(n):
    r,v,s=[minute(n[k]) for k in ('received','validated','stored')]
    require(r<=v<=s,'notice chronology')
    d=amount(n['reduction'])
    require(d>0,'expected reduction')
    # The historical input is the unchanged file. Later evidence may be reviewed now.
    eligible=s<=AUG+'11:50Z'
    stop=v<=AUG+'11:58Z' and d>=400
    return dict(eligible=eligible,received_at_signing=r<=AUG+'12:00Z',
                absent_despite_eligibility=eligible,stop_required=stop,
                later_validation=v>AUG+'11:58Z',approval_conflict=stop or eligible)

def quay(n,blob=None):
    if blob is None:blob=(BASE/'frozen.csv').read_bytes()
    c=receipt('Q1',blob)
    plan=sum(amount(r['signed_amount']) for r in csv.DictReader(io.StringIO(blob.decode())))
    original=lender(load('lender.csv'),n['received'])
    require(c['result']==plan==original['forecast'],'Q1 total')
    return dict(history=n['history'],receipt=c,forecast=plan,actual=original['actual'],
                error=original['actual']-plan,**notice(n))

def select(marks,cut):
    minute(cut)
    # Keep the requested observation even when there is no eligible version.
    with closing(sqlite3.connect(':memory:')) as db:
        db.execute('create table feed(id text primary key, series, ccy, obs, available, bp)')
        for m in marks:
            r,a=minute(m['released']),minute(m['received'])
            require(len(m['observed'])==10,'observation date')
            checkdate(m['observed'])
            require(m['version'],'version')
            try:
                db.execute('insert into feed values (?,?,?,?,?,?)',
                   (m['version'],m['series'],m['currency'],m['observed'],max(r,a),m['bp']))
            except sqlite3.IntegrityError as e:raise Hold('duplicate version') from e
        hits=db.execute("""WITH wanted(series,ccy,obs) AS (VALUES(?,?,?))
            SELECT id,available,bp FROM wanted w LEFT JOIN feed f
            ON f.series=w.series AND f.ccy=w.ccy AND f.obs=w.obs AND available<=?
            ORDER BY available DESC LIMIT 2""",('APR-PLAN','GBP',DAY,cut)).fetchall()
        version,when,bp=hits[0]
        require(version is not None,'no eligible mark')
        require(len(hits)==1 or hits[1][1]!=when,'tied availability')
        return version,amount(bp)

def snapshot(positions,marks,cut=CUT):
    minute(cut)
    require(len(positions)==4 and {r['id'] for r in positions}==REGISTRY.keys(),'coverage')
    p={}
    for r in positions:
        k=r['id']
        require(r['kind']==REGISTRY[k],'classification')
        require(max(minute(r['approved']),minute(r['received']))<=cut,'position unavailable '+k)
        if k=='H':
            require(r['balance']==r['rate_bp']=='.','hedge schema')
            p[k]=amount(r['fixed_income'])
        else:
            require(r['fixed_income']=='.','position schema')
            p[k]=[amount(r['balance']),amount(r['rate_bp'])]
            require(p[k][0]>=0,'negative balance')
    return dict(forecast='F01',unit='GBP thousand',days=30,denominator=360,
                loan=p['L'],funding=p['F'],plan=p['B'],hedge=p['H'],mark=list(select(marks,cut)))

def totals(x):
    fraction=Fraction(x['days'],10000*x['denominator'])
    def accrual(pair,extra=0):
        return fraction*pair[0]*(pair[1]+extra)
    loan=accrual(x['loan'],x['mark'][1])
    new=accrual(x['plan'])
    cost=accrual(x['funding'])
    income=loan+new+x['hedge']
    return dict(loan=loan,planned=new,hedge=x['hedge'],income=income,expense=cost,net=income-cost)

def historical(positions,marks):
    packet=snapshot(positions,marks)
    raw=(BASE/'engine.json').read_bytes()
    control=receipt('F01',raw)
    require(raw==(json.dumps(packet,sort_keys=True,separators=(',',':'))+'\n').encode(),'reconstruction mismatch')
    t=totals(packet)
    with closing(seed()) as db:
        f=db.execute('SELECT * FROM forecast WHERE forecast_id=?',('F01',)).fetchone()
        require(tuple(f)==('F01',NOON,'2026-04-01','2026-05-01',1,'D-ALL','Q1','A1','M1',
                           t['income'],t['expense']),'forecast comparison')
        cert=review(db)['trace'][1][2]
    require(t['net']==control['result'],'engine total')
    return dict(snapshot=packet,receipt=control,cut=CUT,approval=NOON,totals=t,
                error=cert['income']-cert['expense']-t['net'])

def report():
    p,m=rows('positions.csv'),rows('marks.csv')
    f=historical(p,m)
    y=f['totals']['net']+f['error']
    simulations=[]
    for cut in (NOON,DAY+'T12:07Z','2026-03-31T09:02Z'):
        mark=list(select(m,cut))
        net=totals(dict(f['snapshot'],mark=mark))['net']
        simulations.append(dict(cut=cut,mark=mark,net=net,gap=y-net))
    rejected={}
    for label,call in [('substitution',lambda:receipt('Q1',(BASE/'corrected.csv').read_bytes())),
                       ('early',lambda:snapshot(p,m,DAY+'T11:43Z')),
                       ('missing',lambda:select(m[:1]+m[2:],CUT))]:
        try:call()
        except Hold as e:rejected[label]=str(e)
        else:raise AssertionError(label)
    return dict(unit='GBP thousands',quay=[quay(n) for n in rows('notices.csv')],
                historical=f,diagnostics=simulations,holds=rejected)

if __name__=='__main__':print(json.dumps(report(),indent=2,default=str))
