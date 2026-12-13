from origin_file import *
import unittest,shutil,tempfile,subprocess,sys
from pathlib import Path
class OriginFile(unittest.TestCase):
    def setUp(self):
        self.a=[rows('positions.csv'),rows('marks.csv'),read('plans'),read('servicing'),read('replay')]
    def test_isolation(self):
        expected=report()['sha256']
        with tempfile.TemporaryDirectory() as tmp:
            for name in ['origin_file.py','origin.py','desk.py','proof.py','compare_months.py','zero_twice.py','close_bridge.py','population_check.py','handover.py']+['data/'+s for s in SOURCES]:
                f=Path(tmp)/name
                f.parent.mkdir(exist_ok=True,parents=True)
                shutil.copyfile(ROOT/name,f)
            actual=json.loads(subprocess.check_output([sys.executable,'-I','-c',"import sys,runpy;sys.path.insert(0,'.');runpy.run_path('origin_file.py',run_name='__main__')"],cwd=tmp))
            self.assertEqual(expected,actual['sha256'])
            self.assertIsNone(actual['investigation']['human_decision'])
    def test_later(self):
        x=reconstruct(*self.a)
        self.a[1][2]['bp']='400'
        self.a[2][2]['principal']='0'
        self.a[3][7]['principal']='1'
        self.assertEqual(reconstruct(*self.a)['sha256'],x['sha256'])
    def test_contrary(self):
        self.a[1][2].update(released='2026-03-30T11:44Z',received=CUT)
        with self.assertRaisesRegex(Hold,'consumer mismatch'):reconstruct(*self.a)
    def test_reorder(self):
        self.assertEqual(reconstruct(*self.a)['sha256'],reconstruct(*(r[::-1] for r in self.a))['sha256'])
    def test_refused(self):
        self.a[4]=read('candidate')
        with self.assertRaisesRegex(Hold,'coverage'):reconstruct(*self.a)
    def test_same_value_different_issue(self):
        self.a[1][1]['version']='another'
        with self.assertRaisesRegex(Hold,'consumer mismatch'):reconstruct(*self.a)
    def test_changed_evidence(self):
        first=reconstruct(*self.a)
        self.a[1][1]['received']='2026-03-30T11:42Z'
        second=reconstruct(*self.a)
        self.assertEqual(first['core']['receipt'],second['core']['receipt'])
        self.assertNotEqual(first['sha256'],second['sha256'])
