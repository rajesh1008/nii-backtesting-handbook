"""The Gill migration. Run from the book root. The paper register is trusted here."""
import csv,sqlite3,json,re
from datetime import datetime,date
from pathlib import Path
import gill
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data/vintage'
REVIEW='2028-07-03T12:00Z'
def need(x,msg):
    if not x:raise ValueError(msg)
def instant(s):
    need(type(s)==str and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}Z',s),'UTC minute')
    return datetime.strptime(s,'%Y-%m-%dT%H:%MZ')
def distance(origin,target):
    o=instant(origin)
    need(type(target)==str and re.fullmatch('[0-9]{4}-[0-9]{2}',target),'target')
    t=date.fromisoformat(target+'-01')
    return (t.year-o.year)*12+t.month-o.month
def register():
    with (DATA/'board.csv').open(newline='') as f:
        rows=list(csv.DictReader(f))
    need(rows and list(rows[0])=='ref origin target horizon equipment revolving deposit model assumption purpose parent'.split(),'board fields')
    for r in rows:
        need(len(r)==11 and all(r.values()),'board width')
        for k in ('equipment','revolving','deposit','horizon'):r[k]=int(r[k])
        r.update(entity='Gill',currency='GBP',unit='thousand',basis='E',cut=r['origin'][:10]+'T11:30Z')
    need([r['ref'] for r in rows]==['GA','GP','GP2'],'register')
    return {r['ref']:r for r in rows}
def encode(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)
def connect(path=':memory:'):
    db=sqlite3.connect(path,isolation_level=None,timeout=0)
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON')
    db.executescript((ROOT/'vintage.sql').read_text())
    return db
def lodge(db,ticket,at,r,fail=False):
    """Single writer in receipt order. New ticket for a new attempt."""
    need(type(ticket)==str and re.fullmatch('[A-Z0-9]+',ticket),'ticket')
    instant(at)
    need(type(r)==dict and type(r.get('ref'))==str and r['ref'] in register(),'reference')
    ref=r['ref']
    body=encode(r)
    db.execute('BEGIN IMMEDIATE')
    try:
        prev=db.execute('SELECT ref,arrived,body,result FROM receipt WHERE ticket=?',(ticket,)).fetchone()
        if prev:
            need(tuple(prev)[:3]==(ref,at,body),'ticket already used')
            db.commit()
            return prev['result']
        watermark=db.execute('SELECT max(arrived) FROM receipt').fetchone()[0]
        need(not watermark or at>=watermark,'rebuild in receipt order')
        authorised=register()[ref]
        need(at>=authorised['origin'],'before approval')
        row=db.execute('SELECT payload FROM issue WHERE ref=?',(ref,)).fetchone()
        if body!=encode(authorised) or (row and body!=row[0]):
            result='conflict'
        elif row:
            result='copy'
        else:
            need(instant(r['cut'])<=instant(r['origin']),'cut')
            need(r['horizon']==distance(r['origin'],r['target'])>0,'distance')
            parent=None if r['parent']=='-' else r['parent']
            if parent:
                need(db.execute('SELECT 1 FROM issue WHERE ref=? AND purpose=\'original\' AND origin<? AND target=?',
                     (parent,r['origin'],r['target'])).fetchone(),'missing predecessor')
            db.execute('INSERT INTO issue VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                 (ref,r['origin'],r['cut'],r['target'],r['horizon'],r['entity'],r['basis'],r['currency'],r['unit'],
                  r['model'],r['assumption'],r['purpose'],parent,body))
            for k in ('equipment','revolving','deposit'):
                db.execute('INSERT INTO piece VALUES(?,?,?)',(ref,k,r[k]*(-1 if k=='deposit' else 1)))
                if fail:raise RuntimeError('interrupted after first piece')
            result='stored'
        db.execute('INSERT INTO receipt VALUES(?,?,?,?,?)',(ticket,ref,at,body,result))
        db.commit()
        return result
    except BaseException:
        db.rollback()
        raise
def visible(db,when=REVIEW,target='2028-06'):
    instant(when)
    distance(when,target)
    rows=[dict(x) for x in db.execute((ROOT/'visible.sql').read_text(),{'when':when,'target':target})]
    for x in rows:
        r=register()[x['ref']]
        saved=db.execute("SELECT * FROM issue WHERE ref=?",(x['ref'],)).fetchone()
        need(saved['payload']==encode(r) and all(saved[k]==r[k] for k in ('origin','cut','target','entity','basis','currency','unit','model','assumption','purpose')) and saved['h']==r['horizon'] and (saved['parent'] or '-')==r['parent'],'issue control')
        parts=dict(db.execute('SELECT product,signed FROM piece WHERE ref=?',(x['ref'],)))
        need(parts==dict(equipment=r['equipment'],revolving=r['revolving'],deposit=-r['deposit']),'piece control')
    return rows
def review(db,when=REVIEW):
    rows=visible(db,when)
    known={r['ref']:r for r in rows}
    disputed={r[0] for r in db.execute("select ref from receipt where arrived<=? and result='conflict'",(when,))}
    actual=gill.reconcile(gill.read(),when)['full'] if when>='2028-07-03T10:00Z' else None
    result={}
    for key in ('GA','GP'):
        state='disputed' if key in disputed else 'missing' if key not in known else 'await GC' if actual is None else 'refer'
        out=dict(state=state,product='hold')
        if state=='refer':
            out['error']=actual-known[key]['net']
            if abs(out['error'])<4:out['state']='below trigger'
        result[key]=out
    return result
def bad(keys):
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE latest(target TEXT PRIMARY KEY,ref TEXT)')
    for k in keys:db.execute('INSERT OR REPLACE INTO latest VALUES(?,?)',(register()[k]['target'],k))
    key=db.execute('SELECT ref FROM latest').fetchone()[0]
    db.close()
    return key
def migrated(keys=('GP','GA')):
    db=connect()
    for i,k in enumerate(keys):
        lodge(db,'T'+str(i),'2028-07-02T09:%02dZ'%(10*i),register()[k])
    return db
if __name__=='__main__':
    log={}
    for order in (('GA','GP'),('GP','GA')):
        db=migrated(order)
        log[' '.join(order)]=dict(lost_history=bad(order),nine=visible(db,'2028-07-02T09:09Z'),both=visible(db),result=review(db))
    gp=register()['GP']
    log['repeat']=lodge(db,'R','2028-07-02T09:11Z',gp)
    log['update']=lodge(db,'U','2028-07-02T09:20Z',register()['GP2'])
    log['challenge']=lodge(db,'D','2028-07-02T09:30Z',dict(gp,equipment=51))
    log['after']=visible(db)
    log['result']=review(db)
    print(json.dumps(log,indent=2))
