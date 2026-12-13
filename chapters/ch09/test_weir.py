import unittest
from fractions import Fraction as F
from weir import bridge,cases,charge,allocation,check_matches,naive,load
from weir_time import at,read
from marlow import combine
from boundary import skerry,cards
from tern import records,assess

class Delivery(unittest.TestCase):
    def setUp(self):
        self.r=cases()
    def test_group(self):
        a=bridge(load())
        self.assertEqual((a['received'],a['actual'],a['error'],a['refer']),([5,76,140],69,-3,True))
        self.assertEqual(a['buckets'],dict(excluded=7,included=69,internal=0))
    def test_branch(self):
        a=bridge(load(),'branch')
        self.assertEqual((a['actual'],a['error'],a['refer'],a['buckets']['outside']),(64,-2,False,5))
    def test_missing_credit(self):
        a=bridge(self.r['missing'])
        self.assertEqual(a['received'],[4,71,135])
        self.assertIn(['B','missing','treasury control'],a['issues'])
        self.assertEqual(naive(self.r['missing']),69)
        self.assertIsNone(a['error'])
    def test_empty(self):
        a=bridge([])
        self.assertEqual(len(a['lines']),5)
        self.assertEqual(a['gaps'],[5,76,140])
        self.assertIsNone(a['actual'])
    def test_both(self):
        a=bridge(self.r['both'])
        self.assertEqual(a['gaps'],[2,0,10])
        self.assertEqual(a['state'],'hold')
    def test_swap(self):
        a=bridge(self.r['swap'])
        self.assertEqual(a['gaps'],[0]*3)
        self.assertIn(['B','identity','treasury control'],a['issues'])
    def test_compensate(self):
        a=bridge(self.r['compensate'])
        self.assertEqual(a['gaps'],[0]*3)
        self.assertEqual(len(a['issues']),2)
    def test_unknown(self):
        a=bridge(load()+[('U','Branch','Buyer','misc','-',0)])
        self.assertIn(['U','unexpected','reporting operations'],a['issues'])
    def test_duplicate(self):
        a=bridge(self.r['duplicate'])
        self.assertEqual(a['buckets']['duplicate'],-10)
        self.assertEqual(a['received'],[6,71,145])
    def test_bad_basis(self):
        with self.assertRaises(ValueError):bridge(load(),'external')
    def test_units(self):
        for n in (True,3.0,None,'3'):
            with self.assertRaises(ValueError):bridge([(*load()[0][:-1],n)])
    def test_payer(self):
        a=load()
        a[3]=('B','Treasury','Ferry','allocation','K5',5)
        self.assertIsNone(bridge(a,'branch')['error'])
    def test_terms(self):
        self.assertEqual([charge(),charge(bp=720),charge(days=24),charge(days=1),charge(days=0)],[5000,6000,4000,F(500,3),0])
    def test_reject(self):
        for n in (31,-1,True,1.5):
            with self.assertRaises(ValueError):charge(days=n)
    def test_offices(self):
        self.assertEqual([i for i in range(10) if max(map(abs,allocation(i)['errors']))<3],[4,5])
    def test_claims(self):
        a,b=('Oct','Mill',5),('Oct','Ferry',5)
        self.assertEqual(check_matches([a,b],[a,a]),dict(missing=[b],extra=[a]))

class Cut(unittest.TestCase):
    def setUp(self):
        self.r=read('releases')
        self.end=self.r[-1]['available']
    def test_early(self):
        self.assertIsNone(at('2028-10-02T09:14Z')['error'])
    def test_releases(self):
        self.assertEqual([at(x['available'])['error'] for x in self.r],[-5,-2,-3,-4])
    def test_policy(self):
        self.assertEqual([at(self.end,m)['group'] for m in ('first','certificate','latest','official')],[67,69,68,68])
    def test_approval(self):
        self.assertEqual(at(self.r[2]['approved'],'official')['state'],'await')
    def test_loss(self):
        with self.assertRaises(ValueError):at(self.end,records=self.r[1:])
    def test_movement(self):
        with self.assertRaises(ValueError):at(self.end,moves=read('moves')[:3])
    def test_wrong_amount(self):
        self.r[3]['raw']='80'
        self.assertEqual(at(self.end,records=self.r)['state'],'hold')
    def test_bad_clock(self):
        self.r[0]['approved']=self.end
        with self.assertRaises(ValueError):at(self.end,records=self.r)
    def test_first(self):
        self.assertFalse(at(self.end,'first')['formal'])
        self.assertTrue(at(self.end,'first')['qualifying'])

class OtherBanks(unittest.TestCase):
    def test_marlow(self):
        r=combine()
        self.assertEqual((r['combined'],r['internal_fix'],r['external'],r['plan'],r['error']),(73,F(-2,5),F(363,5),F(358,5),1))
    def test_population(self):
        self.assertEqual(combine()['fixed'],-6)
        self.assertEqual(combine(associated=3)['fixed'],F(-18,5))
    def test_equal(self):
        self.assertEqual(combine(pence=78)['internal_fix'],0)
    def test_difference(self):
        self.assertIsNone(combine(east=9)['error'])
    def test_pence(self):
        for i in (0,0.82,True):
            with self.assertRaises(ValueError):combine(pence=i)
    def test_split(self):
        a,b=cards('ST','O'),cards('SS','O')
        self.assertTrue(a['ok'])
        self.assertEqual(a['sep'],b['sep'])
        self.assertEqual(b['missing'],[('Sep','T')])
        self.assertEqual(b['extra'],[('Sep','S')])
    def test_october(self):
        self.assertEqual(cards('SSTO','O')['oct'],83000)
        self.assertEqual(cards('SSTO','')['sep'],97000)
    def test_skerry(self):
        r=skerry()
        self.assertEqual((r['implied'],r['net'],r['error'],r['refer']),(11800,7500,-500,True))
    def test_advice(self):
        a=skerry(writeoff=800)
        self.assertEqual((a['owners'],a['error'],a['advice_gap']),(['accrual control'],None,-800))
    def test_transfer(self):
        self.assertEqual(skerry(rolled=900,advice=12700)['error'],400)
        self.assertEqual(skerry(writeoff=800,advice=12600)['error'],300)
    def test_cash(self):
        self.assertEqual(skerry(cash=103001)['owners'],['servicer'])
        self.assertIsNone(skerry(cash=103001)['net'])
    def test_payment_delay(self):
        self.assertEqual(skerry(cash=90600,paid=0,end=14200)['net'],7500)
    def test_equal_stock(self):
        for n in (0,2400):
            self.assertEqual(skerry(start=n,end=n,advice=12400)['net'],8100)

class Bureau(unittest.TestCase):
    def setUp(self):
        self.r=records()
    def test_harbour(self):
        a=assess(self.r)
        self.assertEqual((a['amount'],a['refer'],a['error']),(34,True,-2))
    def test_channel(self):
        a=assess(reversed(self.r),'Channel')
        self.assertEqual((a['amount'],a['refer'],a['error']),(32,False,0))
    def test_first(self):
        a=assess(self.r[:5]+self.r[6:],at='2028-10-02T10:00Z')
        self.assertEqual((a['state'],a['error'],a['refer']),('preliminary',0,None))
    def test_before(self):
        self.assertEqual(assess(self.r,at='2028-10-02T09:59Z')['state'],'pending')
        self.assertEqual(assess(self.r,'Channel','2028-10-04T10:59Z')['state'],'pending')
    def test_missing(self):
        for scope in ('Channel','Harbour'):
            a=assess(self.r[:6]+self.r[7:],scope)
            self.assertEqual((a['state'],a['raw'],a['gross'],a['error']),('hold',35,79,None))
    def test_odd_ref(self):
        self.r[6]=(*self.r[6][:4],'Y',6)
        a=assess(self.r)
        self.assertEqual((a['raw'],a['gross'],a['exceptions']),(41,85,[('07','unresolved')]))
        self.assertIsNone(a['error'])
    def test_extra(self):
        self.assertEqual(assess(self.r+self.r[:1])['state'],'hold')
    def test_amount(self):
        self.r[-1]=(*self.r[-1][:-1],3.0)
        with self.assertRaises(ValueError):assess(self.r)
