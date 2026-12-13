import unittest,tempfile,sqlite3
from pathlib import Path
from fractions import Fraction as F
import vintage as v,triangle as t,rate_cut as rc,other_desks as od,shadow,inlet,lost
class Drawer(unittest.TestCase):
    def setUp(self):
        self.db=v.migrated()
        self.addCleanup(self.db.close)
        self.gp=v.register()['GP']
        self.time='2028-07-02T09:11Z'
    def send(self,r,token='B'):
        return v.lodge(self.db,token,self.time,r)
    def test_disaster(self):
        self.assertEqual(v.bad(['GA','GP']),'GP')
        self.assertEqual(v.bad(['GP','GA']),'GA')
    def test_dual(self):
        self.assertEqual([(x['h'],x['net']) for x in v.visible(self.db)],[(2,27),(1,35)])
    def test_before(self):
        self.assertEqual(v.visible(self.db,'2028-07-02T08:59Z'),[])
    def test_target(self):self.assertEqual(v.visible(self.db,target='2028-07'),[])
    def test_pending(self):
        self.assertEqual(v.review(self.db,'2028-07-03T09:59Z')['GA']['state'],'await GC')
    def test_known(self):
        self.assertEqual(v.review(self.db,'2028-07-03T10:00Z')['GP']['error'],-4)
    def test_ticket(self):
        self.assertEqual(self.send(self.gp),'copy')
        self.assertEqual(self.send(self.gp),'copy')
        self.assertEqual(self.db.execute('select count(*) from receipt').fetchone()[0],3)
        self.assertEqual(v.visible(self.db)[1]['net'],35)
    def test_duplicate_id(self):
        self.send(self.gp)
        with self.assertRaisesRegex(ValueError,'already used'):self.send(dict(self.gp,deposit=24))
    def test_reorder(self):
        self.time='2028-07-02T09:01Z'
        with self.assertRaisesRegex(ValueError,'receipt order'):self.send(self.gp)
    def test_dispute(self):
        self.assertEqual(self.send(dict(self.gp,equipment=51)),'conflict')
        self.assertEqual(v.review(self.db)['GP']['state'],'disputed')
        self.assertEqual(v.review(self.db)['GA']['error'],4)
        self.assertFalse(v.visible(self.db,'2028-07-02T09:10Z')[1]['disputed'])
    def test_prior_dispute(self):
        db=v.connect()
        self.addCleanup(db.close)
        v.lodge(db,'X',self.time,dict(self.gp,deposit=2))
        v.lodge(db,'Y',self.time,self.gp)
        self.assertEqual(v.review(db)['GP']['state'],'disputed')
    def test_origin_control(self):
        self.db.execute("update issue set h=3 where ref='GP'")
        with self.assertRaisesRegex(ValueError,'issue control'):v.visible(self.db)
    def test_corrupt(self):
        self.db.execute("delete from piece where ref='GP' and product='deposit'")
        with self.assertRaisesRegex(ValueError,'piece control'):v.visible(self.db)
    def test_same_net(self):
        self.db.execute("update piece set signed=case product when 'equipment' then 51 else 9 end where ref='GP' and product!='deposit'")
        with self.assertRaisesRegex(ValueError,'piece control'):v.visible(self.db)
    def test_correction(self):
        self.send(v.register()['GP2'])
        self.assertEqual(v.visible(self.db)[2]['net'],34)
        self.assertEqual(set(v.review(self.db)),{'GA','GP'})
    def test_orphan(self):
        db=v.connect()
        self.addCleanup(db.close)
        with self.assertRaisesRegex(ValueError,'predecessor'):v.lodge(db,'X',self.time,v.register()['GP2'])
    def test_roll(self):
        db=v.connect()
        self.addCleanup(db.close)
        with self.assertRaises(RuntimeError):v.lodge(db,'X',self.time,self.gp,fail=True)
        for table in ('issue','piece','receipt'):
            self.assertEqual(db.execute('select count(*) from '+table).fetchone()[0],0)
        self.assertEqual(v.lodge(db,'X',self.time,self.gp),'stored')
    def test_second_writer(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'restored.db'
            a,b=v.connect(path),v.connect(path)
            try:
                a.execute('BEGIN IMMEDIATE')
                with self.assertRaisesRegex(sqlite3.OperationalError,'locked'):v.lodge(b,'X',self.time,self.gp)
                a.rollback()
                v.lodge(b,'X',self.time,self.gp)
                b.close()
                b=v.connect(path)
                self.assertEqual(v.lodge(b,'X',self.time,self.gp),'stored')
                self.assertEqual(v.visible(b)[0]['net'],35)
                self.assertEqual(b.execute('select count(*) from receipt').fetchone()[0],1)
            finally:a.close();b.close()
    def test_illegal(self):
        for change in [dict(horizon=True),dict(product='all'),dict(model='L2'),dict(currency='USD'),dict(deposit=-25),dict(horizon=2),dict(cut='2028-05-29T12:01Z')]:
            with self.subTest(change=change):
                self.assertEqual(self.send(dict(self.gp,**change),'X'+str(len(list(self.db.execute('select * from receipt'))))),'conflict')
    def test_bad_clock(self):
        for tm in ('2028-02-30T11:00Z','2028-01-01T11:60Z','2028-01-01T11:01','2028-1-01T11:01Z'):
            with self.assertRaises(ValueError):v.instant(tm)
class Triangle(unittest.TestCase):
    def test_base(self):self.assertEqual(t.summary(t.panel()),dict(n=10,signed=-4,absolute=26,mae='13/5'))
    def test_latest(self):self.assertEqual(t.summary(t.collapse(t.panel()))['mae'],'5/4')
    def test_cohort(self):self.assertEqual(t.summary(t.panel(returns=t.altered()))['mae'],'16/9')
    def test_empty(self):self.assertIsNone(t.summary(t.panel(returns=[]))['mae'])
    def test_copies(self):
        self.assertEqual(t.summary(t.panel(returns=t.feed()*2)),t.summary(t.panel()))
    def test_conflict(self):
        k,x,r=t.feed()[0]
        self.assertEqual(t.panel(returns=[(k,x+1,r)]+t.feed())[0]['delivery'],'conflict')
    def test_boundary(self):
        for minute,flag in [('11:59','future'),('12:59','open'),('13:00','missing')]:
            self.assertEqual(t.panel('2028-06-27T'+minute+'Z',[])[0]['delivery'],flag)
    def test_count(self):
        self.assertEqual(t.summary(t.panel('2028-10-03T12:00Z',t.altered()))['n'],5)
    def test_intersection(self):
        self.assertEqual(t.summary(t.panel('2028-10-03T12:00Z',t.altered(),t.certs()[:2]))['n'],3)
    def test_recover(self):
        self.assertEqual(t.summary(t.panel(returns=t.altered(),decision=t.LATE))['n'],10)
    def test_late_no_proof(self):
        x=t.panel(t.LATE,t.altered(),decision='2028-10-04T09:01Z')
        self.assertIsNone(x[2]['error'])
    def test_wrong_proof(self):
        feed=t.altered()
        feed[2]=(t.LOST,73,t.LATE)
        self.assertIsNone(t.panel(returns=feed,decision=t.LATE)[2]['error'])
    def test_suppressed(self):
        self.assertEqual(t.summary(t.collapse(t.panel(returns=t.feed()[:-1])))['n'],3)
    def test_certificate(self):
        with self.assertRaises(ValueError):t.panel(closes=t.certs()*2)
    def test_noticket(self):
        with self.assertRaises(ValueError):t.panel(returns=[(t.LOST,True,t.LATE)])
    def test_summary_zero(self):self.assertEqual(t.summary([dict(error=0)])['mae'],'0')
    def test_loss_range(self):self.assertEqual(list(lost.possible((60,64),135)),[11,13,15,17])
    def test_impossible(self):self.assertEqual(lost.possible(total=200),{})
    def test_bad_range(self):
        with self.assertRaises(ValueError):lost.possible(low=80)
class Transfers(unittest.TestCase):
    def test_initial(self):self.assertIsNone(rc.pick('2028-04-10T08:02Z'))
    def test_rate(self):self.assertEqual(rc.pick('2028-05-29T11:30Z',clock='day'),['R2','5000'])
    def test_tie(self):
        with self.assertRaises(ValueError):rc.pick('2028-05-29T13:07Z',rc.rates()*2)
    def test_zero(self):
        rows=rc.rates()
        rows[0]['bp']='0'
        self.assertEqual(rc.pick('2028-04-27T11:00Z',rows),['R1','0'])
    def test_scope(self):
        rows=od.offices()
        rows[0]['ccy']='USD'
        with self.assertRaises(ValueError):od.group('A',rows)
    def test_wait(self):self.assertEqual(od.group('A',review='2028-10-03T11:59Z')['state'],'await both')
    def test_hold(self):
        rows=od.offices()
        rows[-1]['arrived']='2028-08-28T14:46Z'
        self.assertEqual(od.group('B',rows)['state'],'hold E2')
        self.assertEqual(od.group('carry',rows)['error'],8)
    def test_equal(self):
        self.assertEqual([od.group(k)['west'] for k in 'AB'],[-4,4])
        self.assertEqual(od.group('B',fx=F(41,50))['translation'],F(11,10))
    def test_late(self):self.assertEqual(od.talus(settle=12)[1]['error'],500)
    def test_notice(self):
        for minute,expected in [(30,0),(31,-10000)]:
            self.assertEqual(od.talus('2028-05-28T11:%dZ'%minute)[1]['error'],expected)
    def test_trial(self):self.assertEqual([r['difference'] for r in shadow.experiment()],[-5,-3,-2,-1])
    def test_early(self):self.assertEqual(shadow.experiment('2028-05-25T11:50Z')[0]['state'],'unseen')
    def test_relabel(self):
        self.assertEqual(shadow.classify('V',47,'2028-05-25T12:00Z','2028-07-02T00:00Z','2028-07-03T12:00Z','adopted','2028-07-04T12:00Z')['state'],'diagnostic')
    def test_screen(self):self.assertEqual(inlet.screen(),[1,-1,6])
    def test_late_inlet(self):
        self.assertEqual(sum(x['timely'] for x in inlet.solve(late=True)['rows'][:5]),3)
    def test_ambiguous(self):
        self.assertEqual([r['error'] for r in inlet.solve(late=True,unit=False)['rows']],[1,-2,2,None,None,None])
    def test_first_cert(self):
        self.assertEqual([sum(r['state']=='score' for r in inlet.solve('2028-12-02T'+m+'Z')['rows']) for m in ('08:55','09:05')],[0,1])
