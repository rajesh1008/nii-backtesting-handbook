"""Offline case D, policy P1. Amounts in GBP thousands."""
import csv, sqlite3, json
from pathlib import Path
from datetime import datetime, date
ROOT=Path(__file__).resolve().parent
CUT='2026-06-10T12:00Z'

class Hold(ValueError):
    pass

def require(test,reason):
    if not test:
        raise Hold(reason)

def checkdate(s):
    try:
        if len(s)==10:
            require(date.fromisoformat(s).isoformat()==s,'date')
        else:
            require(datetime.strptime(s,'%Y-%m-%dT%H:%MZ').strftime('%Y-%m-%dT%H:%MZ')==s,'timestamp')
    except ValueError as ex:
        raise Hold('invalid date or timestamp') from ex

def seed():
    db=sqlite3.connect(':memory:')
    db.row_factory=sqlite3.Row
    db.executescript((ROOT/'schema.sql').read_text()+'PRAGMA recursive_triggers=ON;')
    for table in ['cohorts','forecast','releases','journal','mapping']:
        with (ROOT/'data'/f'{table}.csv').open() as src:
            rows=csv.reader(src)
            header=next(rows)
            require(header==[r[1] for r in db.execute(f'pragma table_info({table})')],'header')
            for row in rows:
                require(len(row)==len(header) and all(row),'missing field')
                for k,v in zip(header,row):
                    if k.endswith('_at'):
                        require(len(v)==17,'timestamp')
                        checkdate(v)
                    if k in ('target_start','target_end','period_day','valid_from','valid_to'):
                        require(len(v)==10,'day')
                        checkdate(v)
                db.execute(f'INSERT INTO {table} VALUES ('+','.join('?'*len(row))+')',row)
    return db

def align_vintages(db,purpose,cut,forecast='F01'):
    require(len(cut)==17,'cut precision')
    checkdate(cut)
    rows=db.execute((ROOT/'align.sql').read_text(),dict(forecast=forecast,cut=cut,purpose=purpose)).fetchall()
    require(rows,'no authorised release at cutoff')
    a=rows[0]
    c=db.execute('SELECT * FROM cohorts WHERE cohort_id=?',(a['cohort_id'],)).fetchone()
    require(tuple(c)==('D-ALL','D','ALL','GBP',1000),'basis')
    require((a['forecast_id'],a['origin_at'],a['target_start'],a['target_end'],a['horizon'],a['model'],a['assumptions'],a['mapping_version'])==
        ('F01','2026-03-30T12:00Z','2026-04-01','2026-05-01',1,'Q1','A1','M1'),'forecast scope')
    return rows

def reconcile_ledger(rows):
    a=rows[0]
    require(all(r['bucket'] for r in rows),'unmapped or missing')
    require(len(rows)==a['lines'] and len({r['entry_id'] for r in rows})==len(rows),'population or ambiguous map')
    require(all(a['target_start']<=r['period_day']<a['target_end'] for r in rows),'period')
    require(sum(r['amount'] for r in rows)==a['control'],'control total')
    sums={k:sum(r['amount'] for r in rows if r['bucket']==k) for k in ['income','expense','trading','fee','internal']}
    require({r['account'] for r in rows if r['bucket']=='internal'}=={'X','Y'} and sums['internal']==0,'allocation pair')
    require({'L','D'}<={r['account'] for r in rows},'core missing')
    require(sums['income']+sums['expense']==a['control']-sums['fee']-sums['trading'],'bridge')
    return dict(income=sums['income'],expense=-sums['expense'],excluded=sums['fee']+sums['trading'])

def compute_losses(fi,fe,ai,ae):
    i,e=ai-fi,ae-fe
    return dict(income_error=i,expense_error=e,net_error=i-e,absolute_error=abs(i-e))

def replay_assumption(ai,ae,alternative=None):
    if alternative is None:
        return dict(status='abstain',reason='No approved alternative inputs supplied')
    return dict(status='diagnostic',**compute_losses(*alternative,ai,ae))

def classify_break(loss):
    if max(abs(loss[k]) for k in ('income_error','expense_error'))>=1000:
        return 'Treasury','component trigger, cause open'
    return 'Finance','below trigger, routine review'

def propose_retest(owner):
    return ('Obtain plan and event receipts. Rebuild matched legs and submit to independent review.'
            if owner=='Treasury' else 'Finance to verify release and reconcile before filing.')

def review(db,purpose='historical',cut=CUT,alternative=None,trace=None):
    trace=[] if trace is None else trace
    try:
        rows=align_vintages(db,purpose,cut)
        f=rows[0]
        rid=f['actual_release']
        trace.append(['align_vintages',purpose,cut,rid,f['released'],f['mapping_version']])
        a=reconcile_ledger(rows)
        trace.append(['reconcile_ledger',f['control'],a,[r['entry_id'] for r in rows]])
        loss=compute_losses(f['income'],f['expense'],a['income'],a['expense'])
        trace.append(['compute_losses',loss])
        diagnostic=replay_assumption(a['income'],a['expense'],alternative)
        trace.append(['replay_assumption',diagnostic])
        owner,reason=classify_break(loss)
        trace.append(['classify_break',owner,reason])
        proposal=propose_retest(owner)
        trace.append(['propose_retest',proposal])
        key=f['forecast_id']+'-'+purpose+('' if purpose=='historical' else '-'+rid)
        row=(f['forecast_id'],rid,purpose,key,loss['income_error'],loss['expense_error'],owner)
        with db:
            existing=db.execute('SELECT forecast_id,actual_release,purpose,run_id,income_error,expense_error,break_owner FROM scores WHERE run_id=?',(key,)).fetchone()
            if existing:
                require(tuple(existing)==row,'receipt mismatch')
            else:
                db.execute('INSERT INTO scores VALUES(?,?,?,?,?,?,?)',row)
        return dict(receipt=key,state='awaiting review',release=rid,unit='GBP thousand',trace=trace,**loss)
    except Hold as e:
        trace.append(['hold','Finance',str(e)])
        raise

if __name__=='__main__':
    db=seed()
    print(json.dumps([review(db,p) for p in ('flash','historical','retrospective')],indent=2))
