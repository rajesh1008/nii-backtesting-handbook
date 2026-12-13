"""Independent Gill build. Exercise-specific controller packet. GBP thousands."""
from rowan import ROOT,require,stamp,Hold
import csv,json
ORIGIN='2028-05-29T12:00Z'
CHANGE='2028-07-03T13:00Z'
def read():
    with (ROOT/'data/gill/journal.csv').open(newline='') as f:
        stream=csv.reader(f)
        require(next(stream)==['line','account','amount'],'header')
        return list(stream)
def reconcile(rows,review='2028-07-03T12:00Z',current=False,start='2028-06-01',attachment=True):
    require(type(current) is bool and type(attachment) is bool,'mode')
    require(stamp(review)>='2028-07-03T10:00Z','certificate')
    require(stamp(start,10) in ('2028-06-01','2028-07-01'),'monthly rule')
    require(len(rows)==7,'population')
    journal={i:(a,x) for i,a,x in rows}
    require(len(journal)==7 and set(journal)=={'G'+str(i) for i in range(1,8)},'identity')
    keys=sorted(journal)
    require([journal[k][0] for k in keys]==['07','70','07','08','09','07','70'],'account')
    values=[journal[k][1] for k in keys]
    require(values==['30','19','-4','14','-25','5','-5'],'source control')
    w,e,c,u,d,a,b=map(int,values)
    raw=w+e+c+u+d+a+b
    require(a+b==0 and raw==34 and sum(abs(int(x)) for x in values)==102,'delivery')
    if not attachment:return dict(raw=raw,state='hold component proof',indicated=56-25)
    require(16+3==e,'components')
    retained=w+16+c
    require(retained+u==56 and d==-25 and raw-3==retained+u+d,'notices')
    cut=review if current else ORIGIN
    known=cut>=CHANGE and start=='2028-06-01'
    net=retained+u+d
    return dict(raw=raw,full=net,bank_error=net-35,refer=abs(net-35)>=4,
                cut=cut,state='current only' if known else 'product hold',
                assigned=retained+d+(u if known else 0),pending=0 if known else u,
                errors=[retained-50,u-10] if known else None)
if __name__=='__main__':
    t='2028-07-03T14:00Z'
    print(json.dumps([reconcile(read()),reconcile(read(),t),reconcile(read(),t,True),
        reconcile(read(),t,True,attachment=False),reconcile(read(),t,True,'2028-07-01')],indent=2))
