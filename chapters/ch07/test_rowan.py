import unittest,sqlite3
from rowan import *
from bridges import split,allocate,port,bridge
from scale14 import possible,strait,bracken,queue
from investigation2 import compare,contest
import gill

class MapTests(unittest.TestCase):
    def setUp(self):
        self.db=load()
        self.addCleanup(self.db.close)
    def test_first(self):self.assertEqual(report(self.db)['assigned'],50)
    def test_bank(self):self.assertEqual(report(self.db)['bank'],60)
    def test_late(self):self.assertEqual(report(self.db,LATE,'diagnostic')['totals']['Home'],100)
    def test_early(self):self.assertRaises(Hold,report,self.db,'2028-05-03T08:59Z')
    def test_future(self):self.assertRaises(Hold,report,self.db,cut=REVIEW)
    def test_wrong(self):self.assertRaises(Hold,report,self.db,purpose='latest')
    def test_unknown(self):self.assertRaises(Hold,raw,self.db,mode='oops')
    def test_filter(self):
        for m in ('inner','where','rescue'):self.assertEqual([r[0] for r in raw(self.db,mode=m)],['01','03'])
    def test_friendly(self):
        self.db.execute("delete from rule where ref='RB'")
        self.assertEqual(len(raw(self.db,mode='rescue')),3)
    def test_two(self):
        add_claim(self.db,at=REVIEW)
        self.assertEqual(report(self.db,purpose='diagnostic')['lines'][1]['status'],'ambiguous')
    def test_same(self):
        add_claim(self.db,'Home')
        self.assertEqual(report(self.db,purpose='diagnostic')['exceptions'],['02'])
    def test_dup(self):self.assertRaises(sqlite3.IntegrityError,add_claim,self.db,ref='RB')
    def test_time(self):self.assertRaises(Hold,raw,self.db,'2028-04-31T10:00Z')
    def test_scope(self):
        self.db.execute("update rule set entity='X' where ref='RA'")
        self.assertEqual(report(self.db)['assigned'],-40)
    def test_role(self):
        self.db.execute("update rule set product='Home' where ref='RD'")
        self.assertEqual(report(self.db)['lines'][2]['status'],'role')
        self.assertRaises(Hold,compare,self.db)
    def test_missing(self):
        self.db.execute("delete from item where line='02'")
        self.assertRaises(Hold,report,self.db)
    def test_total(self):
        self.db.execute("update item set amount=100-amount where role='income'")
        self.assertRaises(Hold,report,self.db)
    def test_bad_retirement(self):
        self.db.execute("insert into retirement values('RB',?,'W')",(ORIGIN,))
        self.assertRaises(Hold,report,self.db)
    def test_end(self):
        self.db.execute("update rule set stops='2028-04-30'")
        self.assertEqual(report(self.db)['assigned'],0)
    def test_start(self):
        self.db.execute("update rule set starts='2028-04-30'")
        self.assertEqual(report(self.db)['assigned'],50)
    def test_withdraw(self):
        add_claim(self.db,at=REVIEW)
        self.db.execute("insert into retirement values('RB',?,'W')",(REVIEW,))
        self.assertEqual(report(self.db,purpose='diagnostic')['totals']['Flex'],10)
        self.assertEqual(report(self.db,'2028-05-05T11:59Z','diagnostic')['totals']['Home'],100)
        self.assertEqual(report(self.db)['exceptions'],['02'])
    def test_issue(self):
        add_claim(self.db,at=ORIGIN)
        self.assertEqual(report(self.db)['totals']['Flex'],10)
    def test_base(self):self.assertIsNone(compare(self.db)['scores']['P']['complete_distance'])
    def test_alternative(self):self.assertEqual(compare(self.db,purpose='diagnostic')['scores']['Q']['complete_distance'],20)
    def test_cut(self):self.assertRaises(Hold,compare,self.db,cut=LATE)
    def test_range(self):self.assertRaises(Hold,contest,11)
    def test_partition(self):self.assertEqual(set(possible([4,4,2])),{0,2,4,6,8,10})
    def test_unbalanced(self):self.assertRaises(Hold,possible,[4,4])
    def test_asym(self):self.assertEqual(possible([6,3,1],2)[6],(12,12))

class Cases(unittest.TestCase):
    def test_piece(self):self.assertEqual(allocate(split())['Home'],4000)
    def test_shift(self):self.assertEqual(allocate(split(22),22)['Home'],4600)
    def test_wrong(self):self.assertRaises(Hold,allocate,split(22))
    def test_parent(self):self.assertRaises(Hold,allocate,split(),21,9999)
    def test_gap(self):self.assertRaises(Hold,allocate,split()[1:])
    def test_overlap(self):self.assertRaises(Hold,allocate,split()+split())
    def test_reverse(self):self.assertEqual(bridge(port()[::-1]),bridge(port()))
    def test_live(self):self.assertEqual(bridge(port())['views']['live']['actual'],-6)
    def test_k(self):self.assertEqual(bridge(port(),4)['views']['all']['error'],-3)
    def test_amend(self):
        r=port();r[3]['link']='P2'
        self.assertRaises(Hold,bridge,r)
    def test_leg(self):self.assertRaises(Hold,bridge,port()[:6]+port()[7:])
    def test_alias(self):self.assertEqual(strait(1)['expanded'],84)
    def test_platform(self):self.assertEqual(strait(2,True)['expanded'],98)
    def test_true(self):self.assertFalse(strait(3,True)['held'])
    def test_share(self):self.assertEqual(bracken()['error'],-4)
    def test_hold(self):self.assertEqual(bracken(None,None)['range'],[22,54])
    def test_payment(self):self.assertEqual(bracken(None)['state'],'hold rights')
    def test_request(self):self.assertEqual(queue({'B':10},[('B','r'),('B','s')])['gross'],10)
    def test_duplicate(self):self.assertRaises(Hold,queue,{'B':10},[('B','r')]*2)
    def test_sign(self):self.assertEqual(queue({'B':10,'D':-10},[('B','r'),('D','s')])['items'],2)
    def test_gill(self):self.assertTrue(gill.reconcile(gill.read())['refer'])
    def test_gill_new(self):self.assertEqual(gill.reconcile(gill.read(),gill.CHANGE,True)['errors'],[-8,4])
    def test_gill_period(self):self.assertIsNone(gill.reconcile(gill.read(),gill.CHANGE,True,'2028-07-01')['errors'])
    def test_gill_hold(self):self.assertNotIn('full',gill.reconcile(gill.read(),attachment=False))
    def test_gill_dup(self):self.assertRaises(Hold,gill.reconcile,gill.read()[:-1]+gill.read()[:1])
    def test_gill_raw(self):
        r=gill.read();r[1][-1]='16'
        self.assertRaises(Hold,gill.reconcile,r)
