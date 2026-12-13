"""Four dated controller releases, with a separate source for loan movements."""
import csv,json
from vintage import instant
from weir import ROOT,load,bridge
def read(name):
    with (ROOT/'data/weir'/(name+'.csv')).open(newline='') as f:return list(csv.DictReader(f))
def at(cut,mode='latest',records=None,moves=None):
    instant(cut)
    if mode not in ('first','latest','certificate','official'):raise ValueError('policy')
    rows=read('releases') if records is None else records
    rows=sorted([r for r in rows if instant(r['available'])<=instant(cut)],key=lambda r:r['available'])
    if len(rows)>4:raise ValueError('count')
    for i,r in enumerate(rows):
        if (r['version'],r['kind'])!=('W'+str(i+1),('first','revised','certified','restated')[i]):raise ValueError('chain')
        if instant(r['approved'])>instant(r['available']) or (i and r['available']==rows[i-1]['available']):raise ValueError('clock')
    eligible=[r for r in rows if r['kind'] in dict(first=['first'],certificate=['certified'],official=['certified','restated'],latest=['first','revised','certified','restated'])[mode]]
    if not eligible:return dict(state='await',error=None)
    r=eligible[-1]
    refs=[x['version'] for x in rows[:rows.index(r)+1]]
    moves=read('moves') if moves is None else moves
    use=[m for m in moves if m['version'] in refs]
    if sorted((m['version'],m['piece']) for m in use)!=list(zip(refs,['opening','additional','timing','duplicate'])):
        raise ValueError('movement coverage')
    income=sum(int(m['delta']) for m in use)
    got=[income,income-20,income+44,income-32,income-27]
    expected=[int(r[k]) for k in ['income','raw','activity','branch','group']]
    if got!=expected:return dict(state='hold',version=r['version'],owner='branch finance',observed=got,expected=expected,error=None)
    if r['version']=='W3' and bridge(load())['actual']!=got[-1]:raise ValueError('ledger tie')
    return dict(state=r['kind'],version=r['version'],group=got[-1],branch=got[-2],error=got[-1]-72,branch_error=got[-2]-66,
         qualifying=abs(got[-1]-72)>=3,formal=r['kind'] in ('certified','restated'))
if __name__=='__main__':
    print(json.dumps({r['available']:{m:at(r['available'],m) for m in ('latest','first','certificate','official')} for r in read('releases')},indent=2))
