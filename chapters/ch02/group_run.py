"""GC1 and GO1. Complete controller evidence assumed. Simulation only."""
from datetime import datetime,timedelta
from fractions import Fraction
from collections import Counter
from desk import ROOT,require,Hold,csv,json
from origin import amount
BASE=ROOT/'data'/'group'
ENTITIES=('Alder','Birch')

def read(name):
    with (BASE/(name+'.csv')).open() as f:return list(csv.DictReader(f))

def logs():
    return read('alder')+read('birch')

def packet():
    return json.loads((BASE/'decision.json').read_text())

def stamp(t):
    try:
        x=datetime.strptime('2026-09-'+t,'%Y-%m-%dT%H:%M')
        require(x.strftime('%dT%H:%M')==t,'timestamp format')
        return x
    except (ValueError,TypeError) as ex:raise Hold('bad time') from ex

def monday(t):
    require(isinstance(t,str),'missing time')
    return stamp('28T'+t)

def collect(rows,cut='14:00',holiday=None,calendar=None):
    now=monday(cut)
    revised=holiday is not None and monday(holiday)<=now
    cal=read('calendar') if calendar is None else calendar
    require(Counter(r['entity'] for r in cal)==Counter(ENTITIES),'calendar coverage')
    seen=set()
    for r in rows:
        require(r['entity'] in ENTITIES and r['issue'] and r['issue'] not in seen,'issue identity')
        seen.add(r['issue'])
        require(r['day'] in ('25','26','27','28'),'day outside calendar')
    selected,trace,blocked=[],{},[]
    for entity in ENTITIES:
        c=next(x for x in cal if x['entity']==entity)
        days={}
        offset=int(c['offset_hours'])
        require((offset,c['close_local'])==({'Alder':5,'Birch':1}[entity],'16:00'),'clock definition')
        for day in ('25','26','27','28'):
            state=c.get(day)
            require(state in ('open','closed'),'calendar gap')
            if state=='open' and not (revised and entity=='Alder' and day=='28'):
                days[day]=stamp(day+'T'+c['close_local'])-timedelta(hours=offset)
        due=max((d for d,t in days.items() if t<=now),default=None)
        why={}
        hits=[]
        for r in rows:
            if r['entity']!=entity:continue
            d=r['day']
            if d not in days:reason='closed'
            elif d!=due:reason='not required day'
            elif stamp(r['received'])>now:reason='not received by cut'
            elif not days[d]<=stamp(r['signed'])<=stamp(r['received']):reason='chronology'
            elif r['signer']!=entity+' controller':reason='authority'
            elif (r['target'],r['unit'])!=('2026-10','GBP000'):reason='scope'
            else:
                try:
                    require(min(amount(r['income']),amount(r['cost']))>=0,'negative')
                    hits.append(r)
                    reason='eligible'
                except Hold:reason='invalid amount'
            why[r['issue']]=reason
        trace[entity]=dict(due=due,close_utc=days[due].strftime('%dT%H:%M') if due else None,issues=why)
        if len(hits)!=1:blocked.append(entity)
        else:selected.append(hits[0])
    record=dict(cut=cut,calendar='C2' if revised else 'C1',trace=trace,
                covered=len(selected),blocked=blocked,owner='Group Control')
    if blocked:return dict(**record,status='hold',base=None)
    base=dict(forecast='G7',cut=cut,calendar=record['calendar'],issues=[r['issue'] for r in selected],
              target='2026-10',unit='GBP000',income=sum(amount(r['income']) for r in selected),
              cost=sum(amount(r['cost']) for r in selected))
    return dict(**record,status='ready',base=base,net=base['income']-base['cost'])

def adjust(base,doc,events):
    require(base is not None and base==doc['base']==packet()['base'],'base mismatch')
    seen={}
    for event in events:
        key=event.get('id')
        require(key and (key not in seen or seen[key]==event),'id conflict')
        seen[key]=event
    require(list(seen)==['O7'] and seen['O7']==doc['event'],'event coverage')
    e=seen['O7']
    s=doc['signature']
    require(e.get('proposer')=='Treasurer Lin' and e.get('authoriser')=='Controller Dev'
            and s.get('chair')=='Chair Noor','role')
    require(e.get('field')=='cost' and e.get('evidence')=='T4' and e.get('received')=='13:52','evidence')
    require(monday(e['received'])<=monday('14:00')<monday(e.get('proposed'))<monday(e.get('authorised'))
            <=monday('14:08'),'approval window')
    require(monday(e['authorised'])<=monday(e.get('applied'))<=monday(s.get('signed'))==monday('14:10'),'application window')
    charge=Fraction(72000*300*30,10000*360)
    require(type(e.get('delta')) is int and 0<e['delta']<=200 and e['delta']==charge,'cost amount')
    require(s['forecast']=='G7' and s['events']==['O7'] and
            (s['income'],s['cost'])==(base['income'],base['cost']+charge),'signature mismatch')
    return dict(base_net=base['income']-base['cost'],signed_net=s['income']-s['cost'],
                signed_income=s['income'],signed_cost=s['cost'],applied=list(seen),retries=len(events)-len(seen))

def score(sealed,actual):
    require(actual==packet()['actual'],'X7 control')
    y=actual['income']-actual['cost']
    return dict(actual=y,raw_gap=y-sealed['base_net'],signed_gap=y-sealed['signed_net'],
                income_gap=actual['income']-sealed['signed_income'],cost_gap=actual['cost']-sealed['signed_cost'])

def report():
    r=logs()
    cases=dict(freeze=collect(r),late=collect([dict(x,received='28T14:01') if x['issue']=='A28' else x for x in r]),
               zero=collect([dict(x,income='0',cost='0') if x['issue']=='A28' else x for x in r]),
               early_calendar=collect(r,holiday='13:59'),late_calendar=collect(r,holiday='14:01'),
               next_close=collect(r,'15:00'),later_query=collect(r,'15:06'))
    doc=packet()
    b=cases['freeze']['base']
    e=doc['event']
    sealed=adjust(b,doc,[e])
    failures={}
    for name,events in [('conflict',[e,dict(e,delta=181)]),('double',[e,dict(e,id='O8')]),('absent',[])]:
        try:adjust(b,doc,events)
        except Hold as exc:failures[name]=dict(status='hold',reason=str(exc),owner='Group Control')
        else:raise AssertionError(name)
    return dict(unit='GBP000',runs=cases,receipt=sealed,retry=adjust(b,doc,[e,e]),
                scored=score(sealed,doc['actual']),refused=failures)

if __name__=='__main__':print(json.dumps(report(),indent=2))
