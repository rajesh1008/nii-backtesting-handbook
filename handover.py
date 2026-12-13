"""H1: local receiving register with a controlled crash. No messages or network."""
import hashlib,json,sqlite3,subprocess,tempfile,sys,os
from contextlib import closing
from pathlib import Path
from population_check import audit,reference
from close_bridge import experiments
from zero_twice import stamp
from desk import require,Hold

KEY='D-ALL/2026-05/F02/CM/Q5'
DEST='independent-review'
ROOT=Path(__file__).resolve().parent
def encode(x):
    return json.dumps(x,ensure_ascii=True,separators=(',',':'),sort_keys=True)
def digest(x):
    return hashlib.sha256(encode(x).encode()).hexdigest()
def issue(v):
    require(type(v) is int and v in (1,2),'unknown issue')
    rows=list(reversed(reference()))
    checks=audit(rows)
    require('comparison' in checks,'Q5 rejected')
    close=experiments()['direct']
    require(not close['issues'],'E2 rejected')
    return dict(case=KEY,version=v,destination=DEST,prior=v-1 if v==2 else None,
        prepared_by='clerk',authority='H1',controller_stamp='fictional FC-'+str(v),
        available='2026-06-04T11:30Z' if v==1 else '2026-06-04T11:36Z',
        unit='GBP thousands',period=['2026-05-01','2026-06-01'],rules=['S1','M2','Q5','E2'],
        entries=rows,earnings=10000,cost=4000,net=6000,plan=6000,
        comparison=checks['comparison'],open_referrals=checks['referrals'],
        evidence=['CM','F02','J17','T9','J21','J22','R21','R22'],
        settlements=close['totals'],review='pending',approval='none',
        request='Obtain dated balances and rates for both desks.' if v==1 else
            'Obtain dated balances and rates for both desks. Check the 11:34 customer note against the servicing history.')
def init(path):
    with closing(sqlite3.connect(path)) as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS inbox(
          case_id TEXT NOT NULL, version INTEGER NOT NULL, destination TEXT NOT NULL,
          body TEXT NOT NULL, fingerprint TEXT NOT NULL, received TEXT NOT NULL,
          PRIMARY KEY(case_id,version,destination)) STRICT;
        CREATE TRIGGER IF NOT EXISTS immutable BEFORE UPDATE ON inbox BEGIN SELECT RAISE(ABORT,'frozen'); END;
        CREATE TRIGGER IF NOT EXISTS retain BEFORE DELETE ON inbox BEGIN SELECT RAISE(ABORT,'frozen'); END;
        """)
def connect(path,mode):
    return sqlite3.connect(Path(path).resolve().as_uri()+'?mode='+mode,uri=True,timeout=2)
def retrieve(db,v):
    return db.execute('SELECT body,fingerprint,received FROM inbox WHERE case_id=? AND version=? AND destination=?',(KEY,v,DEST)).fetchone()
def receipt(row,body,at):
    require(row[0]==encode(body) and row[1]==digest(body),'content conflict')
    require(stamp(row[2])<=stamp(at),'future receipt')
    return dict(key=[KEY,body['version'],DEST],fingerprint=row[1],received=row[2],
                status='recorded',review='pending',approval='none',referrals=body['open_referrals'])
def lookup(path,body,at):
    try:
        with closing(connect(path,'ro')) as db:
            row=retrieve(db,body['version'])
            if not row or stamp(row[2])>stamp(at):
                return dict(status='unconfirmed',owner='register custodian')
            return receipt(row,body,at)
    except sqlite3.Error:
        return dict(status='unavailable',owner='register custodian')
    except Hold as e:
        return dict(status='hold',owner='Finance',reason=str(e))
def submit(path,body,at,role='clerk',crash=False):
    require(role=='clerk','role')
    version=body['version']
    authorised=issue(version)
    require(stamp(at)>=stamp(authorised['available']),'not yet available')
    with closing(connect(path,'rw')) as db:
        db.execute('BEGIN IMMEDIATE')
        prior=retrieve(db,version)
        if prior:
            return receipt(prior,body,at)
        require(encode(body)==encode(authorised),'unapproved content')
        if version==2:
            first=retrieve(db,1)
            require(first,'predecessor missing')
            receipt(first,issue(1),at)
        db.execute('INSERT INTO inbox VALUES(?,?,?,?,?,?)',(KEY,version,DEST,encode(body),digest(body),at))
        result=receipt(retrieve(db,version),body,at)
        db.commit()
        if crash: os._exit(73)  # controlled child only, after commit and before return
        return result
def count(path):
    with closing(connect(path,'ro')) as db: return db.execute('SELECT count(*) FROM inbox').fetchone()[0]
def demo():
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/'receipts.db'
        init(path)
        one,two=issue(1),issue(2)
        now='2026-06-04T11:32Z'
        before=lookup(path,one,now)
        child=subprocess.run([sys.executable,str(Path(__file__).resolve()),'--child',str(path)],capture_output=True)
        require(child.returncode==73 and not child.stdout,'child failed')
        recovered=lookup(path,one,now)
        retry=submit(path,one,now)
        n=count(path)
        conflict=dict(one,request=two['request'])
        try: submit(path,conflict,'2026-06-04T11:36Z')
        except Hold as exc: hold={'owner':'Finance','reason':str(exc)}
        else: raise RuntimeError('changed issue accepted')
        second=submit(path,two,two['available'])
        return dict(separate_empty_register=before,child_exit=child.returncode,
                    recovered=recovered,repeated=retry,rows_after_retry=n,
                    changed_request=hold,second=second,rows_after_revision=count(path))
if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--child':
        submit(sys.argv[2],issue(1),'2026-06-04T11:30Z',crash=True)
    else: print(json.dumps(demo(),indent=2))
