import unittest
from proof import *

class Proof(unittest.TestCase):
    def setUp(self):
        self.s=read('servicing')
        self.d=read('replay')
        self.p=read('plans')
        self.b=rows('positions.csv')[1]
    def run_file(self):
        return coverage(self.s,self.d,1800000)
    def test_exclusions(self):
        r=self.run_file()
        self.assertEqual(r['excluded'],dict(K6='ended',K7='future',K8='late',B='plan'))
        self.assertEqual(r['status'],'reconstructed')
    def test_repair(self):
        r=report()['coverage']
        self.assertEqual(r['candidate']['principal'],r['replay']['principal'])
        self.assertEqual(r['candidate']['issues']['repeated'],{'K2':2})
        self.assertEqual(r['candidate']['issues']['missing'],['K3'])
        self.assertEqual(r['candidate']['status'],'hold')
        self.assertEqual(r['replay']['historical_constituents'],'unproven')
    def test_direction(self):
        self.d[0]['facility']='K7'
        i=self.run_file()['issues']
        self.assertEqual((i['extra'],i['missing']),(['K7'],['K3']))
    def test_zero(self):
        self.d.pop(2)
        i=self.run_file()['issues']
        self.assertFalse(i['sum_break'])
        self.assertEqual(i['missing'],['K5'])
    def test_offset(self):
        self.d[0]['principal']='399999'
        self.d[1]['principal']='400001'
        self.assertEqual(self.run_file()['issues']['changed'],['K2','K3'])
    def test_repeat_source(self):
        self.s.append(self.s[0])
        with self.assertRaises(Hold):self.run_file()
    def test_repeat_transport(self):
        self.d[0]['line']='12'
        with self.assertRaises(Hold):self.run_file()
    def test_partial(self):
        self.s[0]['end']='2026-04-30'
        with self.assertRaisesRegex(Hold,'partial'):self.run_file()
    def test_refresh(self):
        for t in ('11:16','11:44','11:45'):
            self.s[7]['received']=t
            with self.assertRaisesRegex(Hold,'refresh'):self.run_file()
    def test_wrong_pool(self):
        self.d[0]['pool']='H'
        with self.assertRaises(Hold):self.run_file()
    def test_no_balance(self):
        self.d[2]['principal']=''
        with self.assertRaises(Hold):self.run_file()
    def test_sql(self):
        r=sql_check(read('candidate'))
        self.assertEqual([len(r[k]) for k in ['UNION','UNION ALL']],[4,5])
    def test_combinations(self):
        self.assertEqual(enumerate_files(expected(self.s)[0]),dict(all=3125,sum_pass=380,full_pass=120))
    def test_plan(self):
        self.assertEqual(attest(self.p,self.b),'A1')
        self.assertEqual([grant(self.p,t)['chosen']['version'] for t in ['11:43','11:44','11:45','11:46','11:47','12:00']],['A0','A1','A1','A1','A2','A2'])
    def test_empty(self):
        with self.assertRaises(Hold):grant(self.p,'09:04')
    def test_draft(self):
        self.assertEqual(grant(self.p,'11:45')['excluded']['A3'],'draft')
    def test_scope(self):
        for k in FIELDS:
            self.p[1][k]='X'
            with self.assertRaises(Hold):attest(self.p,self.b)
    def test_same_value_conflict(self):
        self.p[2].update(replaces='-',principal='120000',received='11:45')
        with self.assertRaisesRegex(Hold,'competing'):attest(self.p,self.b)
    def test_delayed_approval(self):
        self.p[2].update(approved='11:46',received='11:40')
        self.assertEqual(attest(self.p,self.b),'A1')
    def test_cycle(self):
        self.p[0]['replaces']='A1'
        with self.assertRaisesRegex(Hold,'reversed'):attest(self.p,self.b)
    def test_missing_predecessor(self):
        with self.assertRaisesRegex(Hold,'missing predecessor'):attest(self.p[1:],self.b)
    def test_same_time(self):
        self.p[2]['received']='11:44'
        with self.assertRaisesRegex(Hold,'tie'):attest(self.p,self.b)
    def test_early(self):
        self.p[2]['received']='11:45'
        with self.assertRaisesRegex(Hold,'signed plan conflict'):attest(self.p,self.b)
    def test_late_authority_argument(self):
        self.p[2]['replaces']='A0'
        self.assertEqual(attest(self.p,self.b),'A1')
        with self.assertRaisesRegex(Hold,'branch'):grant(self.p,'12:00')
    def test_order(self):
        for p in itertools.permutations(self.p):
            self.assertEqual(grant(p,'12:00')['chosen']['version'],'A2')
    def test_compare(self):
        r=report()
        self.assertEqual(r['historical_error'],0)
        self.assertEqual(r['queries'][-1]['gap'],-300)

class Clocks(unittest.TestCase):
    def test_matrix(self):
        import clock_case
        x=clock_case.report()
        self.assertEqual([r['status'] for r in x['retests']],['unresolved','conflict','unresolved','consistent','unresolved'])
        self.assertEqual([r['totals']['net'] for r in x['substitutions']],[6000,5700,6300,6000])
        self.assertEqual([r['terms_match'] for r in x['substitutions']],[True,False,False,False])
    def test_preserve(self):
        from clock_case import examine
        p=read('plans')
        for case in read('clocks'):examine(p,case)
        self.assertEqual(p,read('plans'))
    def test_interval_order(self):
        from clock_case import examine
        with self.assertRaises(Hold):examine(read('plans'),dict(read('clocks')[0],fast_min='3'))
    def test_tie_preserved(self):
        from clock_case import examine
        trace=examine(read('plans'),read('clocks')[2])['trace']
        self.assertEqual(trace[0]['plan'],'A2')
        self.assertIn('tie',trace[1]['hold'])
    def test_access_boundary(self):
        from clock_case import examine
        for gate,winner in [('11:44','conflict'),('11:45','conflict'),('11:46','consistent')]:
            self.assertEqual(examine(read('plans'),dict(read('clocks')[1],access=gate))['status'],winner)
    def test_small_domain(self):
        from clock_case import examine
        for lo in range(5):
            for hi in range(lo,5):
                for gate in range(42,48):
                    c=dict(case='grid',fast_min=str(lo),fast_max=str(hi),access=f'11:{gate}')
                    outcomes=set()
                    for d in range(lo,hi+1):
                        effective=max(47-d,gate,43)
                        outcomes.add('consistent' if effective>45 else 'conflict' if effective==45 else 'tie')
                    oracle=next(iter(outcomes)) if len(outcomes)==1 and 'tie' not in outcomes else 'unresolved'
                    self.assertEqual(examine(read('plans'),c)['status'],oracle)
