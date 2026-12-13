import unittest
from desk import Hold,seed
from intake import inspect_copy,run

class Intake(unittest.TestCase):
    def setUp(self):
        db=seed()
        self.rows=[tuple(row) for row in db.execute("select entry_id,amount from journal where actual_release='C'")]
        db.close()
        self.use=['03','04']
    def test_schedule(self):
        self.assertEqual({k:v['issues'] for k,v in run().items()},
                         {'Oak':['release'],'Pine':['delivery'],'Elm':['selection'],'Ash':['delivery'],'Yew':[]})
    def test_same_headline(self):
        r=run()
        self.assertEqual([r[n]['shown'] for n in ('Oak','Pine','Elm')],[2800]*3)
        self.assertEqual(r['Ash']['changes'],self.use)
        self.assertFalse(any(v['closure'] for v in r.values()))
    def test_display(self):self.assertEqual(inspect_copy('C',self.rows,self.use,2800)['issues'],['display'])
    def test_shuffle(self):self.assertEqual(inspect_copy('C',self.rows[::-1],self.use,3000)['issues'],[])
    def test_late(self):self.assertRaises(Hold,inspect_copy,'C',self.rows,self.use,3000,'2026-05-06T09:59Z')
    def test_recovery(self):
        self.assertRaises(Hold,inspect_copy,'C',[r for r in self.rows if r[0]!='04'],self.use,3000)
        self.assertEqual(inspect_copy('C',self.rows,self.use,3000,'2026-05-06T10:00Z')['issues'],[])
    def test_repeated(self):self.assertRaises(Hold,inspect_copy,'C',self.rows*2,self.use,3000)
    def test_repeat_use(self):self.assertRaises(Hold,inspect_copy,'C',self.rows,self.use*2,3000)
    def test_unknown(self):self.assertRaises(Hold,inspect_copy,'R',self.rows,self.use,3000)
    def test_deletion(self):
        for k,a in self.rows:
            rows=[r for r in self.rows if r[0]!=k]
            selected=[z for z in self.use if z!=k]
            hit=inspect_copy('C',rows,selected,3000)
            self.assertEqual(hit['changes'],[k])
            self.assertIn('delivery',hit['issues'])
    def test_all_selections(self):
        from itertools import product
        for inc in product((0,1),repeat=len(self.rows)):
            used=[k for (k,_),flag in zip(self.rows,inc) if flag]
            result=inspect_copy('C',self.rows,used,3000)
            self.assertEqual('selection' not in result['issues'],sorted(used)==self.use)
            self.assertEqual('display' not in result['issues'],sum(v for k,v in self.rows if k in used)==-3000)
