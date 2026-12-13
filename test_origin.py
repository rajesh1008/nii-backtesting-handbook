import unittest
from origin import *

class OriginTests(unittest.TestCase):
    def setUp(self):
        self.p=rows('positions.csv')
        self.m=rows('marks.csv')
        self.n=rows('notices.csv')[1]
    def test_two_histories(self):
        a,b=report()['quay']
        self.assertEqual([a['error'],b['error']],[-500,-500])
        self.assertFalse(a['approval_conflict'])
        self.assertTrue(b['approval_conflict'])
        self.assertFalse(b['eligible'])
    def test_store_boundary(self):
        for k in (49,50,51):
            n=dict(self.n,received=AUG+'11:47Z',validated=AUG+'11:48Z',stored=AUG+f'11:{k}Z')
            self.assertEqual(notice(n)['absent_despite_eligibility'],k<=50)
    def test_stop_boundary(self):
        for k in (57,58,59):
            for d in (399,400,401):
                n=dict(self.n,validated=AUG+f'11:{k}Z',reduction=str(d))
                self.assertEqual(notice(n)['stop_required'],k<=58 and d>=400)
    def test_disorder(self):
        with self.assertRaises(Hold):notice(dict(self.n,validated=AUG+'11:54Z'))
    def test_corrected(self):
        with self.assertRaisesRegex(Hold,'input mismatch'):quay(self.n,(BASE/'corrected.csv').read_bytes())
    def test_reorder(self):
        old=(BASE/'frozen.csv').read_bytes().splitlines(keepends=True)
        with self.assertRaises(Hold):quay(self.n,b''.join([old[0],*old[:0:-1]]))
    def test_reproduce(self):
        t=historical(self.p,self.m)['totals']
        self.assertEqual(t,dict(loan=9000,planned=600,hedge=400,income=10000,expense=4000,net=6000))
    def test_missing_plan(self):
        with self.assertRaisesRegex(Hold,'coverage'):snapshot(self.p[:1]+self.p[2:],self.m)
    def test_plan_cut(self):
        for k in (44,45,46):
            self.p[1]['approved']=DAY+f'T11:{k}Z'
            if k<=45:self.assertEqual(snapshot(self.p,self.m)['plan'][0],120000)
            else:
                with self.assertRaisesRegex(Hold,'unavailable'):snapshot(self.p,self.m)
    def test_plan_kind(self):
        self.p[1]['kind']='booked'
        with self.assertRaisesRegex(Hold,'classification'):snapshot(self.p,self.m)
    def test_blank(self):
        self.p[1]['balance']=''
        with self.assertRaises(Hold):snapshot(self.p,self.m)
    def test_zero_plan(self):
        self.p[1]['balance']='0'
        self.assertEqual(totals(snapshot(self.p,self.m))['net'],5400)
        with self.assertRaisesRegex(Hold,'reconstruction'):historical(self.p,self.m)
    def test_offset(self):
        self.p[1]['balance']='100000'
        self.p[2]['fixed_income']='500'
        self.assertEqual(totals(snapshot(self.p,self.m))['net'],6000)
        with self.assertRaisesRegex(Hold,'reconstruction'):historical(self.p,self.m)
    def test_fraction(self):
        self.p[1]['balance']='1'
        self.assertEqual(totals(snapshot(self.p,self.m))['planned'],Fraction(1,200))
    def test_delay(self):
        for cut,expected in [('12:00',475),('12:06',475),('12:07',455),('12:08',455)]:
            self.assertEqual(select(self.m,DAY+'T'+cut+'Z')[1],expected)
    def test_embargo(self):
        self.m[1]['released']=DAY+'T11:46Z'
        with self.assertRaises(Hold):select(self.m,CUT)
    def test_wrong(self):
        for key,value in [('series','OTHER'),('currency','USD'),('observed','2026-03-29')]:
            with self.assertRaises(Hold):select([dict(self.m[1],**{key:value})],CUT)
    def test_tie(self):
        with self.assertRaisesRegex(Hold,'tied'):select(self.m+[dict(self.m[1],version='X')],CUT)
    def test_duplicate(self):
        with self.assertRaisesRegex(Hold,'duplicate'):select(self.m+self.m[:1],CUT)
    def test_zero(self):
        self.m[1]['bp']='0'
        self.assertEqual(totals(snapshot(self.p,self.m))['net'],-1125)
        self.m[1]['bp']=''
        with self.assertRaises(Hold):snapshot(self.p,self.m)
    def test_all_minutes(self):
        # Direct scan as oracle for SQL, including no eligible observation.
        for i in range(90):
            cut=DAY+f'T{11+i//60:02}:{i%60:02}Z'
            live=[r for r in self.m if r['observed']==DAY and r['released']<=cut and r['received']<=cut]
            if live:
                row=sorted(live,key=lambda r:r['received'])[-1]
                self.assertEqual(select(self.m[::-1],cut),(row['version'],int(row['bp'])))
            else:
                with self.assertRaises(Hold):select(self.m,cut)
    def test_revisions(self):
        self.assertEqual([d['gap'] for d in report()['diagnostics']],[0,300,150])
