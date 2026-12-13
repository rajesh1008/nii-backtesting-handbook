import unittest,sqlite3
from revisions import *
from panel import compare,predictions,outcomes
class Register(unittest.TestCase):
    def setUp(self):self.w,self.j=read('register')
    def test_on_day(self):
        a=reconstruct()
        self.assertEqual(a['trail'],[self.w])
        self.assertEqual(a['views']['historical']['net_error'],0)
    def test_corrected(self):
        a=reconstruct(CALL,EDIT)['views']
        self.assertEqual(a['historical']['state'],'unavailable')
        self.assertEqual(a['bulletin']['net_error'],200)
    def test_edge(self):
        self.assertEqual(reconstruct(self.j['receipt'],EDIT)['views']['historical']['net_error'],0)
    def test_pre(self):
        self.assertEqual(reconstruct(CALL,'2026-06-08T08:59Z'),reconstruct(CALL,'2026-06-08T08:59Z',[self.w]))
    def test_replay(self):self.assertEqual(resolve([self.j,self.w,self.j],EDIT),[self.w,self.j])
    def test_collision(self):self.assertRaises(Hold,resolve,[self.w,self.j,dict(self.j,role='X')],EDIT)
    def test_missing(self):self.assertRaises(Hold,resolve,[self.j],EDIT)
    def test_rival(self):self.assertRaises(Hold,resolve,[self.w,self.j,dict(self.j,id='K')],EDIT)
    def test_no_receipt(self):self.assertRaises(Hold,resolve,[self.w],'2026-05-06T10:03Z')
    def test_bad_role(self):self.assertRaises(Hold,resolve,[self.w,dict(self.j,role='Receiver')],EDIT)
    def test_bad_stream(self):self.assertRaises(Hold,resolve,[self.w,dict(self.j,desk='X')],EDIT)
    def test_backdate(self):self.assertRaises(Hold,resolve,[dict(self.w,receipt='2026-05-06T09:59Z')],EDIT)
    def test_leak(self):
        self.assertEqual(reconstruct(),reconstruct(rows=[self.w,dict(self.j,role='X')]))
    def test_cut(self):self.assertRaises(Hold,reconstruct,EDIT,CALL)
    def test_unchanged(self):
        self.assertEqual(reconstruct(CUT,CUT)['views']['historical']['net_error'],0)
        self.assertEqual(reconstruct(CUT,CUT)['views']['retrospective']['net_error'],-100)
class Fen(unittest.TestCase):
    def setUp(self):self.d=read('fen')
    def test_order(self):self.assertEqual(fen('2026-11-04T12:00Z',self.d[::-1])['research']['nii'],2680)
    def test_gap(self):self.assertIsNone(fen('2026-10-05T13:59Z')['historical'])
    def test_certificate(self):self.assertEqual(fen('2026-10-05T14:00Z')['historical']['net_error'],-70)
    def test_early(self):self.assertEqual(fen('2026-10-02T12:00Z')['flash']['net_error'],100)
    def test_delayed(self):
        self.d[0]['usable']='2026-11-03T12:01Z'
        self.assertEqual(fen('2026-11-03T12:00Z',self.d)['research']['issue'],'M')
        self.assertEqual(fen('2026-11-03T12:01Z',self.d)['research']['issue'],'N')
    def test_charge(self):
        self.d[1]['deposit']='-1700'
        self.assertRaises(Hold,fen,'2026-11-04T12:00Z',self.d)
    def test_lost(self):self.assertRaises(Hold,fen,'2026-11-04T12:00Z',self.d[:2])
class Panel(unittest.TestCase):
    def setUp(self):self.p,self.a=predictions('one'),outcomes('one')
    def test_no_choice(self):self.assertRaises(Hold,compare,'one',None)
    def test_first(self):self.assertEqual(compare('one','first')['mae'],{'A':'1/3','B':'1'})
    def test_restated(self):self.assertEqual(compare('one','restated')['mae'],{'A':'4/3','B':'0'})
    def test_reorder(self):self.assertEqual(compare('one','first'),compare('one','first',actuals=self.a[::-1],plans=self.p[::-1]))
    def test_missing(self):
        r=compare('one','first',plans=self.p[:-2]+self.p[-1:])
        self.assertEqual(r['missing'],[['2026-03','A','forecast']])
        self.assertNotIn('winners',r)
    def test_both_missing(self):self.assertEqual(len(compare('one','first',plans=self.p[:-2])['missing']),2)
    def test_second(self):self.assertEqual(compare('two','restated')['winners'],['A'])
    def test_tie(self):
        a=[(t,s,i,11 if t=='2026-01' else y) for t,s,i,y in self.a]
        self.assertEqual(compare('one','first',actuals=a)['winners'],['A','B'])
    def test_duplicate(self):self.assertRaises(sqlite3.IntegrityError,compare,'one','first',plans=self.p+self.p[:1])
    def test_repeated_measure(self):self.assertRaises(sqlite3.IntegrityError,compare,'one','first',actuals=self.a+self.a[:1])
    def test_late(self):
        r=compare('one','restated','2026-05-01T11:59Z')
        self.assertEqual(len(r['missing']),2)
        self.assertNotIn('mae',r)
    def test_mixed(self):
        self.p[0]=('2026-01','A','2025-12-30T11:59Z',10)
        self.assertRaises(Hold,compare,'one','first',plans=self.p)
    def test_retrofit(self):
        self.p[0]=('2026-01','A','2026-01-01T00:00Z',10)
        self.assertRaises(Hold,compare,'one','first',plans=self.p)
    def test_stale_row_order_fails_then_keyed_repair(self):
        raw=[y for t,s,i,y in reversed(self.a) if s=='first']
        naive=sum(abs(x-y) for x,y in zip([10,12,8],raw))
        self.assertEqual(naive,3)
        self.assertEqual(compare('one','first',actuals=self.a[::-1])['mae']['A'],'1/3')
    def test_invalid_state(self):
        self.a[0]=('2026-03','certified','2026-05-01T12:00Z',10)
        self.assertRaises(Hold,compare,'one','first',actuals=self.a)
    def test_reversed_sequence(self):
        self.a[0]=('2026-03','restated','2026-04-01T12:00Z',10)
        self.assertRaises(Hold,compare,'one','first',actuals=self.a)
    def test_same_month_actual(self):
        self.a[0]=('2026-03','restated','2026-03-29T12:00Z',10)
        self.assertRaises(Hold,compare,'one','first',actuals=self.a)
    def test_retest_without_b(self):
        p=[r for r in predictions('two') if r[:2]!=('2026-02','B')]
        self.assertEqual(compare('two','restated',plans=p)['missing'],[['2026-02','B','forecast']])
