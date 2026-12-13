"""Alternative June pricing exercise, unconnected to the Gill model."""
from vintage import DATA,instant,need
from datetime import date
from fractions import Fraction as F
import csv,json
def rates():
    with (DATA/'rates.csv').open(newline='') as f:
        return list(csv.DictReader(f))
def price(bp):
    return F(1200000*bp*30,10000*360)
def pick(cut,rows=None,clock='desk'):
    instant(cut)
    need(clock in ('desk','issued','day'),'mode')
    need(cut[:10]<='2028-12-31','study limit')
    records=rates() if rows is None else rows
    found=[]
    for r in records:
        need(r['observation']=='2028-03-31','observation')
        a,b=r['first_day'],r['last_day']
        need(date.fromisoformat(a).isoformat()==a<=b==date.fromisoformat(b).isoformat(),'interval')
        need(instant(r['issued'])<=instant(r['usable']) and r['issued'][:10]==a,'order')
        if clock=='day':
            if a<=cut[:10]<=b:found.append((a,r))
        else:
            stamp=r['usable' if clock=='desk' else 'issued']
            if stamp<=cut:found.append((stamp,r))
    if not found:return None
    k=max(t for t,_ in found)
    selected=[r for t,r in found if t==k]
    need(len(selected)==1 and (clock!='day' or len(found)==1),'multiple candidates')
    row=selected[0]
    return [row['id'],str(price(int(row['bp'])))]
if __name__=='__main__':
    print(json.dumps({d:{c:pick(d,clock=c) for c in ('day','issued','desk')} for d in
        ['2028-04-27T11:30Z','2028-05-29T11:30Z','2028-05-29T13:00Z','2028-05-29T13:07Z']},indent=2))
