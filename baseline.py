"""B17. D15 archive plus three reconstructed benchmarks. Python standard library."""
import csv,json,itertools
from pathlib import Path
from fractions import Fraction as F
from contextlib import closing
import sqlite3
import triangle as t
from vintage import instant,need
ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data/baseline'
METHODS=('model','last','year','budget')
DELAY='2028-07-27T11:30Z'
def read(file,header):
    with (DATA/file).open(newline='') as f:
        c=csv.reader(f)
        need(next(c)==header.split(),'schema')
        return [(*row[:-1],int(row[-1])) for row in c]
def history():
    return read('history.csv','period ref received net')+t.certs()
def budget():
    return read('budget.csv','period ref approved received net')
def annual(rows):
    return {m:(ref,stamp,n) for m,ref,stamp,n in rows}
def check(rows,plans):
    known={'2027-07':'H7','2027-08':'H8','2027-09':'H9','2027-10':'H10','2028-05':'H5','2028-06':'H6'}
    known.update({m:ref for m,ref,d,x in t.certs()})
    need(len(annual(rows))==len(rows),'duplicate period')
    for m,ref,d,x in rows:
        instant(d)
        need(m in known and ref==known[m] and d[:7]>m and type(x)==int,'certificate')
    need(len({p[0] for p in plans})==len(plans),'duplicate budget')
    for m,ref,a,d,x in plans:
        need(m in {k[1] for k in t.order()} and ref=='B17' and instant(a)<=instant(d) and type(x)==int,'budget')
def trial(when):
    return [(m,r,when if r=='H9' else d,x) for m,r,d,x in history()]
def build(rows=None,plans=None,at=t.END,returns=None):
    rows=history() if rows is None else list(rows)
    plans=budget() if plans is None else list(plans)
    check(rows,plans)
    closed=[r for r in rows if r[0]>='2028-07']
    panel=t.panel(at,returns,closed)
    register=annual(rows)
    orders={m:(k,d,x) for m,k,a,d,x in plans}
    out=[]
    for p in panel:
        o,m=p['origin'],p['target']
        cut=o[:11]+'11:30Z'
        limit=min(cut,at)
        last='2028-%02d'%(int(o[5:7])-1)
        year='2027'+m[4:]
        y=register[m][-1] if p['release'] not in ('future','missing') else None
        refs={}
        issues={}
        if y is None:issues['outcome']=[p['release'],'controller']
        opened=at>=o
        v={'model':p['forecast'] if p['delivery']=='on time' else None}
        if v['model'] is None:issues['model']=[p['delivery'],'custodian']
        else:refs['model']=['DQ',o,m]
        for name,k,table in [('last',last,register),('year',year,register),('budget',m,orders)]:
            row=table.get(k)
            v[name]=None
            if not opened or row is None or row[1]>limit:
                why='future' if not opened else 'absent' if row is None else 'not timely'
                issues[name]=[why,'planning' if name=='budget' else 'controller',k]
            else:
                refs[name]=[row[0],k,row[1]]
                v[name]=row[-1]
        err={n:None if x is None or y is None else y-x for n,x in v.items()}
        need(err['model']==p['error'],'archive mismatch')
        out.append(dict(key=(o,m),h=p['h'],cut=cut,release=p['release'],actual=y,
                        refs=refs,values=v,errors=err,issues=issues))
    return out
def score(panel,names=METHODS):
    names=tuple(names)
    need(names and len(set(names))==len(names) and set(names)<=set(METHODS),'methods')
    keyed={r['key']:r for r in panel}
    need(len(keyed)==len(panel) and set(keyed)==set(t.order()),'order mismatch')
    keys=[];miss=[]
    totals=dict.fromkeys(names,0)
    for k in t.order():
        row=keyed[k]
        if row['actual'] is None or any(row['values'][n] is None for n in names):
            miss.append(k)
            continue
        keys.append(k)
        for name in names:
            e=row['actual']-row['values'][name]
            need(e==row['errors'][name],'error mismatch')
            totals[name]+=abs(e)
    return dict(keys=keys,missing=miss,n=len(keys),total=totals if keys else None,
        mean={n:str(F(s,len(keys))) for n,s in totals.items()} if keys else None,
        coverage='complete' if not miss else 'hold')
def service(panel,fallback):
    need(fallback in ('last','budget'),'service')
    score(panel)
    selected=[]
    for r in panel:
        k='year' if r['values']['year'] is not None else fallback
        selected.append((r['key'],k,r['errors'][k]))
    return dict(rows=selected,total=None if any(x[2] is None for x in selected) else sum(abs(x[2]) for x in selected))
def sqlscore(panel):
    with closing(sqlite3.connect(':memory:')) as db:
        db.executescript((ROOT/'baseline.sql').read_text())
        db.executemany('INSERT INTO required VALUES(?,?)',t.order())
        for r in panel:
            db.execute('INSERT INTO received VALUES(?,?,?,?,?,?,?)',(*r['key'],r['actual'],*(r['values'][k] for k in METHODS)))
        return db.execute((ROOT/'baseline_read.sql').read_text(),{'h':0}).fetchall()
def show(panel):
    return dict(panel=panel,common=score(panel),two=score(panel,['model','budget']),
         alternative=[service(panel,f) for f in ('budget','last')],sql=sqlscore(panel))
if __name__=='__main__':
    print(json.dumps(dict(original=show(build()),delayed=show(build(trial(DELAY))),
        minute=show(build(trial('2028-07-27T11:31Z'))),model_late=show(build(returns=t.altered())),
        interim=show(build(at='2028-10-03T12:00Z'))),indent=2))
