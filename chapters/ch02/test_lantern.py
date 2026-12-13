from lantern import *
import unittest
class Lantern(unittest.TestCase):
    def setUp(self):
        self.r=read()
        self.doc=json.loads((P/'sealed.json').read_text())
    def test_hand(self):
        x=assess(self.r)
        self.assertEqual((x['income_gap'],x['cost_gap'],x['historical_error'],x['engine_gap']),(30,-30,60,10))
        self.assertEqual(x['process'],'supported')
    def test_boundary(self):
        for t in ('11:29','11:30','11:31'):
            self.r[2]['received']=t
            x=assess(self.r)
            self.assertEqual(x['historical_error'],60)
            self.assertEqual(x['process']=='supported',t=='11:31')
    def test_pair(self):
        x=report()
        self.assertFalse(x['changed']['replacement_allowed'])
        self.assertEqual(x['diagnostic_gap'],0)
        self.assertEqual(x['diagnostic']['income'],1410)
    def test_reject(self):
        with self.assertRaises(Hold):compute(self.r,[('P',120000)]*2)
    def test_no_mark(self):
        with self.assertRaises(Hold):compute(self.r[:1]+self.r[2:])
    def test_tie(self):
        with self.assertRaises(Hold):compute(self.r+[dict(self.r[1],id='new')])
    def test_wrong_day(self):
        self.r[1]['period']='2026-06-28'
        with self.assertRaises(Hold):compute(self.r)
    def test_plan_delay(self):
        self.r[5]['released']='11:31'
        self.assertEqual(assess(self.r)['expected']['adjusted'],650)
        self.assertEqual(assess(self.r)['process'],'independent challenge')
    def test_signed_control(self):
        self.doc['signed']['supplements']=['S','S']
        with self.assertRaises(Hold):assess(self.r,self.doc)
    def test_first_close(self):
        self.doc['actual']['id']='new'
        with self.assertRaises(Hold):assess(self.r,self.doc)
    def test_referral(self):
        for gap in (-51,-50,-49,0,49,50,51):
            self.doc['actual']['income']=1320+gap
            self.assertEqual(bool(assess(self.r,self.doc)['referral']),abs(gap)>=50)
    def test_changed_id(self):
        self.r[1]['id']='mirror'
        self.assertEqual(assess(self.r)['process'],'independent challenge')
    def test_wrong_time(self):
        self.doc['signed']['applied']='11:41'
        with self.assertRaises(Hold):assess(self.r,self.doc)
    def test_sensitivity(self):
        early=compute(self.r)
        late=compute(self.r[::-1],mark_cut='11:40')
        self.assertEqual((early['engine'],early['adjusted'],late['engine'],late['adjusted']),(750,700,810,760))
        self.assertEqual(early['cost'],late['cost'])
    def test_delay_grid(self):
        for signed in range(25,36):
            for arrival in range(25,36):
                self.r[2].update(released=f'11:{signed}',received=f'11:{arrival}')
                x=assess(self.r)
                self.assertEqual(x['expected']['adjusted'],760 if signed<=30 and arrival<=30 else 700)
                self.assertEqual(x['historical_error'],60)
