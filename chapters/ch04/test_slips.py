from desk import Hold
import unittest
from slips import *
class Slips(unittest.TestCase):
    def test_gross(self):self.assertEqual(variance(9000,3000)['errors'],[-1000,-1000])
    def test_net(self):self.assertEqual(variance(9000,3000)['gap'],0)
    def test_turn(self):self.assertEqual(variance(9000,-3000,'contribution'),variance(9000,3000))
    def test_wrong_cost(self):self.assertRaises(Hold,variance,9000,-3000)
    def test_double(self):self.assertRaises(Hold,variance,9000,3000,'contribution')
    def test_type(self):self.assertRaises(Hold,variance,9000,True)
    def test_model(self):self.assertRaises(Hold,variance,9000,3000,'magnitude',(9000,3000))
    def test_no_cause(self):self.assertFalse(variance(10000,4000)['perfect_cancellation'])
    def test_nontrivial(self):self.assertTrue(variance(11000,5000)['perfect_cancellation'])
    def test_one(self):self.assertEqual(variance(9000,4000)['gap'],-1000)
    def test_two(self):self.assertEqual(variance(10000,3000)['gap'],1000)
    def test_reinforce(self):self.assertEqual(variance(9000,5000)['gap'],-2000)
    def test_distance(self):
        for r in grid():
            self.assertLessEqual(r['largest']**2,r['squared'])
            self.assertLessEqual(r['squared'],r['total']**2)
            self.assertLessEqual(r['total'],2*r['largest'])
            self.assertLessEqual(abs(r['gap']),r['total'])
    def test_edge(self):self.assertFalse(variance(10999,4999)['refer'])
    def test_zeroes(self):self.assertEqual(sum(r['gap']==0 for r in grid()),9)
    def test_missed(self):self.assertEqual(sum(r['refer'] and abs(r['gap'])<1000 for r in grid()),18)
    def test_extra(self):self.assertEqual(sum(not r['refer'] and abs(r['gap'])>=1000 for r in grid()),2)
    def test_total(self):self.assertEqual(sum(r['refer'] for r in grid()),72)
    def test_overlap(self):self.assertEqual(sum(r['refer'] and r['gap']==0 for r in grid()),6)
    def test_impossible(self):self.assertEqual(bounds(400,[-100,100],[-100,100])['count'],0)
    def test_unique(self):self.assertEqual(bounds(400,[-200,200],[-200,200])['income'],[200,200])
    def test_bound(self):self.assertEqual(bounds(400,[-1500,1500],[-1500,1500])['count'],2601)
    def test_tight(self):self.assertEqual(bounds(400,[-1000,500],[-700,900])['count'],801)
    def test_inverted(self):self.assertRaises(Hold,bounds,0,[0,-1],[1,2])
    def test_mixed(self):
        r=handover()['historical']
        self.assertRaises(Hold,certified,dict(r,earned=8900))
    def test_source(self):self.assertEqual(run()['official']['largest'],1000)
