import unittest,sqlite3
from actuals import study,lookup,compile_history,load,USES,CUT
from desk import Hold,review,seed

class History(unittest.TestCase):
    def setUp(self):self.db=study()
    def order(self,cut,world='base'):
        db=self.db if world=='base' else study(world)
        return ''.join(lookup(db,cut,p).get('actual_release','-') for p in USES)
    def test_before_first(self):self.assertEqual(self.order('2026-05-04T07:59Z'),'----')
    def test_first(self):self.assertEqual(self.order('2026-05-04T08:00Z'),'PP--')
    def test_tuesday(self):self.assertEqual(self.order('2026-05-05T12:00Z'),'PP--')
    def test_before_cert(self):self.assertEqual(self.order('2026-05-06T09:59Z'),'PP--')
    def test_cert(self):self.assertEqual(self.order('2026-05-06T10:00Z'),'CPCC')
    def test_friday(self):self.assertEqual(self.order('2026-05-08T12:00Z'),'CPCC')
    def test_before_restated(self):self.assertEqual(self.order('2026-06-09T08:59Z'),'CPCC')
    def test_restated(self):self.assertEqual(self.order('2026-06-09T09:00Z'),'RPCR')
    def test_delay(self):
        for t in ('10:00','10:04','10:11'):
            self.assertEqual(self.order('2026-05-06T'+t+'Z','delay'),'PP--')
        self.assertEqual(self.order('2026-05-06T10:12Z','delay'),'CPCC')
    def test_second(self):
        self.assertEqual(self.order('2026-05-05T16:00Z','extra'),'QP--')
        self.assertEqual(lookup(study('extra'),'2026-05-05T16:00Z','bulletin')['net_error'],50)
    def test_late(self):
        self.assertEqual(self.order('2026-05-06T11:00Z','late'),'CPCC')
        self.assertEqual(study('late').execute("select count(*) from tenure where actual_release='Q'").fetchone()[0],0)
    def test_signs(self):
        for p,n in zip(USES,(-100,200,0,-100)):
            row=lookup(self.db,CUT,p)
            self.assertEqual(row['net_error'],n)
            self.assertEqual(row['refer'],'Treasury')
    def test_agree_early_reference(self):
        for p in USES[1:]:
            old=review(seed(),p)
            new=lookup(self.db,CUT,p)
            self.assertEqual((old['release'],old['net_error']),(new['actual_release'],new['net_error']))
    def test_first_day(self):self.assertEqual(lookup(self.db,CUT,'bulletin','2026-04-01')['nii'],5900)
    def test_end_day(self):self.assertRaises(Hold,lookup,self.db,CUT,'bulletin','2026-05-01')
    def test_invalid_day(self):self.assertRaises(Hold,lookup,self.db,CUT,'bulletin','2026-04-31')
    def test_after_archive(self):self.assertRaises(Hold,lookup,self.db,'2026-06-10T12:01Z','bulletin')
    def test_missing_precision(self):self.assertRaises(Hold,lookup,self.db,'2026-05-06','bulletin')
    def test_purpose(self):self.assertRaises(Hold,lookup,self.db,CUT,'latest')
    def test_desk(self):self.assertRaises(Hold,lookup,self.db,CUT,'historical',desk='OTHER')
    def test_read_only(self):self.assertRaises(sqlite3.OperationalError,self.db.execute,'delete from tenure')
    def test_reorder(self):
        db,t=load('extra')
        self.assertEqual(lookup(compile_history(db,t[::-1],'extra'),CUT,'historical')['actual_release'],'C')
    def test_missing_clock(self):
        db,t=load('base')
        self.assertRaises(Hold,compile_history,db,t[:2],'base')
    def test_duplicated_clock(self):
        db,t=load('base')
        self.assertRaises(Hold,compile_history,db,t[:2]+[t[0]],'base')
    def test_tie(self):
        db,t=load('base')
        t[1][2]=t[0][2]
        self.assertRaisesRegex(Hold,'collision',compile_history,db,t,'base')
    def test_wrong_desk(self):
        db,t=load('base')
        t[1][1]='OTHER'
        self.assertRaises(Hold,compile_history,db,t,'base')
    def test_changed_state(self):
        db,t=load('extra')
        db.execute("update releases set status='certified' where actual_release='Q'")
        self.assertRaises(Hold,compile_history,db,t,'extra')
    def test_changed_target(self):
        db,t=load('base')
        db.execute("update releases set target_end='2026-05-02' where actual_release='C'")
        self.assertRaises(Hold,compile_history,db,t,'base')
    def test_bad_total(self):
        db,t=load('extra')
        db.execute("update journal set amount=-151 where actual_release='Q' and account='A'")
        self.assertRaises(Hold,compile_history,db,t,'extra')
    def test_simultaneous_delivery(self):
        db,t=load('extra')
        t[-1][3]=t[1][2]
        d=compile_history(db,t,'extra')
        self.assertEqual(lookup(d,t[1][2],'bulletin')['actual_release'],'C')
    def test_cut_has_no_future_fields(self):
        r=lookup(self.db,'2026-05-05T12:00Z','historical')
        self.assertEqual(set(r),{'forecast','cohort','target','desk','cut','purpose','unit','state'})
        self.assertNotIn('ends',lookup(self.db,'2026-05-05T12:00Z','bulletin'))
    def test_mapping_ambiguity(self):
        db,t=load('base')
        db.execute("insert into mapping values('M1','A','2026-04-01','2026-05-01','2026-03-16T09:00Z','income')")
        self.assertRaises(Hold,compile_history,db,t,'base')
    def test_forecast_legs_changed(self):
        db,t=load('base')
        db.execute("update forecast set income=income+1,expense=expense+1")
        self.assertRaises(Hold,compile_history,db,t,'base')
    def test_receipt_before_issue(self):
        db,t=load('base')
        t[1][3]='2026-05-06T09:59Z'
        self.assertRaises(Hold,compile_history,db,t,'base')
    def test_grant_before_receipt(self):
        db,t=load('delay')
        t[1][4]='2026-05-06T10:03Z'
        changed=compile_history(db,t,'delay')
        self.assertEqual(lookup(changed,t[1][4],'historical')['state'],'unavailable')
        self.assertEqual(lookup(changed,t[1][3],'historical')['net_error'],0)
    def test_invalid_hour(self):
        db,t=load('base')
        t[1][3]='2026-05-06T25:00Z'
        self.assertRaises(Hold,compile_history,db,t,'base')
