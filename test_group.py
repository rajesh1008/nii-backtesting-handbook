from group_run import *
import unittest
from itertools import permutations

class Calendar(unittest.TestCase):
    def setUp(self):
        self.r=logs()
    def test_dates(self):
        z=collect(self.r)
        self.assertEqual(z['base']['issues'],['A28','B25'])
        self.assertEqual((z['base']['income'],z['base']['cost'],z['net']),(7000,3000,4000))
    def test_boundary(self):
        for n in ['28T13:59','28T14:00','28T14:01']:
            self.r[1]['received']=n
            self.assertEqual(collect(self.r)['covered'],1 if n.endswith(':01') else 2)
    def test_zero_and_absence(self):
        for v in ['0','']:
            self.r[1].update(income=v,cost=v)
            self.assertEqual(collect(self.r).get('net'),1600 if v else None)
    def test_change(self):
        for cut,v in [('13:59',3900),('14:00',3900),('14:01',4000)]:
            self.assertEqual(collect(self.r,holiday=cut)['net'],v)
    def test_no_imputation(self):
        for t in ('15:00','15:03','15:05'):
            z=collect(self.r,t)
            self.assertIsNone(z['base'])
            self.assertEqual(z['blocked'],['Birch'])
        self.assertEqual(collect(self.r,'15:06')['net'],4300)
    def test_malformed_calendar(self):
        cal=read('calendar')
        del cal[1]['27']
        with self.assertRaises(Hold):collect(self.r,calendar=cal)
    def test_incomplete(self):
        self.assertEqual(collect([])['blocked'],list(ENTITIES))
    def test_ambiguous(self):
        self.assertIsNone(collect(self.r+[dict(self.r[1],issue='A28bis')])['base'])
    def test_repeated_issue(self):
        with self.assertRaises(Hold):collect(self.r+self.r[:1])
    def test_bad(self):
        for k,v in [('signer','Birch controller'),('signed','28T10:59'),('signed','28T14:01'),
                    ('unit','EUR000'),('target','2026-09'),('expense','-1')]:
            k='cost' if k=='expense' else k
            self.assertIsNone(collect([dict(self.r[1],**{k:v}),self.r[2]])['base'])
    def test_order(self):
        for seq in permutations(self.r):
            self.assertEqual(collect(seq)['base'],packet()['base'])
    def test_preclose(self):
        self.assertEqual(collect(self.r,'10:59')['net'],3900)
        self.assertEqual(collect(self.r,'11:00')['status'],'hold')

class Override(unittest.TestCase):
    def setUp(self):
        self.d=packet()
        self.b=collect(logs())['base']
        self.e=self.d['event']
    def seal(self):
        return adjust(self.b,self.d,[self.e])
    def test_pair(self):
        self.assertEqual(score(self.seal(),self.d['actual'])['signed_gap'],80)
        self.assertEqual(self.seal()['signed_net'],3820)
    def test_retry(self):
        self.assertEqual(adjust(self.b,self.d,[self.e]*3)['retries'],2)
    def test_two(self):
        for change in [dict(delta=182),dict(id='O8')]:
            with self.assertRaises(Hold):adjust(self.b,self.d,[self.e,dict(self.e,**change)])
    def test_deadline(self):
        self.e['authorised']='14:08'
        self.assertEqual(self.seal()['signed_net'],3820)
        self.e['authorised']='14:09'
        with self.assertRaises(Hold):self.seal()
    def test_wrong_basis(self):
        for k,v in [('field','income'),('delta',-180),('delta',200),('delta',201),('delta',180.0),
                ('authoriser','Treasurer Lin'),('proposer','Controller Dev'),('received','14:01'),
                ('applied','14:11'),('evidence','T5'),('proposed','14:07')]:
            self.d=packet()
            self.e=self.d['event']
            self.e[k]=v
            with self.assertRaises(Hold):self.seal()
    def test_other_run(self):
        with self.assertRaises(Hold):adjust(collect(logs(),'15:06')['base'],self.d,[self.e])
    def test_equal_net(self):
        self.d['signature'].update(cost=3000,income=6820)
        with self.assertRaises(Hold):self.seal()
    def test_missing(self):
        with self.assertRaises(Hold):adjust(self.b,self.d,[])
    def test_no_change(self):
        self.seal()
        self.assertEqual(self.d,packet())
    def test_improvement_region(self):
        for actual in (3900,3940,4000,4020):
            for charge in range(401):
                self.assertEqual(abs(actual-(4000-charge))<abs(actual-4000),0<charge<2*(4000-actual))
