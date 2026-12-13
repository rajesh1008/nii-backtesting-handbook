"""Reconcile independent inventories to an untrusted export before score eligibility."""
from collections import Counter
from pathlib import Path
import json,itertools
from zero_twice import read,prepare,DATA,DESKS,net,score
from desk import Hold,require
from close_bridge import ROOT

def rows(name):
    return list(read(ROOT,name+'.csv','source obligation journal desk signed_amount'))

def key(r): return r['source']+'/'+r['obligation']

def aggregate(records):
    amounts={desk:[0,0,0] for desk in DESKS}
    for r in records:
        raw=r['signed_amount']
        require(isinstance(raw,str) and raw.lstrip('-').isascii() and raw.lstrip('-').isdecimal(),'amount type')
        v=int(raw)
        index=('Loan','Hedge','Funding').index(r['source'])
        require((v<0 if index==2 else v>0),'direction')
        amounts[r['desk']][index]+=abs(v)
    return {desk:tuple(v) for desk,v in amounts.items()}

def reference():
    inv=rows('inventory')
    loans=read(DATA,'detail.csv','entry_id facility desk interest')
    require(sorted((r['journal'],r['obligation'],r['desk'],r['signed_amount']) for r in inv if r['source']=='Loan')==
            sorted((r['entry_id'],r['facility'],r['desk'],r['interest']) for r in loans),'loan source')
    require(len(inv)==len({key(r) for r in inv})==len({r['journal'] for r in inv})==9,'inventory population')
    require(aggregate(inv)==prepare(DATA)['CM'],'inventory controls')
    return inv

def audit(export,inv=None):
    out=dict(state='hold for Finance',unit='GBP thousands')
    try:
        if inv is None: inv=reference()
        require(len({key(r) for r in inv})==len({r['journal'] for r in inv})==len(inv)==9 and aggregate(inv)==prepare(DATA)['CM'],'source control')
        expected={key(r):r for r in inv}
        actual=Counter(map(key,export))
        journals=Counter(r['journal'] for r in export)
        out['exceptions']=dict(missing=sorted(expected.keys()-actual.keys()),
            extra=sorted(actual.keys()-expected.keys()),
            repeated=sorted(k for k,v in actual.items() if v>1),
            reused_journals=sorted(k for k,v in journals.items() if v>1),
            changed=sorted(key(r) for r in export if key(r) in expected and r!=expected[key(r)]))
        raw=aggregate(export)
        out['untrusted_totals']=dict(rows=len(export),income=sum(l+h for l,h,c in raw.values()),
            cost=sum(c for l,h,c in raw.values()),net=sum(net(raw).values()))
        if any(out['exceptions'].values()): return out
        require(raw==prepare(DATA)['CM'],'CM tie-out')
        losses=score(net(prepare(DATA)['F02']),net(raw))
        out.update(state='matched for independent review',comparison=losses,
                   referrals=sorted(d for d,e in losses['desk_errors'].items() if abs(e)>=1500))
    except (ValueError,KeyError,TypeError,OSError) as exc:
        out['reason']=str(exc)
    return out

def enumerate_omissions():
    inv=reference()
    matched=[]
    accepted=0
    for mask in itertools.product((False,True),repeat=len(inv)):
        sample=list(itertools.compress(inv,mask))
        result=audit(sample,inv)
        accepted+=int('comparison' in result)
        if result['untrusted_totals']['net']==6000:
            matched.append(dict(kept=len(sample),dropped=[key(r) for r in inv if r not in sample]))
    return dict(subsets=2**len(inv),net_matches=len(matched),accepted=accepted,
                false_matches=len(matched)-accepted,matching_cases=sorted(matched,key=lambda m:m['kept']))

def experiments():
    inv=reference()
    copy=[dict(r) for r in inv if r['obligation']!='V22']
    copy.append(dict(next(r for r in inv if r['obligation']=='V21'),journal='J99'))
    # A separate simulated redelivery in a different order. Never repair the bad export in place.
    return dict(omissions=enumerate_omissions(),candidate=audit(rows('candidate')),substitution=audit(copy),
                reissued=audit(list(reversed(inv))))

if __name__=='__main__':print(json.dumps(experiments(),indent=2))
