"""F28 timing alternatives. d is the first morning on the new terms, 30 = 1 March."""
from collections import defaultdict
from accrual import read,price,require
import json

def trial(a,b):
    require(type(a) is type(b) is int and 1<=a<=30 and 1<=b<=30,'boundary')
    rows=read()
    for x,i in [(a,0),(b,2)]:
        d=f'2028-02-{x:02}' if x<=29 else '2028-03-01'
        rows[i]['end']=rows[i+1]['start']=d
    return sum(r['pence'] for r in price([x for x in rows if x['start']!=x['end']]))

def census():
    answers=defaultdict(list)
    for a in range(1,31):
        for b in range(1,31):
            answers[int(trial(a,b))].append([a,b])
    return dict(sorted(answers.items()))
if __name__=='__main__':print(json.dumps(census()))

def compatible(answers,shown,unit,rule='away'):
    from accrual import F,penny
    require(type(shown) is type(unit) is int and unit>0,'display')
    return {p:choices for p,choices in answers.items() if penny(F(p,unit),rule)==shown}
