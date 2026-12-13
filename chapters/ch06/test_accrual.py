import unittest
from accrual import read,price,bills,penny,posted,Hold,F
from clocks import earn,carry,tape,view
from transfers import moor,north,jetty,coast

class Schedule(unittest.TestCase):
    def test_base(self):
        self.assertEqual([p['pence'] for p in price(read())],[5040000,180000,5040000])
    def test_order(self):self.assertEqual(price(read()),price(read()[::-1]))
    def test_missing(self):self.assertRaisesRegex(Hold,'matches 0',price,read()[1:])
    def test_bad_target(self):self.assertRaises(Hold,price,read(),end='2028-02-01')
    def test_duplicate(self):self.assertRaises(Hold,price,read()*2)
    def test_wrong_unit(self):
        a=read();a[0]['series']='pounds'
        self.assertRaises(Hold,price,a)
    def test_blank(self):
        a=read();a[3]['value']=''
        self.assertRaises(Hold,price,a)
    def test_calendar(self):
        a=read();a[0]['end']='2028-02-30'
        self.assertRaises(Hold,price,a)
    def test_amt(self):
        a=read();a[1]['value']='-1'
        self.assertRaises(Hold,price,a)
    def test_compensated(self):
        a=read();a[0]['end']='2028-02-16';a[1]['end']='2028-02-29'
        self.assertRaisesRegex(Hold,'matches 2',price,a)
        a[0]['end']='2028-02-15'
        self.assertRaisesRegex(Hold,'matches 0',price,a)
    def test_no_false_hit(self):self.assertNotIn(11743448,bills(29,14,15).values())
    def test_count(self):self.assertRaises(Hold,bills,29,30,0)
    def test_bounds(self):self.assertEqual(min(bills(29,20,18).values()),13680000)
    def test_tie(self):self.assertEqual(penny(F(-1,2)),-1)
    def test_even(self):self.assertEqual(penny(F(3,2),'even'),2)
    def test_no_float(self):self.assertRaises(Hold,penny,.5)
    def test_round(self):self.assertEqual(posted([F(2,5)]*2,'total','even'),1)
    def test_restart(self):
        x=[F(1,2)]*5
        rows=carry(x)
        self.assertEqual(carry(x[3:],*rows[2][:2]),rows[3:])
        self.assertEqual([r[2] for r in rows],[1,0,1,0,1])
    def test_corrupt(self):self.assertRaises(Hold,carry,[1],F(1,2),0)

class Time(unittest.TestCase):
    cut='2028-02-08T11:00Z'
    def test_pre(self):self.assertIsNone(view(tape(),'2028-02-07T09:08Z')['complete'])
    def test_exact(self):self.assertEqual(view(tape(),'2028-02-07T09:12Z')['estimate'],1380000)
    def test_full(self):self.assertEqual(view(tape(),self.cut,True)['complete'],1620000)
    def test_correct(self):self.assertEqual(view(tape(),self.cut)['complete'],1650000)
    def test_tail(self):self.assertEqual(view(tape(),self.cut,True,5,6)['complete'],360000)
    def test_unauthorised(self):
        a=tape();a[1][-1]='2028-02-08T09:09Z'
        self.assertIsNone(view(a,'2028-02-08T09:05Z')['complete'])
    def test_dup(self):
        a=tape();a.append(['F3']+a[0][1:])
        self.assertRaises(Hold,view,a,self.cut)
    def test_prior(self):self.assertRaises(Hold,view,tape()[1:],self.cut)
    def test_swapped(self):self.assertEqual(view(tape()[::-1],self.cut),view(tape(),self.cut))
    def test_bad(self):self.assertRaises(Hold,view,tape(),'2028-02-08')
    def test_order(self):
        a=tape();a[0][-1]='2028-02-07T08:59Z'
        self.assertRaises(Hold,view,a,self.cut)
    def test_contract(self):self.assertEqual([penny(earn(m)) for m in ('simple','block','daily')],[1620000,1620160,1620266])
    def test_negative(self):self.assertLess(earn('block',mon=-100),earn('simple',mon=-100))
    def test_paid(self):self.assertEqual(earn('block')-earn('block',pay=1825000000),270000)

class Change(unittest.TestCase):
    def test_north(self):self.assertEqual(north()['expense'],296000000)
    def test_short(self):self.assertEqual(north(True,True)['gross'],19333333)
    def test_bad(self):self.assertRaises(Hold,north,overlap=200001)
    def test_owner(self):self.assertEqual(coast(7,8)['issues'],[[7,['Coast'],'Hill']])
    def test_gap(self):self.assertEqual(coast(6,8)['issues'],[[7,[],'Hill']])
    def test_matched(self):self.assertEqual(coast(6,7)['gbp_pence'],2772000)
    def test_loan(self):self.assertEqual(moor()['error'],-4300000)
    def test_notice(self):self.assertEqual(moor(5,13,13)['loan'],8000000)
    def test_cash(self):self.assertRaises(Hold,moor,8,10,7)
    def test_sign(self):self.assertRaises(Hold,moor,approved=False)
    def test_no_unit(self):self.assertRaises(Hold,jetty,cleared=True)
    def test_no_terms(self):self.assertRaises(Hold,jetty,unit='bp')
    def test_jetty(self):self.assertEqual(jetty(28,'bp',True),1250000)
    def test_false_friend(self):self.assertEqual(jetty(29,'bp',True),1400000)

class Timing(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from timing import census
        cls.a=census()
    def test_diag(self):self.assertEqual(self.a[10440000],[[x,x] for x in range(1,31)])
    def test_missing(self):self.assertNotIn(10620000,self.a)
    def test_charge(self):
        from timing import compatible
        self.assertEqual(list(compatible(self.a,101,100000)),[10080000])
    def test_endpoint(self):
        from timing import compatible
        self.assertIn(10440000,compatible(self.a,15,720000))
        self.assertNotIn(10440000,compatible(self.a,15,720000,'even'))
    def test_refer(self):
        self.assertEqual((108000-104400,10000*penny(F(108000-104400,10000)),
            10000*(penny(F(108000,10000))-penny(F(104400,10000)))),(3600,0,10000))

class Hearing(unittest.TestCase):
    def test_amendment(self):
        from transfers import sheet
        for event,second in [('03-01',600000),('02-29',800000)]:
            records=sheet('2028-',('02-28','03-02'),
                [('02-28','02-29',7200000000),('02-29','03-02',4800000000)],
                [('02-28',event,450),(event,'03-02',600)],360)
            self.assertEqual(sum(x['pence'] for x in records),900000+second+800000)
    def test_separate_trigger(self):
        plan,certificate,contract=27000,25000,23000
        self.assertEqual(contract-plan,(certificate-plan)+(contract-certificate))
        self.assertGreaterEqual(abs(certificate-plan),2000)
