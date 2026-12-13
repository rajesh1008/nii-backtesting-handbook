"""Read-only fault experiment. Compare simulated desk records with independent source."""
from desk import ROOT,seed,align_vintages,reconcile_ledger,require
import csv,json
CUT='2026-05-06T15:00Z'

def inspect_copy(release,received,used,shown,cut=CUT):
    db=seed()
    try:
        official=align_vintages(db,'historical',cut)
        basis=reconcile_ledger(official)
        src=align_vintages(db,'flash' if release=='P' else 'historical',cut)
        require(src[0]['actual_release']==release,'release')
        reconcile_ledger(src)
        want={r['entry_id']:r['amount'] for r in src}
        cost_keys={r['entry_id'] for r in src if r['bucket']=='expense'}
        require(all(type(a) is int for k,a in received) and type(shown) is int,'units')
        got=dict(received)
        require(len(got)==len(received),'duplicate entry')
        require(len(set(used))==len(used) and set(used)<=got.keys(),'selection')
        changes=sorted(k for k in got.keys()|want.keys() if got.get(k)!=want.get(k))
        expected=cost_keys & got.keys()
        replay=-sum(got[k] for k in used)
        issues=[]
        if release!=official[0]['actual_release']:issues.append('release')
        if changes:issues.append('delivery')
        if set(used)!=expected:issues.append('selection')
        if replay!=shown:issues.append('display')
        return dict(cut=cut,release=release,received=len(got),control=sum(got.values()),
                    changes=changes,used=used,replayed=replay,shown=shown,
                    certified=basis['expense'],issues=issues,closure=False)
    finally:db.close()

def run():
    with (ROOT/'data/journal.csv').open() as f:journal=list(csv.DictReader(f))
    with (ROOT/'data/variance/intake.csv').open() as f:cases=list(csv.DictReader(f))
    out={}
    for r in cases:
        copy,release,mutation,include,shown=[r[k] for k in ('copy','release','mutation','include_accrual','shown')]
        require(mutation in ('none','drop','shift') and include in ('0','1') and copy not in out,'case')
        rows=[(t['entry_id'],int(t['amount'])) for t in journal if t['actual_release']==release]
        if mutation=='drop':rows=[(k,v) for k,v in rows if k!='04']
        if mutation=='shift':rows=[(k,v+{'03':-200,'04':200}.get(k,0)) for k,v in rows]
        used=[k for k,v in rows if k=='03' or (include=='1' and k=='04')]
        out[copy]=inspect_copy(release,rows,used,int(shown))
    return out
if __name__=='__main__':print(json.dumps(run(),indent=2))
