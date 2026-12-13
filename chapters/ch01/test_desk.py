import unittest, subprocess, io, contextlib, itertools,sys
from desk import *
from challenge import Register,paired
with contextlib.redirect_stdout(io.StringIO()):
    import contest

class Audit(unittest.TestCase):
    def setUp(self):
        self.db=seed()
        self.addCleanup(self.db.close)
    def test_controls(self):
        for p,expect in [('flash',('P',-1000,-1200,200)),('historical',('C',-1000,-1000,0)),('retrospective',('R',-1100,-1000,-100))]:
            result=review(self.db,p)
            self.assertEqual(tuple(result[k] for k in ('release','income_error','expense_error','net_error')),expect)
            self.assertEqual(result['trace'][4][1],'Treasury')
    def test_early(self):
        with self.assertRaisesRegex(Hold,'no authorised'):
            review(self.db,cut='2026-05-06T09:59Z')
        self.assertEqual(review(self.db,cut='2026-05-06T10:00Z')['release'],'C')
        self.assertEqual(review(self.db,'retrospective','2026-06-09T08:59Z')['release'],'C')
    def test_missing(self):
        self.db.execute("DELETE FROM journal WHERE actual_release='C' AND entry_id='03'")
        with self.assertRaisesRegex(Hold,'population'):
            review(self.db)
        self.assertEqual(self.db.execute('select count(*) from scores').fetchone()[0],0)
    def test_duplicate(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO journal SELECT * FROM journal WHERE actual_release='C'")
    def test_time(self):
        self.db.execute("UPDATE mapping SET known_at='2026-03-30T12:01Z' WHERE account='H'")
        with self.assertRaisesRegex(Hold,'unmapped'): review(self.db)
    def test_expiry(self):
        self.db.execute("UPDATE mapping SET valid_to='2026-04-30' WHERE account='A'")
        with self.assertRaisesRegex(Hold,'unmapped'): review(self.db)
    def test_intersection(self):
        self.db.execute("INSERT INTO mapping VALUES('M1','H','2026-04-02','2026-05-01','2026-03-01T01:00Z','fee')")
        with self.assertRaisesRegex(Hold,'ambiguous'):review(self.db)
    def test_unit(self):
        self.db.execute('update cohorts set unit=1')
        with self.assertRaisesRegex(Hold,'basis'):review(self.db)
    def test_amount(self):
        self.db.execute("UPDATE journal SET amount=amount+1 WHERE account='L'")
        with self.assertRaisesRegex(Hold,'control'):review(self.db)
    def test_lost_receipt(self):
        original=review(self.db)
        self.assertEqual(review(self.db),original)
        self.assertEqual(self.db.execute('SELECT count(*) FROM scores').fetchone()[0],1)
        for s in ['DELETE FROM scores','UPDATE scores SET expense_error=0','INSERT OR REPLACE INTO scores SELECT forecast_id,actual_release,purpose,run_id,0,0,break_owner FROM scores']:
            with self.assertRaises(sqlite3.IntegrityError):self.db.execute(s)
    def test_invariant(self):
        for fi,fe,ai,ae in itertools.product(range(-3,4),repeat=4):
            self.assertEqual(compute_losses(fi,fe,ai,ae)['net_error'],(ai-ae)-(fi-fe))
    def test_signs(self):
        self.assertEqual(compute_losses(10,4,9,-3)['net_error'],6)
        self.assertEqual(compute_losses(10,4,9,4)['net_error'],-1)
        self.db.execute("UPDATE journal SET amount=-3000 WHERE actual_release='C' AND account='D'")
        self.db.execute("UPDATE journal SET amount=200 WHERE actual_release='C' AND account='A'")
        self.db.execute("UPDATE releases SET control=7200 WHERE actual_release='C'")
        self.assertEqual(review(self.db)['expense_error'],-1200)
    def test_boundary(self):
        self.assertEqual(classify_break(compute_losses(0,0,-999,-999))[0],'Finance')
        self.assertEqual(classify_break(compute_losses(0,0,1000,1000))[0],'Treasury')
    def test_separate(self):
        r=Register()
        for key,p,y,d,expected in [('A',42,50,49,(8,1)),('B',67,55,57,(-12,-2))]:
            r.add(key,p,y,d)
            with self.assertRaisesRegex(sqlite3.IntegrityError,'immutable'):r.replace(key)
            self.assertEqual(tuple(x[0] for x in r.db.execute('SELECT error FROM runs WHERE case_id=? ORDER BY kind DESC',(key,))),expected)
            self.assertEqual(r.db.execute('SELECT error FROM performance WHERE case_id=?',(key,)).fetchone()[0],expected[0])
    def test_contest(self):
        for pred,obs in [(contest.forecasts,contest.vintages),({'A':[9,8,5,4],'B':[9,6,3,2]},{'first':[8,8,5,4],'restated':[8,6,4,1]})]:
            for series in obs.values():
                result=paired({k:dict(enumerate(v)) for k,v in pred.items()},dict(enumerate(series)))
                self.assertEqual(result,{k:contest.mae(v,series) for k,v in pred.items()})
    def test_selective_omission(self):
        with self.assertRaisesRegex(ValueError,'unbalanced'):paired({'A':{1:10,2:12},'B':{1:11,2:13,3:10}},{1:10,2:12,3:9})
    def test_starter(self):
        code=(ROOT/'starter.py').read_text()
        bad=code.replace('9, 3','9, 4')
        def run(source):return subprocess.run([sys.executable,'-c',source],capture_output=True,text=True)
        self.assertIn('AssertionError',run(bad).stderr)
        self.assertIn('income -1, expense 0, NII -1',run(bad.replace('(-1, -1, 0)','(-1, 0, -1)')).stdout)

if __name__=='__main__':unittest.main()
