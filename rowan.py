"""Rowan v1. Reproduce one fixed packet. Signed GBP thousands."""
from desk import Hold,require,checkdate,ROOT
import csv,json,sqlite3
from collections import defaultdict
from itertools import groupby
ORIGIN='2028-03-30T12:00Z'
CERT='2028-05-03T09:00Z'
LATE='2028-05-04T09:00Z'
REVIEW='2028-05-05T12:00Z'
CONTROL=[('01','R','A','2028-04-30','income',90),
         ('02','R','B','2028-04-30','income',10),
         ('03','R','D','2028-04-30','cost',-40)]
SQL=(ROOT/'preserve.sql').read_text()

def stamp(s,n=17):
    require(type(s) is str and len(s)==n,'clock precision')
    checkdate(s)
    return s

def load():
    db=sqlite3.connect(':memory:')
    db.executescript('PRAGMA foreign_keys=ON;'+(ROOT/'rowan.sql').read_text())
    for name,table in [('journal','item'),('rules','rule')]:
        with (ROOT/'data/rowan'/(name+'.csv')).open(newline='') as f:
            reader=csv.reader(f)
            cols=[x[1] for x in db.execute('pragma table_info('+table+')')]
            require(next(reader,None)==cols,'header')
            for row in reader:
                require(len(row)==len(cols) and all(x and x.strip()==x for x in row),'field')
                if table=='item':require(row[-1].lstrip('-').isdigit() and row[-1]==str(int(row[-1])),'integer')
                db.execute('INSERT INTO '+table+' VALUES ('+','.join('?' for _ in cols)+')',row)
    return db

def validate(db):
    require(db.execute('select * from item order by line').fetchall()==CONTROL,'certificate mismatch')
    for ref,e,a,l,h,t,p in db.execute('select * from rule'):
        require(all(x and x.strip()==x for x in (ref,e,a)),'identifier')
        stamp(l,10);stamp(h,10);stamp(t)
    require(not db.execute('pragma foreign_key_check').fetchall(),'foreign reference')
    for r,t,k,issued in db.execute('select ref,retired,receipt,received from retirement join rule using(ref)'):
        require(stamp(t)>issued and k.strip(),'withdrawal')

def raw(db,cut=ORIGIN,mode='safe'):
    validate(db)
    stamp(cut)
    q=SQL
    marker=' AND m.received<=:cut'
    if mode=='where':q=q.replace(marker,' WHERE m.received<=:cut')
    elif mode=='rescue':q=q.replace(marker,' WHERE (m.received<=:cut OR m.ref IS NULL)')
    elif mode=='inner':q=q.replace('LEFT JOIN','INNER JOIN')
    else:require(mode=='safe','mode')
    return db.execute(q,{'cut':cut}).fetchall()

def report(db,review=REVIEW,purpose='origin',cut=None):
    require(stamp(review)>=CERT,'no certificate')
    require(purpose in ('origin','diagnostic'),'purpose')
    permitted=ORIGIN if purpose=='origin' else review
    if cut is not None:require(stamp(cut)==permitted,'cut conflicts with purpose')
    rows=raw(db,permitted)
    lines=[]
    totals=dict(Home=0,Flex=0,Savings=0,pending=0)
    for key,g in groupby(rows,lambda r:r[0]):
        hits=list(g)
        _,role,x,_,_=hits[0]
        candidates=[(r[3],r[4]) for r in hits if r[3] is not None]
        reason='missing' if not candidates else 'ambiguous' if len(candidates)>1 else 'assigned'
        if reason=='assigned' and (candidates[0][1]=='Savings')!=(role=='cost'):reason='role'
        tag=candidates[0][1] if reason=='assigned' else 'pending'
        totals[tag]+=x
        lines.append(dict(line=key,role=role,amount=x,candidates=candidates,status=reason,tag=tag))
    require([r['line'] for r in lines]==[x[0] for x in CONTROL],'lost line')
    require(sum(totals.values())==60 and sum(abs(r['amount']) for r in lines)==140,'bridge')
    exceptions=[r['line'] for r in lines if r['tag']=='pending']
    return dict(release='RC',review=review,cut=permitted,purpose=purpose,lines=lines,
                bank=60,assigned=60-totals['pending'],totals=totals,exceptions=exceptions,
                product='hold' if exceptions else 'diagnostic only' if purpose=='diagnostic' else 'covered')

def add_claim(db,product='Flex',at=LATE,ref='RX'):
    db.execute("insert into rule values(?,'R','B','2028-04-01','2028-05-01',?,?)",(ref,at,product))

def run():
    db=load()
    out={m:raw(db,mode=m) for m in ('safe','inner','where','rescue')}
    out['origin']=report(db)
    out['later']=report(db,purpose='diagnostic')
    try:report(db,cut=REVIEW)
    except Hold as e:out['refusal']=str(e)
    else:raise AssertionError
    add_claim(db,at=REVIEW)
    out['conflict']=report(db,purpose='diagnostic')
    db.execute("insert into retirement values('RB',?,'W5')",(REVIEW,))
    out['replacement']=report(db,purpose='diagnostic')
    assert report(db)==out['origin']
    return out
if __name__=='__main__':print(json.dumps(run(),indent=2))
