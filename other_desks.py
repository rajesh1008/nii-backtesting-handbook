"""Alder and Talus. All dates UTC 2028, two closed-world teaching exercises."""
from vintage import DATA,need,instant
from fractions import Fraction as F
import json,csv
def offices():
    with (DATA/'alder.csv').open(newline='') as f:return list(csv.DictReader(f))
def group(which,docs=None,fx=F(4,5),review='2028-10-03T13:00Z'):
    need(which in ('A','B','carry') and type(fx)==F and fx>0,'policy')
    instant(review)
    early=which=='A'
    cut='2028-08-28T'+('10' if early else '14')+':45Z'
    origin='2028-08-28T'+('11' if early else '15')+':00Z'
    if review<origin:return {'state':'not issued'}
    pair={'A':['W1','E1'],'B':['W2','E2'],'carry':['W2','E1']}[which]
    selected=[]
    for key in pair:
        hit=[r for r in (offices() if docs is None else docs) if r['ref']==key and instant(r['arrived'])<=instant(cut)]
        if len(hit)!=1:return {'state':'hold '+key}
        r=hit[0]
        need(instant(r['approved'])<=instant(r['arrived']),'approval')
        need((r['office'],r['ccy'])==(('West','GBP') if key[0]=='W' else ('East','USD')),'scope')
        selected.append(int(r['amount']))
    w,e=selected
    plan=w+F(4,5)*e
    answer=dict(state='await both',pair=pair,plan=plan)
    if review>='2028-10-03T12:00Z':
        answer.update(state='scenario' if which=='carry' else 'compared',west=76-w,east=(55-e)*F(4,5),
                      translation=55*(fx-F(4,5)),error=76+55*fx-plan)
    return answer
def loan(day):
    need(type(day)==int and 1<=day<=31,'June day or after')
    return F(6*((day-1)*3600000+(31-day)*600000),36000)-5000
def talus(notice='2028-05-24T09:00Z',settle=11):
    instant(notice)
    rows=[]
    for day in [20,28]:
        known=notice<=f'2028-05-{day}T11:30Z'
        f=loan(11 if known else 31)
        y=loan(settle)
        rows.append(dict(day=day,binding=known,plan=f,actual=y,error=y-f,refer=abs(y-f)>=5000))
    return rows
if __name__=='__main__':
    trial=offices()
    trial[-1]['arrived']='2028-08-28T14:46Z'
    print(json.dumps(dict(A=group('A'),B=group('B'),later=group('B',fx=F(41,50)),late=group('B',trial),
        scenario=group('carry',trial),facility=talus(),delay=talus(settle=12)),indent=2,default=str))
