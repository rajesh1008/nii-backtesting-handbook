import unittest, tempfile, shutil, csv, itertools
from fractions import Fraction
import zero_twice as case
from desk import seed,review,Hold

class TwoMonths(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=shutil.copytree(case.DATA,case.Path(tmp.name)/'may')
    def change(self,file,old,new):
        p=self.root/file
        s=p.read_text()
        self.assertIn(old,s)
        p.write_text(s.replace(old,new))
    def test_both_bank_errors_zero(self):
        db=seed()
        self.addCleanup(db.close)
        april=review(db)
        may=case.report()
        self.assertEqual((april['net_error'],may['reported']['F02']['bank_error']),(0,0))
        self.assertEqual((april['trace'][4][1],may['P1']),('Treasury','Finance'))
        self.assertEqual(may['S1_referrals'],['East','West'])
    def test_original_facility_oracle(self):
        # Reconstruct by borrower membership. Never use the shift algorithm or its desk field.
        with (self.root/'detail.csv').open() as f:
            posting={r['facility']:int(r['interest']) for r in csv.DictReader(f)}
        east=sum(posting[k] for k in ('V10','V11','V17'))-2000
        west=sum(posting[k] for k in ('V21','V22'))-1500
        self.assertEqual((east,west),(3700,2300))
        self.assertEqual(case.report()['supplement']['original_desk_NII'],{'East':east,'West':west})
    def test_two_rankings(self):
        r=case.report()
        for comparison,means in [(r['reported'],('1500','700')),(r['supplement']['scores'],('300','500'))]:
            self.assertEqual(tuple(comparison[m]['mean_absolute_desk_error'] for m in ('F02','G02')),means)
            self.assertEqual([comparison[m]['bank_error'] for m in ('F02','G02')],[0,200])
            self.assertEqual(comparison['F02']['desk_count'],2)
    def test_time_gate_and_missing_supplement(self):
        with self.assertRaises(Hold):case.report('2026-06-04T09:59Z')
        self.assertEqual(case.report('2026-06-04T11:00Z')['supplement']['state'],'diagnostic only')
        (self.root/'detail.csv').unlink()
        self.assertEqual(case.report('2026-06-04T10:59Z',self.root)['supplement']['state'],'unavailable')
        r=case.report(root=self.root)
        self.assertEqual(r['supplement']['state'],'hold')
        self.assertEqual(r['S1_referrals'],['East','West'])
    def test_retest(self):
        self.change('detail.csv','V17,West,1200','V17,West,1500')
        self.change('detail.csv','V21,West,1900','V21,West,1600')
        r=case.report(root=self.root)
        self.assertEqual(r['supplement']['scores']['F02']['mean_absolute_desk_error'],'0')
        self.assertEqual(r['S1_referrals'],['East','West'])
    def test_delayed_copy(self):
        self.change('transfer.csv','11:00Z','11:15Z')
        self.assertEqual(case.report(root=self.root)['supplement']['state'],'hold')
    def test_break_control(self):
        self.change('detail.csv','V17,West,1200','V17,West,1500')
        self.assertEqual(case.report(root=self.root)['supplement']['reason'],'loan tie-out')
    def test_repeated_desk(self):
        self.change('legs.csv','CM,West','CM,East')
        with self.assertRaises(Hold):case.report(root=self.root)
    def test_abs_after_summing(self):
        for x,y in itertools.product(range(-15,16),repeat=2):
            r=case.score(dict(East=0,West=0),dict(East=x,West=y))
            self.assertEqual(Fraction(r['mean_absolute_desk_error'])*2-abs(x+y),
                             2*min(abs(x),abs(y)) if x*y<0 else 0)
    def test_gap_under_limit(self):
        self.change('legs.csv','CM,East,4500','CM,East,4501')
        self.change('legs.csv','CM,West,5000','CM,West,4999')
        self.assertEqual(case.report(case.EARLY,self.root)['S1_referrals'],[])
    def test_cannot_drop_a_desk(self):
        with self.assertRaises(Hold):case.score({'East':1},{'East':1})

if __name__=='__main__':unittest.main()
