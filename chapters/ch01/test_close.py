import unittest,itertools
import close_bridge as b
import population_check as pop

class ClaimTest(unittest.TestCase):
    def setUp(self):self.s,self.r,self.j=b.load()
    def test_manual_balance_oracle(self):
        for t,want in [(b.FIRST,(3800,0,1900,0,1900,1900)),(b.REVIEW,(3800,0,1900,1900,1900,0))]:
            result=b.bridge(self.s,self.r,self.j,t)
            self.assertFalse(result['issues'])
            self.assertEqual(tuple(result['totals'][k] for k in ['may_income','june_income','may_collected','june_collected','may_due','unmatched_at_cut']),want)
    def test_reversal_equals_direct(self):
        e=b.experiments()
        self.assertEqual(e['direct'],e['linked'])
    def test_misleading_lifetime_sum(self):
        v=b.experiments()['shift']
        self.assertEqual((v['totals']['may_gap'],v['totals']['cumulative_gap']),(-1900,0))
        self.assertEqual(v['action'],'hold for Finance')
    def test_unpaired_signs(self):
        e=b.experiments()
        for k,v in [('duplicate_income',1900),('reversal_only',-1900)]:
            self.assertEqual(e[k]['totals']['unmatched_at_cut'],v)
            self.assertEqual(e[k]['action'],'hold for Finance')
    def test_link_survives_netting(self):
        v=b.experiments()['wrong_claim']
        self.assertEqual(v['totals']['cumulative_gap'],0)
        self.assertIn('K21 settlement link',v['issues'])
    def test_late(self):
        v=b.experiments()['late_message']
        self.assertEqual(v['totals']['unmatched_at_cut'],1900)
        self.assertIn('K22 collection evidence incomplete',v['issues'])
    def test_boundary(self):
        for t,value in [('09:19',1900),('09:20',0)]:
            self.assertEqual(b.bridge(self.s,self.r,self.j,'2026-06-02T'+t+'Z')['totals']['unmatched_at_cut'],value)
    def test_receipt_twice(self):
        self.r.append(dict(self.r[1],receipt='copy'))
        self.assertEqual(b.bridge(self.s,self.r,self.j)['issues'],['duplicate claim'])
    def test_expiry(self):
        self.s[0]['end_exclusive']='2026-06-02'
        self.assertEqual(b.bridge(self.s,self.r,self.j)['action'],'hold for Finance')
    def test_enumerate(self):
        optional=self.j+[b.extra('reverse'),b.extra('replace')]
        for mask in itertools.product((0,1),repeat=4):
            lines=list(itertools.compress(optional,mask))
            self.assertEqual(not b.bridge(self.s,self.r,lines)['issues'],mask in [(1,1,0,0),(1,1,1,1)])

class CoverageTest(unittest.TestCase):
    def test_reissue(self):
        e=pop.experiments()['reissued']
        self.assertEqual(e['comparison']['desk_errors'],{'East':-1500,'West':1500})
        self.assertEqual(e['referrals'],['East','West'])
    def test_balanced_omissions(self):
        e=pop.experiments()['candidate']
        self.assertEqual(e['untrusted_totals'],dict(rows=7,income=8100,cost=2100,net=6000))
        self.assertEqual(e['exceptions']['missing'],['Funding/D31','Loan/V22'])
        self.assertNotIn('comparison',e)
    def test_substitution(self):
        e=pop.experiments()['substitution']
        self.assertEqual(e['untrusted_totals'],dict(rows=9,income=10000,cost=4000,net=6000))
        self.assertEqual(e['exceptions']['repeated'],['Loan/V21'])
        self.assertEqual(e['exceptions']['reused_journals'],[])
        self.assertNotIn('comparison',e)
    def test_wrong_desk(self):
        e=pop.reference()
        e[0]['desk']='West'
        self.assertEqual(pop.audit(e)['exceptions']['changed'],['Loan/V10'])
    def test_all_subsets(self):
        inv=pop.reference()
        passing=net_match=0
        for mask in itertools.product((0,1),repeat=len(inv)):
            packet=list(itertools.compress(inv,mask))
            r=pop.audit(packet,inv)
            self.assertEqual('comparison' in r,all(mask))
            passing+=int('comparison' in r)
            net_match+=int(r['untrusted_totals']['net']==6000)
        self.assertEqual(passing,1)
        self.assertEqual(net_match,5)
        # Second path: enumerate subset sums by updating counts, no rows or joins.
        totals={0:1}
        for amount in (2200,2300,1200,1900,1900,500,-1900,-600,-1500):
            next_counts=totals.copy()
            for total,multiplicity in totals.items():
                next_counts[total+amount]=next_counts.get(total+amount,0)+multiplicity
            totals=next_counts
        self.assertEqual((sum(totals.values()),totals[6000]),(512,net_match))
    def test_currency_format(self):
        inv=pop.reference()
        inv[0]['signed_amount']='2_200'
        self.assertEqual(pop.audit(inv)['reason'],'amount type')
    def test_receipt_match_to_contract(self):
        claims,receipts,postings=b.load()
        signed={r['obligation']:(r['journal'],r['signed_amount']) for r in pop.reference()}
        for c in claims:
            self.assertEqual(signed[c['facility']], (c['journal'],c['amount']))
    def test_relabel(self):
        inv=pop.reference()
        inv[4]['journal']='J99'
        result=pop.audit(inv)
        self.assertEqual(result['exceptions']['changed'],['Loan/V22'])
        self.assertNotIn('comparison',result)
    def test_bad_source(self):
        inv=pop.reference()
        self.assertEqual(pop.audit(inv[:-1],inv[:-1])['state'],'hold for Finance')
