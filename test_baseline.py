import sqlite3,unittest as u
from fractions import Fraction as Q
import baseline as b,roll,switching as s,sedge as e

class Baselines(u.TestCase):
    def setUp(self):
        self.good=b.build()
        self.bad=b.build(b.trial(b.DELAY))
    def test_order(self):
        self.assertEqual([r['key'] for r in self.good],b.t.order())
    def test_complete(self):
        self.assertEqual(b.score(self.good)['total'],dict(model=26,last=58,year=20,budget=17))
    def test_reference(self):
        self.assertEqual([x['refs']['last'][0] for x in self.good],['H5']*4+['H6']*3+['J7D']*2+['J8D'])
    def test_zero(self):
        self.assertEqual(self.good[2]['errors']['budget'],0)
        self.assertEqual(b.score(self.good)['n'],10)
    def test_hold(self):
        a=b.score(self.bad)
        self.assertEqual((a['coverage'],a['missing']),('hold',[b.t.LOST]))
        self.assertEqual(a['total'],dict(model=16,last=52,year=18,budget=17))
    def test_pair(self):
        self.assertEqual(b.score(self.bad,('model','budget'))['total'],dict(model=26,budget=17))
    def test_minute(self):
        self.assertEqual(b.score(b.build(b.trial('2028-07-27T11:31Z')))['n'],8)
    def test_before(self):
        self.assertEqual(b.score(b.build(b.trial('2028-06-27T11:30Z')))['n'],10)
    def test_fallback(self):
        self.assertEqual([b.service(self.bad,k)['total'] for k in ('budget','last')],[18,24])
    def test_missing_season(self):
        a=b.score(b.build([r for r in b.history() if r[1]!='H9']))
        self.assertEqual(a['n'],7)
    def test_missing_outcome(self):
        r=b.build([x for x in b.history() if x[1]!='J9D'])
        self.assertEqual(sum(x['actual'] is None for x in r),3)
    def test_missing_latest(self):
        r=b.build([x for x in b.history() if x[1]!='H5'])
        self.assertEqual(b.score(r)['n'],6)
    def test_missing_budget(self):
        self.assertEqual(b.score(b.build(plans=b.budget()[:-1]))['n'],6)
    def test_before_any(self):
        a=b.score(b.build(at='2028-07-02T10:00Z'))
        self.assertEqual((a['n'],a['total'],a['mean']),(0,None,None))
    def test_last_cut(self):
        self.assertEqual(b.score(b.build(at='2028-11-03T09:59Z'))['n'],6)
    def test_model_late(self):
        self.assertEqual(b.score(b.build(returns=b.t.altered()))['missing'],[b.t.LOST])
    def test_duplicate(self):
        with self.assertRaises(ValueError):b.build(b.history()*2)
    def test_bad_month(self):
        r=b.history()
        r[0]=('2027-06',*r[0][1:])
        with self.assertRaises(ValueError):b.build(r)
    def test_bad_amount(self):
        r=b.history()
        r[2]=(*r[2][:-1],True)
        with self.assertRaises(ValueError):b.build(r)
    def test_plan_clock(self):
        r=b.budget()
        r[0]=(*r[0][:3],'2027-12-15T09:59Z',60)
        with self.assertRaises(ValueError):b.build(plans=r)
    def test_changed_signature(self):
        r=b.budget()
        r[0]=(r[0][0],'OTHER',*r[0][2:])
        with self.assertRaises(ValueError):b.build(plans=r)
    def test_wrong_key(self):
        with self.assertRaises(ValueError):b.score(self.good[:-1]+self.good[:1])
    def test_forged_error(self):
        self.good[1]['errors']['model']=100
        with self.assertRaises(ValueError):b.score(self.good)
    def test_bad_request(self):
        for m in [[],['annual'],['year','year']]:
            with self.assertRaises(ValueError):b.score(self.good,m)
    def test_sql(self):
        self.assertEqual(b.sqlscore(self.bad)[2][2:],(0,10,6,None,0))
    def test_sql_lost(self):
        self.assertEqual(b.sqlscore(self.good[1:])[0][2:],(0,None,None,None,None))
    def test_sql_reject(self):
        with self.assertRaises(sqlite3.IntegrityError):b.sqlscore(self.good*2)
    def test_reorder(self):
        r=b.build(b.history()[::-1],b.budget()[::-1])
        self.assertEqual(b.score(r[::-1]),b.score(self.good))

class Elm(u.TestCase):
    def test_rotation(self):self.assertEqual(roll.rotations(),[20,56,74,54])
    def test_rolling(self):self.assertEqual([roll.experiment(h)['valid'] for h in (1,2)],[Q(505,42),Q(90,7)])
    def test_eligible(self):
        for h in (1,2):
            for r in roll.experiment(h)['rows']:
                self.assertEqual(r['clean'],1)
                self.assertFalse(r['valid']['future'])
                self.assertNotIn(r['target'],r['random']['months'])
    def test_exact(self):self.assertEqual(roll.experiment(1)['expected'],Q(320,27))
    def test_seed(self):
        for h in (1,2):
            self.assertEqual(roll.experiment(h),roll.experiment(h))
    def test_flat(self):
        a=roll.experiment(1,[(m,d,10) for m,d,v in roll.source()])
        self.assertEqual((a['random'],a['valid'],a['expected']),(0,0,0))
        self.assertTrue(any(x['random']['future'] for x in a['rows']))
    def test_delay(self):
        r=roll.source()
        r[6]=(r[6][0],'2028-08-28T12:00Z',30)
        self.assertEqual(roll.experiment(1,r)['rows'][4]['valid']['loss'],20)
    def test_calendar(self):
        with self.assertRaises(ValueError):roll.experiment(2,roll.source()[1:])
    def test_horizon(self):
        with self.assertRaises(ValueError):roll.experiment(3)
    def test_empty(self):
        with self.assertRaises(ValueError):roll.avg([])

class Decisions(u.TestCase):
    def test_update(self):self.assertEqual(s.updates(6120)[0][-1],[-80,-180])
    def test_late(self):self.assertEqual(s.updates(receipt='2026-05-06T13:00Z')[1][1],[6200,6300])
    def test_quay(self):self.assertEqual(s.quay()['errors'],[-500,-300,-500])
    def test_timely(self):self.assertEqual(s.quay('2026-08-28T11:50Z')['errors'][-1],0)
    def test_after_cut(self):self.assertFalse(s.quay('2026-08-28T11:55Z')['eligible'])
    def test_withdrawn(self):self.assertEqual(s.quay('2026-08-28T11:50Z',False)['errors'][-1],500)
    def test_group_cut(self):
        r=s.group('2028-10-04T10:00Z')
        self.assertEqual((r['reported'],r['fixed']),([1000,5350,4200],None))
    def test_assignment(self):self.assertEqual(s.group(cost=3)['fixed'],[-3600,750,-400])
    def test_tie(self):
        for x,a,k in [(Q(2,11),'model','budget'),(Q(7,4),'year','budget')]:
            self.assertEqual(s.penalties(x)[a],s.penalties(x)[k])
    def test_schedule(self):
        self.assertLess(s.penalties(Q(19,10),True)['budget'],8)
        self.assertGreater(s.penalties(Q(19,10))['budget'],20)
    def test_rectangle(self):self.assertEqual(list(s.rectangle().values()),[22,15,16,5])
    def test_lost_corner(self):self.assertIsNone(s.rectangle(remove=b.t.LOST)['June model'])
    def test_three(self):self.assertEqual(list(s.rectangle('2028-09').values()),[16,5,13,4])

class Examination(u.TestCase):
    def test_accrual(self):self.assertEqual(list(e.independent().values()),[6000,5240])
    def test_original(self):self.assertEqual(e.exam()['total'],[300,800,150,600])
    def test_early(self):self.assertEqual(e.exam('2028-06-03T09:59Z')['total'],[100,300,50,200])
    def test_changed(self):
        a=e.exam(h9=e.DELAY)
        self.assertEqual((a['total'],a['pair'],a['state']),([200,700,100,400],[300,600],'hold'))
    def test_minute(self):self.assertEqual(len(e.exam(h9='2028-04-26T11:31Z')['common']),1)
    def test_both_missing(self):
        a=e.exam(ledger=e.load('ledger')[:-2])
        self.assertEqual(a['ledger']['2028-05']['received'],[3,4300,6780])
        self.assertEqual(a['state'],'hold')
    def test_map(self):
        rows=e.load('ledger')
        rows[7]['code']='S'
        self.assertIn('identity or map',e.exam(ledger=rows)['ledger']['2028-05']['issues'])
    def test_rill(self):self.assertEqual(e.rill()['total'],[250,300,100,200])
    def test_ambiguous(self):self.assertEqual((e.rill(None)['total'],e.rill(None)['three']),(None,[250,300,100]))
    def test_receipt(self):self.assertEqual(e.rill(at='2029-08-02T09:59Z')['state'],'await')
    def test_levy(self):self.assertEqual(e.rill(ledger=[3100,-900])['state'],'hold')
