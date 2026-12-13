"""D: two May coupons only. Independent servicing schedule and ledger replay."""
from collections import Counter
from datetime import date
from pathlib import Path
import json
from zero_twice import read, stamp, money
from desk import Hold, require

ROOT=Path(__file__).resolve().parent/'data'/'close'
FIRST='2026-06-01T12:00Z'
REVIEW='2026-06-04T11:10Z'
BORDER='2026-06-01'
MAY='2026-05-31'

def dated(day):
    try: require(date.fromisoformat(day).isoformat()==day,'noncanonical day')
    except ValueError as exc: raise Hold('invalid day') from exc
    return day

def load(root=ROOT):
    return (list(read(root,'claims.csv','claim facility journal start end_exclusive earned_day amount known_at')),
            list(read(root,'collections.csv','receipt claim settled amount known_at')),
            list(read(root,'postings.csv','entry claim day kind income known_at')))

def unique(rows,field):
    require(len({r[field] for r in rows})==len(rows),'duplicate '+field)

def calculate(claims,receipts,postings,cut=REVIEW):
    moment=stamp(cut)
    require(stamp(FIRST)<=moment<=stamp(REVIEW),'outside teaching window')
    def visible(rows): return [r for r in rows if stamp(r['known_at'])<=moment]
    claims,receipts,postings=map(visible,(claims,receipts,postings))
    for rows,cols in ((claims,['claim','facility','journal']),(receipts,['receipt','claim']),(postings,['entry'])):
        for col in cols: unique(rows,col)
    by_id={r['claim']:r for r in claims}
    require(set(by_id)=={'K21','K22'},'schedule coverage')
    require(all(r['claim'] in by_id for r in receipts+postings),'orphan')
    collected={r['claim']:r for r in receipts}
    breaks=[]
    detail={}
    for key,s in by_id.items():
        require((s['start'],s['end_exclusive'],s['earned_day'])==('2026-05-01',BORDER,MAY),'period')
        expected=money(s['amount'])
        require((s['facility'],s['journal'],expected)==('V'+key[1:],'J'+key[1:],1900),'schedule mismatch')
        r=collected.get(key)
        if r:
            require(MAY<=dated(r['settled'])<=r['known_at'][:10] and money(r['amount'])==expected,'settlement scope')
            require(r['receipt']=='R'+key[1:],'receipt link')
        else:
            if key=='K21' or moment>=stamp('2026-06-02T09:20Z'):
                breaks.append(key+' collection evidence incomplete')
        movements=[p for p in postings if p['claim']==key]
        kinds=Counter(p['kind'] for p in movements)
        simple=Counter(earn=1)
        if kinds!=simple and kinds!=Counter(earn=1,reverse=1,replace=1):
            breaks.append(key+' posting sequence')
        may=june=0
        for p in movements:
            day=dated(p['day'])
            require(MAY<=day<=p['known_at'][:10],'posting date')
            require(p['kind'] in ('earn','reverse','replace'),'posting type')
            require(p['income'].lstrip('-').isascii() and p['income'].lstrip('-').isdecimal(),'income type')
            value=int(p['income'])
            if p['kind']=='earn':
                if (p['entry'],day,value)!=(s['journal'],MAY,expected):
                    breaks.append(key+' earning link')
            elif (not r or day!=r['settled'] or day<BORDER or
                  value!=(-expected if p['kind']=='reverse' else expected)):
                breaks.append(key+' settlement link')
            if day<BORDER: may+=value
            else: june+=value
        paid_may=expected if r and r['settled']<BORDER else 0
        paid_later=expected if r and r['settled']>=BORDER else 0
        detail[key]=dict(may_income=may,june_income=june,may_collected=paid_may,
                         june_collected=paid_later,may_due=may-paid_may,
                         unmatched_at_cut=may+june-paid_may-paid_later,
                         schedule_due_may=expected-paid_may,may_gap=may-expected,
                         cumulative_gap=may+june-expected)
        if may!=expected or june!=0: breaks.append(key+' earnings by period')
    totals={k:sum(v[k] for v in detail.values()) for k in detail['K21']}
    return dict(cut=cut,unit='GBP thousands',action='hold for Finance' if breaks else 'reconciled to visible records',
                issues=breaks,claims=detail,totals=totals)

def bridge(*args,**kwargs):
    try: return calculate(*args,**kwargs)
    except (Hold,ValueError,KeyError,TypeError) as exc:
        return dict(action='hold for Finance',issues=[str(exc)])

def extra(kind,claim='K22'):
    return dict(entry='A'+kind,claim=claim,day='2026-06-02',kind=kind,
                income='-1900' if kind=='reverse' else '1900',known_at='2026-06-02T09:20Z')

def experiments():
    s,r,j=load()
    rev,credit=extra('reverse'),extra('replace')
    omitted=[p for p in j if p['claim']!='K22']
    delayed=[dict(p,known_at='2026-06-05T11:00Z') if p['claim']=='K22' else p for p in r]
    return dict(preliminary=bridge(s,r,j,FIRST),direct=bridge(s,r,j),
                shift=bridge(s,r,omitted+[credit]),duplicate_income=bridge(s,r,j+[credit]),
                reversal_only=bridge(s,r,j+[rev]),linked=bridge(s,r,j+[rev,credit]),
                wrong_claim=bridge(s,r,j+[rev,extra('replace','K21')]),
                late_message=bridge(s,delayed,j))

if __name__=='__main__': print(json.dumps(experiments(),indent=2))
