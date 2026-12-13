"""Small exhaustive reference grids. Direct expected values are independent of SQL."""
import sys,runpy,contextlib,io,json,itertools
from pathlib import Path
from fractions import Fraction
sys.path.insert(0,'.')
from revisions import reconstruct,fen
from panel import compare,predictions,outcomes
with contextlib.redirect_stdout(io.StringIO()):
    mae=runpy.run_path('contest.py')['mae']
def run():
    flip=ties=0
    for name,a,b,f,r in [('one',[10,12,8],[11,13,10],[10,12,9],[11,13,10]),('two',[6,8,9],[7,9,10],[7,9,10],[6,8,9])]:
        for state,y in [('first',f),('restated',r)]:
            expected={m:str(mae(p,y)) for m,p in [('A',a),('B',b)]}
            assert compare(name,state)['mae']==expected
    clock=0
    for m,e in itertools.product(range(10),['2026-06-08T08:59Z','2026-06-08T09:00Z']):
        got=reconstruct('2026-05-06T10:0%dZ'%m,e)['views']
        ok=m>=(4 if e.endswith('08:59Z') else 7)
        assert got['historical'].get('net_error')==(0 if ok else None)
        assert got['bulletin']['net_error']==(0 if ok else 200)
        clock+=1
    fn=fen('2026-11-04T12:00Z')
    assert [fn[k]['net_error'] for k in ('flash','historical','research')]==[4500+100-1700-2800,4500+100-1870-2800,4480+70-1870-2800]
    grid=[]
    for changes in itertools.product([0,1],repeat=3):
        actual=[10+changes[0],12+changes[1],9+changes[2]]
        expected=[mae(p,actual) for p in ([10,12,8],[11,13,10])]
        ys=[(t,s,i,actual[int(t[-1])-1] if s=='restated' else y) for t,s,i,y in outcomes('one')]
        got=compare('one','restated',actuals=ys)
        assert list(map(Fraction,got['mae'].values()))==expected
        winners=[m for m,v in zip('AB',expected) if v==min(expected)]
        assert got['winners']==winners
        flip+=winners==['B']
        ties+=len(winners)==2
        grid.append([changes,got['mae'],winners])
    ps=predictions('one')
    for mask in range(64):
        rows=[r for j,r in enumerate(ps) if mask>>j&1]
        got=compare('one','first',plans=rows)
        assert ('mae' in got)==(mask==63) and len(got['missing'])==6-len(rows)
    return dict(clock=clock,fen=3,reference_panels=4,coverage_masks=64,grid=grid,strict_reversals=flip,ties=ties)
if __name__=='__main__':
    result=run()
    Path('evidence/revision_check.json').write_text(json.dumps(result,indent=2))
    print(result)
