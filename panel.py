"""Paired release contest. Require purpose before reading outcomes."""
import argparse,json,sqlite3
from fractions import Fraction
from revisions import read,minute,require,Hold
MONTHS=('2026-01','2026-02','2026-03')
MODELS=('A','B')
STATES=('first','restated')
END='2026-05-01T12:00Z'

def predictions(study):
    return [(r['target'],m,r['origin'],int(r[m])) for r in read('plan') if r['study']==study for m in MODELS]
def outcomes(study):
    return [(r['target'],r['state'],r['issued'],int(r['actual'])) for r in read('outcomes') if r['study']==study]

def compare(study,purpose,cut=END,plans=None,actuals=None):
    require(study in ('one','two') and purpose in STATES,'declare study and purpose')
    require(minute(cut)<=END,'archive horizon')
    db=sqlite3.connect(':memory:')
    db.executescript("""
    CREATE TABLE plan(t TEXT,m TEXT,origin TEXT,v INTEGER NOT NULL,PRIMARY KEY(t,m)) STRICT;
    CREATE TABLE obs(t TEXT,s TEXT,issued TEXT,y INTEGER NOT NULL,PRIMARY KEY(t,s)) STRICT;
    """)
    ps=predictions(study) if plans is None else plans
    ys=outcomes(study) if actuals is None else actuals
    for t,m,o,v in ps:
        require(t in MONTHS and m in MODELS and minute(o)<t+'-01T00:00Z' and type(v)==int,'forecast basis')
        db.execute('INSERT INTO plan VALUES(?,?,?,?)',(t,m,o,v))
    for t,s,i,y in ys:
        require(t in MONTHS and s in STATES and t<minute(i)[:7] and i<=END and type(y)==int,'actual basis')
        db.execute('INSERT INTO obs VALUES(?,?,?,?)',(t,s,i,y))
    require(not db.execute("""SELECT 1 FROM obs a JOIN obs b USING(t)
        WHERE a.s='first' AND b.s='restated' AND a.issued>=b.issued""").fetchone(),'succession')
    trace=[]
    missing=[]
    for t in MONTHS:
        rows=db.execute("""SELECT p.m,p.origin,p.v,o.issued,o.y FROM plan p LEFT JOIN obs o
         ON p.t=o.t AND o.s=? AND o.issued<=? WHERE p.t=? AND p.origin<=? ORDER BY p.m""",
         (purpose,cut,t,cut)).fetchall()
        require(len({r[1] for r in rows})<=1,'different origins')
        for m in MODELS:
            item=next((r for r in rows if r[0]==m),None)
            if not item or item[-1] is None:
                missing.append([t,m,'forecast' if not item else 'outcome'])
                continue
            _,origin,v,i,y=item
            trace.append(dict(target=t,model=m,origin=origin,predicted=v,issued=i,actual=y,error=y-v))
    result=dict(study=study,purpose=purpose,asof=cut,unit='GBP million',pairs=trace,missing=missing)
    if missing:return dict(**result,status='hold')
    totals={m:sum(abs(r['error']) for r in trace if r['model']==m) for m in MODELS}
    winners=[m for m in MODELS if totals[m]==min(totals.values())]
    return dict(**result,status='paired',targets=len(MONTHS),winners=winners,
                mae={m:str(Fraction(totals[m],len(MONTHS))) for m in MODELS})

def experiments():
    out={}
    for k in ('one','two'):
        out[k]={s:compare(k,s) for s in STATES}
    broken=[r for r in predictions('one') if r[:2]!=('2026-03','A')]
    out['missing']=compare('one','first',plans=broken)
    out['early']=compare('one','restated','2026-05-01T11:59Z')
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('purpose',choices=STATES+('audit',))
    p.add_argument('--study',choices=['one','two'],default='one')
    a=p.parse_args()
    print(json.dumps(experiments() if a.purpose=='audit' else compare(a.study,a.purpose),indent=2))
