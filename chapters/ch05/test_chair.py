import unittest
from chair import (history,jobs,trial,bills,select,schedule,discussion,orders,record,run,Hold)
from supplement import reconcile
from february import charge,split
from fractions import Fraction
from assessor.exam1.generate import paper

class Trace(unittest.TestCase):
    cut='2026-05-07T09:00Z'
    def test_before(self):
        for c in ('full','short','lost'):
            self.assertEqual(history(c,'2026-05-07T08:59Z'),{'state':'hold','approved':4000})
    def test_lost(self):self.assertEqual(history('lost',self.cut)['state'],'hold')
    def test_known(self):self.assertEqual(history('full',self.cut)['diagnostic'],4000)
    def test_worse(self):self.assertEqual(history('short',self.cut)['diagnostic'],4200)
    def test_wrong_link(self):
        p=jobs()
        p['receipts']['full']['source']='S28'
        self.assertRaises(Hold,history,'full',self.cut,p)
    def test_uninstalled(self):
        p=jobs()
        p['inventory']['short']='2026-04-01T10:00Z'
        self.assertRaises(Hold,history,'short',self.cut,p)
    def test_submitted(self):
        p=jobs()
        p['receipts']['short']['submitted']=4200
        self.assertRaises(Hold,history,'short',self.cut,p)
    def test_badtime(self):self.assertRaises(Hold,history,'full','yesterday')
    def test_unsigned(self):self.assertRaises(Hold,history,'short','2026-03-30T11:59Z')
    def test_stale_input(self):
        p=jobs()
        p['receipts']['full']['read']=3600
        self.assertRaises(Hold,history,'full',self.cut,p)
    def test_receipt_future(self):
        p=jobs()
        p['receipts']['full']['time']='2026-03-30T12:01Z'
        self.assertRaises(Hold,history,'full',self.cut,p)
    def test_missing_before_cut(self):
        p=jobs()
        del p['receipts']
        self.assertEqual(history('lost','2026-05-06T11:00Z',p)['state'],'hold')

class Pilot(unittest.TestCase):
    base=[('d','charge',3600)]
    def test_control(self):self.assertEqual(select(self.base+[('a','accrual',200)]),3800)
    def test_fee(self):self.assertEqual(select(self.base+[('f','fee',200)]),3600)
    def test_reversal(self):self.assertEqual(select(self.base+[('a','accrual',-200)]),3400)
    def test_repeat(self):self.assertRaises(Hold,select,self.base+[('a','accrual',200)]*2)
    def test_different(self):self.assertEqual(select(self.base+[('a','accrual',200),('b','accrual',200)]),4000)
    def test_unknown(self):self.assertRaises(Hold,select,self.base+[('t','unlisted',200)])
    def test_same(self):self.assertEqual(trial(1,1),[400,400])
    def test_short(self):self.assertEqual(trial(2,1),[800,500])
    def test_excess(self):self.assertEqual(trial(1,2),[400,700])
    def test_prices(self):self.assertRaises(Hold,trial,-1,1)
    def test_partial(self):self.assertRaises(Hold,trial,1,1,bills()[:-1])
    def test_duplicate(self):self.assertRaises(Hold,trial,1,1,bills()*2)
    def test_time(self):
        r=bills()
        r[0]['origin']=r[0]['certificate']
        self.assertRaises(Hold,trial,1,1,r)
    def test_early(self):self.assertEqual(schedule(-120,1)['cost'],4000)
    def test_boundary(self):self.assertEqual(schedule(-120,0)['cost'],3700)
    def test_missing(self):self.assertEqual(schedule(1,2),dict(state='missing'))
    def test_ambiguous(self):self.assertEqual(schedule(0,0)['state'],'conflict')
    def test_identity(self):self.assertEqual(schedule(-120,0,200)['source'],'J2')

class Authority(unittest.TestCase):
    def test_clock(self):self.assertEqual([discussion(t) for t in [599,600,674,675]],[False,True,True,False])
    def test_cap(self):self.assertFalse(discussion(720,750))
    def test_use(self):self.assertFalse(discussion(610,purpose='transaction'))
    def test_docs(self):
        for key in ['director','limitation','withdrawal','supported']:
            self.assertFalse(discussion(610,**{key:False}))
    def test_version(self):self.assertFalse(discussion(650,current='K8'))
    def test_remove(self):self.assertFalse(discussion(635,supported=False))
    def test_new(self):self.assertEqual(sum(discussion(t,current='K8',reviewed='K8') for t in range(665,720)),10)
    def test_orders(self):self.assertEqual(len(orders()),24)
    def test_late(self):self.assertEqual(min(max(x.values()) for x in orders()),65)
    def test_better(self):self.assertEqual(sum(max(x.values())<=60 for x in orders(30)),2)
    def test_trail(self):self.assertEqual([r[4] for r in run()['case']['trail']],['isolated','accepted','accepted','stale','refused','accepted','accepted'])
    def test_conflict(self):
        for person in 'MFK':
            self.assertEqual(record([(1,person,'recommend',1),(2,'K','vote',1)])['state'],'open')
    def test_stale(self):self.assertEqual(record([(1,'I','recommend',1),(2,'F','replace',2),(3,'K','vote',1)])['state'],'open')
    def test_jump(self):self.assertEqual(record([(1,'F','replace',3)])['bundle'],1)
    def test_dispute(self):
        e=[(1,'I','recommend',1),(2,'I','object',1),(3,'F','replace',2),(4,'I','recommend',2)]
        self.assertTrue(record(e)['dissent'])
        e.extend([(5,'I','resolve',2),(6,'K','vote',2)])
        self.assertEqual(record(e)['state'],'open')
        self.assertEqual(record(e+[(7,'I','recommend',2),(8,'K','vote',2)])['state'],'closed')
    def test_repeated(self):self.assertRaises(Hold,record,[(1,'I','recommend',1),(1,'K','vote',1)])
    def test_final(self):self.assertEqual(record([(1,'I','recommend',1),(2,'K','vote',1),(3,'F','replace',2)])['trail'][-1][4],'terminal')

class Supplement(unittest.TestCase):
    m=[('M',200)]
    def test_complete(self):self.assertEqual(reconcile(self.m,self.m)['cost'],3000)
    def test_restart(self):
        self.assertEqual(reconcile(self.m,None)['state'],'hold')
        self.assertEqual(reconcile(self.m,self.m)['count'],1)
    def test_empty(self):self.assertEqual(reconcile([],[])['cost'],2800)
    def test_missing(self):self.assertEqual(reconcile(None,[])['state'],'hold')
    def test_hidden(self):self.assertEqual(reconcile(self.m+[('R',-200)],[])['state'],'hold')
    def test_dupe(self):self.assertEqual(reconcile(self.m,self.m*2)['state'],'hold')
    def test_swapped(self):self.assertEqual(reconcile(self.m,[('N',200)])['state'],'hold')

class Calendar(unittest.TestCase):
    first='2028-02-01'
    end='2028-03-01'
    def test_daily(self):self.assertEqual(charge('2028-02-29',self.end,365),360000)
    def test_leap(self):self.assertEqual(charge(self.first,self.end,365),10440000)
    def test_nonleap(self):self.assertEqual(charge('2027-02-01','2027-03-01',365),10080000)
    def test_other(self):self.assertEqual(charge(self.first,self.end,360),10585000)
    def test_same(self):self.assertEqual(charge(self.first,self.first,365),0)
    def test_bad(self):self.assertRaises(Hold,charge,'2027-02-29',self.end,365)
    def test_reversed(self):self.assertRaises(Hold,charge,self.end,self.first,365)
    def test_basis(self):self.assertRaises(Hold,charge,self.first,self.end,366)
    def test_odd(self):self.assertEqual(charge(self.first,self.end,365,1,1),Fraction(29,3650000))
    def test_mid(self):self.assertEqual(split('2028-02-15'),(5040000,2700000))
    def test_changed(self):self.assertEqual(sum(split('2028-02-16')),7920000)
    def test_large(self):self.assertRaises(Hold,split,self.first,3650000001)
    def test_outside(self):self.assertRaises(Hold,split,'2028-03-02')
    def test_retest(self):self.assertRaises(ValueError,paper,0)
