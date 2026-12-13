import unittest
from decision import *
from vale import evaluate
class Mandate(unittest.TestCase):
    def test_mixed(self):
        a=latest('one',CALL)
        self.assertEqual([a['chosen'][m][2] for m in MONTHS],[11,13,9])
        self.assertEqual(a['winners'],['B'])
    def test_reversal(self):
        self.assertEqual(run()['strict_reversals'],2)
    def test_referrals(self):
        self.assertEqual(len(paired('one')['explain']),4)
    def test_incomplete(self):
        r=paired('one',research=CALL)
        self.assertIsNone(r['reversal'])
        self.assertEqual(len(r['restated']['missing']),2)
    def test_one_minute(self):
        self.assertIsNone(paired('two',research='2026-05-01T11:59Z')['reversal'])
    def test_no_automatic_closure(self):self.assertFalse(paired('one')['closure'])
    def test_lost(self):self.assertEqual(run()['lost']['comparison'],'hold')
    def test_cuts(self):self.assertRaises(Hold,paired,'one',END,CALL)
    def test_early(self):self.assertEqual(latest('one','2026-04-02T11:59Z')['status'],'hold')
    def test_handover(self):
        d=handover()
        self.assertEqual([v['net_error'] for v in d.values()],[200,0,-100])
        self.assertEqual(d['historical']['refer'],'Treasury')
class GroupControl(unittest.TestCase):
    def setUp(self):self.rows=events()
    def change(self,j,**kw):
        self.rows[j].update(kw)
        self.assertRaises(Hold,group,FINAL,self.rows)
    def test_before(self):self.assertEqual(group('2026-04-03T08:59Z')['preliminary']['missing'],['South'])
    def test_first(self):self.assertEqual(group('2026-04-03T09:00Z')['preliminary']['gap'],-200)
    def test_cert(self):self.assertEqual(group('2026-04-04T09:00Z')['historical']['gap'],-120)
    def test_restatement(self):
        r=group(REVIEW)['current']
        self.assertEqual((r['gap'],r['income_error'],r['cost_error'],r['refer']),(0,-100,-100,True))
    def test_stop(self):
        r=group(self.rows[5]['time'])
        self.assertNotIn('gap',r['current'])
        self.assertEqual(r['historical']['gap'],-120)
    def test_local(self):
        self.assertEqual(group(self.rows[6]['time'])['current']['state'],'hold')
    def test_replace(self):
        self.assertEqual(group(self.rows[7]['time'])['current']['gap'],-20)
    def test_no_replace(self):self.assertEqual(group(FINAL,self.rows[:-1])['current']['missing'],['South'])
    def test_earlier_cut(self):
        self.rows[-1]['owner']='Other'
        self.assertEqual(group(REVIEW,self.rows),group(REVIEW))
    def test_order(self):self.assertEqual(group(FINAL),group(FINAL,self.rows[::-1]))
    def test_retry(self):self.assertEqual(group(FINAL),group(FINAL,self.rows*2))
    def test_changed_retry(self):
        self.assertRaises(Hold,group,FINAL,self.rows+[dict(self.rows[-1],income='2300')])
    def test_issuer(self):self.change(5,owner='South')
    def test_wrong_target(self):self.change(5,parent='SC')
    def test_early_release(self):self.change(7,parent='SX')
    def test_wrong_control(self):self.change(7,control='1590')
    def test_kind(self):self.change(6,kind='urgent')
    def test_collision(self):self.change(6,time=self.rows[5]['time'])
    def test_missing(self):self.assertRaises(Hold,group,FINAL,self.rows[:4]+self.rows[5:])
    def test_undated(self):self.change(6,time='2026-05-06')
    def test_limit(self):self.assertRaises(Hold,group,'2026-05-07T12:01Z')
    def test_cut(self):self.assertRaises(Hold,group,'2026-02-25T11:59Z')
class Oral(unittest.TestCase):
    def test_original(self):self.assertEqual(evaluate()['views']['performance']['gap'],-60)
    def test_change(self):self.assertEqual(evaluate(True)['views']['performance']['gap'],0)
    def test_delay(self):self.assertEqual(evaluate(True,1)['views']['performance']['gap'],-60)
    def test_boundary(self):self.assertTrue(all(evaluate(True,d)['refer'] for d in (0,1)))
    def test_bad(self):self.assertRaises(Hold,evaluate,True,-1)
