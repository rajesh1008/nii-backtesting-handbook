"""N20. One closed set of instructions, GBP millions. Local exercise only."""
import json
from collections import Counter
from desk import ROOT, Hold, require

def load():
    return json.loads((ROOT/'data/overnight/night.json').read_text())

def word(s):
    return type(s) is str and bool(s.strip())

def minute(m):
    return type(m) is int and 0<=m<60

def account(s):
    return word(s) and s[0] in 'ER' and s[1:].isdigit()

def rows(a,n):
    require(type(a) is list and all(type(t) is list and len(t)==n for t in a),'row shape')
    return a

def party(history,account_id,t):
    names=[]
    for a,b,e,p in rows(history,4):
        require(account(a) and minute(b) and type(e) is int and b<e<=60 and word(p),'history')
        if a==account_id and b<=t<e:
            names.append(p)
    return (names[0],None) if len(names)==1 else (None,'overlap' if names else 'gap')

def report(d,cut):
    require(type(d) is dict and set(d)==set(load()) and (d['run'],d['currency'])==('N20','GBP') and minute(cut),'scope')
    positions=rows([d['open'],d['close']],2)
    require(all(type(x) is int and x>=0 for pair in positions for x in pair),'positions')
    out=dict(expense_gbp=d['close'][1]*40000,cut=cut)
    posts={}
    seen=set()
    for k,m,p,s,a,v in rows(d['messages'],6):
        require(minute(m),'receipt time')
        if m>cut:continue
        require(word(k) and k not in seen,'delivery')
        seen.add(k)
        require(word(p) and word(s) and account(a) and type(v) is int and v!=0,'posting')
        require(posts.setdefault(p,(s,a,v))==(s,a,v),'conflicting posting '+p)
    confirmed=set()
    for name,t in rows(d['final'],2):
        require(minute(t),'confirmation time')
        if t<=cut:
            require(word(name) and name not in confirmed,'confirmation')
            confirmed.add(name)
    instructions=d['instructions']
    require(type(instructions) is dict and all(word(i) for i in instructions),'instruction')
    for a,b,v,split in rows(list(instructions.values()),4):
        require(account(a) and account(b) and a[0]!=b[0] and type(v) is int and v>0 and type(split) is bool,'terms')
    moved=Counter()
    parts=Counter()
    expected=Counter()
    balance=dict(zip('ER',d['open']))
    register={}
    cancelled=set()
    time=-1
    gross=0
    for s,i,t,a,b,v,undo in rows(d['schedule'],7):
        require(word(s) and s not in register and minute(t) and time<=t and type(v) is int and v>0,'sequence')
        time=t
        if undo is None:
            require(word(i) and i in instructions and [a,b]==instructions[i][:2],'route')
            parts[i]+=1
            moved[i]+=v
        else:
            require(i is None and word(undo) and undo in register and undo not in cancelled and
                    register[undo][1:]==(b,a,v,None),'reversal')
            cancelled.add(undo)
        register[s]=(t,a,b,v,undo)
        expected[s,a,-v]+=1
        expected[s,b,v]+=1
        balance[a[0]]-=v
        balance[b[0]]+=v
        require(min(balance.values())>=0,'negative product')
        gross+=v
    for i,(_,_,v,split) in instructions.items():
        require(moved[i]==v and (parts[i]==1 or split),'instruction total or authority')
    actual=Counter(posts.values())
    require(not (actual-expected) and confirmed<=register.keys(),'unexpected evidence')
    missing=sorted(register.keys()-confirmed)
    absent=list((expected-actual).elements())
    out.update(deliveries=len(seen),postings=len(posts),pending=missing,absent=absent,
               confirmed=sorted(confirmed),read=sorted(seen))
    if missing or absent:return dict(out,status='WAIT')
    require([balance['E'],balance['R']]==d['close'],'positions disagree')
    groups={}
    standing=0
    for s,(t,a,b,v,undo) in register.items():
        if undo or s in cancelled:continue
        standing+=v
        x,err=party(d['history'],a,t)
        y,err2=party(d['history'],b,t)
        groups[s]=[err or err2 or ('same' if x==y else 'other'), v if b.startswith('R') else -v]
    return dict(out,status='BALANCED',gross=gross,standing=standing,groups=groups,
                net=balance['R']-d['open'][1],settlements=len(register))

def variants():
    d=load()
    d['messages'][2][1]=12
    d['messages'][2][-1]=24
    yield 'bad copy unseen',d,11
    yield 'bad copy seen',d,12
    d=load()
    d['messages'].pop(2)
    d['instructions']['I9']=['E1','R1',25,False]
    d['schedule'].append(['S9','I9',57,'E1','R1',25,None])
    d['messages']+=[['F',8,'P5','S9','E1',-25],['G',9,'P6','S9','R1',25]]
    d['final'].append(['S9',10])
    yield 'second wrong positions',d,11
    d['close']=[35,65]
    yield 'second',d,11
    d['close']=[60,40]
    d['schedule'].append(['S10',None,58,'R1','E1',25,'S9'])
    d['messages']+=[['H',9,'P7','S10','R1',-25],['J',10,'P8','S10','E1',25]]
    d['final'].append(['S10',11])
    yield 'reversal',d,11
    d['schedule'][-1][1]='I10'
    d['schedule'][-1][-1]=None
    d['instructions']['I10']=['R1','E1',25,False]
    yield 'voluntary',d,11
    d=load()
    d['messages'].pop(2)
    d['messages'][0][-1]=-15
    d['messages'][1][-1]=15
    d['schedule'][0][-2]=15
    d['schedule'].insert(1,['S11','I7',54,'E1','R1',10,None])
    d['messages']+=[['K',9,'P9','S11','E1',-10],['L',10,'P10','S11','R1',10]]
    d['final'].append(['S11',11])
    yield 'no authority',d,11
    d['instructions']['I7'][-1]=True
    yield 'split',d,11
    for kind in ['gap','overlap']:
        d=load()
        if kind=='gap':d['history'][1][2]=54
        else:d['history'][2][1]=54
        yield kind,d,11

def run():
    trace={str(m):report(load(),m) for m in (8,10,11)}
    for name,d,t in variants():
        try:trace[name]=report(d,t)
        except Hold as exc:trace[name]={'hold':str(exc)}
    return trace

if __name__=='__main__':print(json.dumps(run(),indent=2))
