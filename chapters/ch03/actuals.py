"""AH1. Offline archive replay, one trusted D-ALL stream, UTC minute precision."""
import csv,json
from desk import ROOT, CUT, require, checkdate, seed, reconcile_ledger, compute_losses, classify_break
DIR=ROOT/'data/history'
WORLDS=('base','delay','extra','late')
USES=('bulletin','flash','historical','retrospective')
START='2026-04-01'
END='2026-05-01'

def minute(t):
    require(isinstance(t,str) and len(t)==17,'minute UTC')
    checkdate(t)
    return t

def read(name,fields):
    with (DIR/name).open() as f:
        data=csv.reader(f)
        require(next(data,None)==fields.split(),'header')
        return list(data)

def load(world):
    require(world in WORLDS,'unknown study')
    db=seed()
    header='actual_release desk issued received granted'
    times=read('clock.csv',header)
    if world in ('extra','late'):
        times+=read('q_clock.csv',header)
        db.execute("INSERT INTO releases VALUES('Q','D-ALL',?,?,'2026-05-05T16:00Z','preliminary',7050,8)",(START,END))
        db.executemany("INSERT INTO journal VALUES(?,?,?,?,?)",read('q.csv','actual_release entry_id account period_day amount'))
    for row in times:
        if world=='delay' and row[0]=='C':
            row[3:]=['2026-05-06T10:04Z','2026-05-06T10:12Z']
        if world=='late' and row[0]=='Q':
            row[3]='2026-05-06T11:00Z'
    return db,times

def compile_history(db,times,world):
    require(world in WORLDS,'study')
    require(tuple(db.execute('SELECT * FROM cohorts WHERE cohort_id=?',('D-ALL',)).fetchone() or ())==
            ('D-ALL','D','ALL','GBP',1000),'cohort')
    require(tuple(db.execute("SELECT * FROM forecast WHERE forecast_id='F01'").fetchone() or ())==
            ('F01','2026-03-30T12:00Z',START,END,1,'D-ALL','Q1','A1','M1',10000,4000),'F01')
    expected={'P':('preliminary',7200,7),'C':('certified',7000,8),'R':('restated',6900,8)}
    if world in ('extra','late'):expected['Q']=('preliminary',7050,8)
    issues={r['actual_release']:r for r in db.execute('SELECT * FROM releases')}
    require(issues.keys()==expected.keys(),'inventory')
    require(all(len(row)==5 for row in times) and len(times)==len(issues)
            and {t[0] for t in times}==issues.keys(),'clock population')
    require(len({t[2] for t in times})==len(times),'issue collision')
    schema,views=(ROOT/'history.sql').read_text().split('CREATE VIEW events AS')
    db.executescript(schema)
    for rid,desk,issued,received,granted in times:
        for t in issued,received,granted:require(minute(t)<=CUT,'horizon')
        r=issues[rid]
        require(desk=='BRIEF' and issued<=received and issued==r['known_at'],'clock basis')
        require(tuple(r)[1:4]==('D-ALL',START,END) and tuple(r)[5:]==expected[rid],'release terms')
        db.execute("INSERT INTO clocks VALUES(?,?,?,?,?)",(rid,desk,issued,received,granted))
        rows=db.execute("""SELECT r.*,j.entry_id,j.account,j.period_day,j.amount,m.bucket
            FROM releases r JOIN journal j USING(actual_release)
            LEFT JOIN mapping m ON m.account=j.account AND m.mapping_version='M1'
             AND m.valid_from<=j.period_day AND j.period_day<m.valid_to AND m.known_at<='2026-03-30T12:00Z'
            WHERE actual_release=?""",(rid,)).fetchall()
        require(rows,'empty snapshot')
        a=reconcile_ledger(rows)
        db.execute('INSERT INTO amounts VALUES(?,?,?)',(rid,a['income'],a['expense']))
    db.executescript('CREATE VIEW events AS'+views)
    db.execute('PRAGMA query_only=ON')
    return db

def study(world='base'):
    return compile_history(*load(world),world)

def lookup(db,cut,purpose,day='2026-04-30',desk='BRIEF'):
    require('2026-03-30T12:00Z'<=minute(cut)<=CUT,'outside study')
    require(purpose in USES and desk=='BRIEF','request')
    require(isinstance(day,str) and len(day)==10,'accounting day')
    checkdate(day)
    require(START<=day<END,'outside April')
    rows=db.execute("""SELECT actual_release,status,issued,usable,earned,cost,nii
      FROM tenure WHERE purpose=? AND desk=? AND target_start<=? AND ?<target_end
       AND begins<=? AND (ends IS NULL OR ?<ends)""",(purpose,desk,day,day,cut,cut)).fetchall()
    require(len(rows)<=1,'double selection')
    case=dict(forecast='F01',cohort='D-ALL',target=[START,END],desk=desk,cut=cut,purpose=purpose,unit='GBP thousand')
    if not rows:return dict(**case,state='unavailable')
    r=dict(rows[0])
    losses=compute_losses(10000,4000,r['earned'],r['cost'])
    return dict(**case,state='available',**r,**losses,refer=classify_break(losses)[0])

def run():
    out={}
    for world in WORLDS:
        db=study(world)
        cuts=['2026-05-05T12:00Z','2026-05-08T12:00Z',CUT]
        cuts+=['2026-05-05T16:00Z']+['2026-05-06T'+t+'Z' for t in ('09:59','10:00','10:04','10:11','10:12','11:00')]
        out[world]=dict(intervals=[dict(x) for x in db.execute('SELECT * FROM tenure ORDER BY purpose,begins')],
                        queries=[lookup(db,t,p) for t in sorted(cuts) for p in USES])
    return out

if __name__=='__main__':print(json.dumps(run(),indent=2))
