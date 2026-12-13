import unittest,tempfile,sqlite3,json
from pathlib import Path
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
import handover as h
import compare_months as m
from desk import Hold

class Handover(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path=Path(d.name)/'review.db'
        h.init(self.path)
        self.one=h.issue(1)
        self.time=self.one['available']
    def test_stop_after_commit(self):
        r=h.demo()
        self.assertEqual(r['child_exit'],73)
        self.assertEqual(r['recovered'],r['repeated'])
        self.assertEqual((r['rows_after_retry'],r['rows_after_revision']),(1,2))
        self.assertEqual(r['second']['approval'],'none')
    def test_absent(self):
        self.assertEqual(h.lookup(self.path,self.one,self.time),dict(status='unconfirmed',owner='register custodian'))
        self.assertEqual(h.count(self.path),0)
    def test_unavailable(self):
        path=self.path.with_suffix('.absent')
        self.assertEqual(h.lookup(path,self.one,self.time)['status'],'unavailable')
        self.assertFalse(path.exists())
    def test_concurrent(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            a,b=pool.map(lambda _:h.submit(self.path,self.one,self.time),range(2))
        self.assertEqual(a,b)
        self.assertEqual(h.count(self.path),1)
    def test_immutable(self):
        original=h.submit(self.path,self.one,self.time)
        with closing(h.connect(self.path,'rw')) as db:
            for cmd in ('DELETE FROM inbox',"UPDATE inbox SET body='{}'"):
                with self.assertRaises(sqlite3.IntegrityError):db.execute(cmd)
                db.rollback()
        self.assertEqual(original,h.lookup(self.path,self.one,self.time))
    def test_content(self):
        h.submit(self.path,self.one,self.time)
        changed=dict(self.one,request='Approve both referrals')
        with self.assertRaisesRegex(Hold,'content conflict'):h.submit(self.path,changed,self.time)
        self.assertEqual(h.lookup(self.path,changed,self.time)['owner'],'Finance')
        self.assertEqual(h.count(self.path),1)
    def test_denied(self):
        with self.assertRaisesRegex(Hold,'role'):h.submit(self.path,self.one,self.time,role='desk manager')
        with self.assertRaisesRegex(Hold,'unapproved'):h.submit(self.path,dict(self.one,approval='yes'),self.time)
        self.assertEqual(h.count(self.path),0)
    def test_timing(self):
        two=h.issue(2)
        with self.assertRaisesRegex(Hold,'not yet'):h.submit(self.path,two,self.time)
        with self.assertRaisesRegex(Hold,'predecessor'):h.submit(self.path,two,two['available'])
        h.submit(self.path,self.one,self.time)
        self.assertEqual(h.lookup(self.path,self.one,'2026-06-04T11:29Z')['status'],'unconfirmed')
    def test_paper(self):
        for v in [1,2]:
            paper=json.loads((h.ROOT/'data'/'review'/f'H1-v{v}.json').read_text())
            self.assertEqual(paper,h.issue(v))
            self.assertEqual(sum(int(e['signed_amount']) for e in paper['entries']),6000)
            self.assertEqual(paper['open_referrals'],['East','West'])

class Benchmarks(unittest.TestCase):
    def test_both(self):
        r=m.experiments()
        self.assertEqual(r['certified']['mae'],dict(plan='0',latest='225',annual='100'))
        self.assertEqual(r['mixed']['mae'],dict(plan='100',latest='325',annual='0'))
        self.assertEqual([x['forecasts'] for x in r['mixed']['rows']],[x['forecasts'] for x in r['certified']['rows']])
    def test_missing(self):
        r=m.experiments()['missing']
        self.assertEqual((r['paired'],r['mae']),(1,None))
    def test_origins(self):
        r=m.comparison(list(reversed(m.load('months.csv'))))
        self.assertEqual([(x['latest'],x['annual']) for x in r['rows']],[('C26F','C25A'),('C26M','C25M')])
    def test_one_minute(self):
        r=m.load('months.csv')
        r[1]['known_at']='2026-04-29T12:00Z'
        self.assertEqual(m.comparison(r)['paired'],2)
        r[1]['known_at']='2026-04-29T12:01Z'
        self.assertIsNone(m.comparison(r)['mae'])
    def test_wrong_actual(self):
        r=m.load('months.csv')
        r[-1].update(income='9000',cost='3000')
        with self.assertRaisesRegex(Hold,'actual controls'):m.comparison(r)
    def test_double(self):
        r=m.load('months.csv')
        with self.assertRaisesRegex(Hold,'duplicate'):m.comparison(r+r[:1])
    def test_new_authority(self):
        r=m.experiments()
        self.assertEqual(r['clean']['actual'],6850-5000-150-300)
        self.assertEqual((r['clean']['historical'],r['clean']['diagnostic']),(-500,0))
        self.assertEqual(r['early']['historical'],r['clean']['historical'])
        self.assertNotEqual(r['early']['investigation'],r['clean']['investigation'])
        self.assertEqual(r['without_F5'],dict(status='hold',owner='funding controller'))
    def test_collection_swap(self):
        rows=m.load('lender.csv')
        rows[-1]['period']='2026-09'
        with self.assertRaisesRegex(Hold,'population'):m.lender(rows)

    def test_threshold(self):
        for reduction,actual,who in [(400,1500,['N2']),(399,1501,[])]:
            r=m.changed_case(reduction)
            self.assertEqual((r['actual'],r['diagnostic'],r['referrals']),(actual,0,who))
    def test_amount_match_and_wrong_claim(self):
        rows=m.load('lender.csv')
        rows[2]['claim']='N1'
        with self.assertRaises(Hold):m.lender(rows)
