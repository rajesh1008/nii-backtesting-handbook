"""Unit and negative tests for C22 continuity, Quay/Sound, and P22 plan bridge."""
import unittest
from copy import deepcopy
from fractions import Fraction as F
import continuity as c, quay as q, plan_bridge as pb
from desk import Hold


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.d = c.read()

    def test_cohort_base(self):
        res = c.cohort(self.d)
        self.assertEqual(res, dict(count=F(3, 4), money=F(1, 2), stock=120))

    def test_cohort_reverse_concentration(self):
        d = {
            'opening': {'A': 60, 'B': 30, 'C': 20, 'D': 10},
            'reported': {'A': 60, 'B': 30, 'C': 20, 'E': 10},
            'events': [['D', 'external_close', 10], ['E', 'external_new', 10]],
        }
        res = c.cohort(d)
        self.assertEqual(res, dict(count=F(3, 4), money=F(11, 12), stock=120))

    def test_cohort_rejects_bad_controls_and_keys(self):
        bad_close = deepcopy(self.d)
        bad_close['reported']['E'] = 59
        self.assertRaisesRegex(Hold, 'closing control', c.cohort, bad_close)

        reuse_key = deepcopy(self.d)
        reuse_key['events'] = [['A', 'external_close', 60], ['A', 'external_new', 60]]
        reuse_key['reported'] = {'A': 60, 'B': 30, 'C': 20, 'D': 10}
        self.assertRaisesRegex(Hold, 'contract key', c.cohort, reuse_key)

        wrong_dep = deepcopy(self.d)
        wrong_dep['events'][0][2] = 50
        self.assertRaisesRegex(Hold, 'departure', c.cohort, wrong_dep)

        bad_act = deepcopy(self.d)
        bad_act['events'][0][1] = 'internal_transfer'
        self.assertRaisesRegex(Hold, 'unrecognised action', c.cohort, bad_act)

        self.assertRaisesRegex(Hold, 'opening', c.cohort, {'opening': {}, 'events': [], 'reported': {}})

    def test_bounds_two_paths_and_order_sensitivity(self):
        self.assertEqual(c.bounds(30, [-25, 25]), (5, 5))
        self.assertEqual(c.bounds(30, [20, -25, -20, 25]), (0, 5))
        # Order matters for upper bound: +30 then -30 keeps upper=30; -30 then +30 drops upper=0.
        self.assertEqual(c.bounds(30, [30, -30]), (0, 30))
        self.assertEqual(c.bounds(30, [-30, 30]), (0, 0))
        # Pure growth cannot exceed opening amount.
        self.assertEqual(c.bounds(30, [20, 15]), (30, 30))
        # Negative balance rejected.
        self.assertRaisesRegex(Hold, 'path', c.bounds, 30, [-31])
        self.assertRaisesRegex(Hold, 'amount', c.bounds, -1, [1])

    def test_risk_censoring_order_and_exhausted_set(self):
        trace = c.risk(6, self.d['risk'])
        self.assertEqual(trace[-1]['estimate'], F(5, 12))
        self.assertEqual((trace[-1]['lower'], trace[-1]['upper']), (F(1, 3), F(1, 2)))
        # Moving one censored contract earlier changes risk set in month 3 from 4 to 3 -> 5/18.
        shifted = c.risk(6, [[1, 0], [0, 2], [2, 0]])
        self.assertEqual(shifted[-1]['estimate'], F(5, 18))
        # Exhausted risk set with unknown survivor -> None on subsequent interval.
        exhausted = c.risk(2, [[1, 1], [0, 0]])
        self.assertEqual(exhausted[0]['estimate'], F(1, 2))
        self.assertIsNone(exhausted[1]['estimate'])
        self.assertEqual((exhausted[1]['lower'], exhausted[1]['upper']), (F(0), F(1, 2)))
        # All observed closed -> stays 0, never None.
        all_closed = c.risk(2, [[2, 0], [0, 0]])
        self.assertEqual(all_closed[0]['estimate'], F(0))
        self.assertEqual(all_closed[1]['estimate'], F(0))
        # Exceeding alive risk set fails.
        self.assertRaisesRegex(Hold, 'risk set', c.risk, 2, [[2, 1]])
        self.assertRaisesRegex(Hold, 'population', c.risk, 0, [])

    def test_expense_plan_actual_limits_and_unfunded(self):
        plan = c.expense(self.d['plan'])
        actual = c.expense(self.d['actual'])
        self.assertEqual(plan['total'], F(674400))
        self.assertEqual(actual['total'], F(696000))
        self.assertEqual(actual['total'] - plan['total'], F(21600))
        # Changing final observation alone leaves quarterly bill intact but changes closing_need.
        zero_close = c.expense(self.d['actual'][:-1] + ['0'])
        self.assertEqual(zero_close['total'], actual['total'])
        self.assertEqual(zero_close['closing_need'], F(120))
        # Cheaper replacement reverses sign of earnings difference.
        cheap_diff = c.expense(self.d['actual'], rate=120)['total'] - c.expense(self.d['plan'], rate=120)['total']
        self.assertEqual(cheap_diff, F(-5400))
        # Equal rates remove earnings sensitivity to path.
        self.assertEqual(c.expense(self.d['actual'], rate=180)['total'], c.expense(self.d['plan'], rate=180)['total'])
        # Capped replacement with overflow price adds £4,500.
        limited = c.expense(self.d['actual'], rate=420, limit=45, overflow=600)
        self.assertEqual(limited['total'] - actual['total'], F(4500))
        # Capped replacement without overflow source raises Hold('unfunded').
        self.assertRaisesRegex(Hold, 'unfunded', c.expense, self.d['actual'], 420, 45)
        # Rising absorbing balance or wrong starting stock fails.
        self.assertRaisesRegex(Hold, 'original funds', c.expense, ['120', '90', '72', '80'])
        self.assertRaisesRegex(Hold, 'original funds', c.expense, ['100', '90', '72', '60'])
        self.assertRaisesRegex(Hold, 'quarter', c.expense, ['120', '90', '72'])

    def test_group_eliminations_and_access_days(self):
        self.assertEqual(c.group(31), (F(-60000), F(-15000), F(-75000)))
        self.assertEqual(c.group(1), (F(-45000), F(15000), F(-30000)))
        self.assertEqual(c.group(2), (F(-45500), F(14000), F(-31500)))
        # Changing internal transfer price shifts domestic vs overseas equally and leaves group total unchanged.
        d400, o400, g400 = c.group(1, internal=400)
        self.assertEqual((d400, o400, g400), (F(-55000), F(25000), F(-30000)))
        for day in range(1, 32):
            _, _, g1 = c.group(day, internal=360)
            _, _, g2 = c.group(day, internal=500)
            self.assertEqual(g1, g2)
        self.assertRaisesRegex(Hold, 'authority', c.group, 0)
        self.assertRaisesRegex(Hold, 'authority', c.group, 32)


class QuayAndSoundTests(unittest.TestCase):
    def setUp(self):
        self.d = q.read()

    def test_quay_base_and_timing(self):
        self.assertEqual(q.project()['total'], F(1800000))
        self.assertEqual(q.project(opening=4)['total'], F(1350000))
        self.assertEqual(q.project(opening=4, delay=1)['total'], F(1200000))
        # July net interest is exactly zero when £60m sits in 2% cash.
        self.assertEqual(q.project(opening=4, delay=1)['rows'][3]['nii'], F(0))
        # August repayment without delay vs with 1-month delay.
        self.assertEqual(q.project(opening=5, delay=0)['total'], F(1500000))
        self.assertEqual(q.project(opening=5, delay=1)['total'], F(1350000))
        # Last-opening repayment (month 6).
        self.assertEqual(q.project(opening=6, delay=0)['total'], F(1650000))
        self.assertEqual(q.project(opening=6, delay=1)['total'], F(1500000))

    def test_quay_notices_and_boundaries(self):
        out = {x['case']: x for x in [q.compare(self.d['cut'], row) for row in self.d['cases']]}
        self.assertFalse(out['paper']['eligible'])
        self.assertFalse(out['paper']['exception'])
        self.assertTrue(out['timely']['eligible'])
        self.assertEqual(out['timely']['score'], F(-150000))
        self.assertTrue(out['omitted']['eligible'])
        self.assertTrue(out['omitted']['exception'])
        self.assertEqual((out['omitted']['score'], out['omitted']['replay_error']), (F(-600000), F(-150000)))
        self.assertFalse(out['batch']['eligible'])
        self.assertFalse(out['batch']['exception'])
        self.assertFalse(out['conversation']['eligible'])
        # Inclusive cut at exact noon UTC is eligible; 12:01 is not.
        at_cut = q.compare(self.d['cut'], ['noon', 'Q60', '2030-03-22T09:00Z', '2030-03-22T10:00Z', '2030-03-22T12:00Z', True, True])
        self.assertTrue(at_cut['eligible'])
        # Broken timestamp sequence rejected.
        bad_seq = ['bad', 'Q60', '2030-03-22T10:00Z', '2030-03-22T09:00Z', '2030-03-22T11:00Z', True, False]
        self.assertRaisesRegex(Hold, 'sequence', q.compare, self.d['cut'], bad_seq)
        # Wrong facility key rejected.
        bad_key = ['bad', 'Q61', '2030-03-22T09:00Z', '2030-03-22T10:00Z', '2030-03-22T11:00Z', True, False]
        self.assertRaisesRegex(Hold, 'scope', q.compare, self.d['cut'], bad_key)

    def test_quay_expectation_and_capped_reinvestment(self):
        # Unlimited capacity: shortcut equals probability-weighted expectation.
        self.assertEqual(q.expectation(F(3, 5), limit=60), (F(1530000), F(1530000), F(0)))
        # Half capacity (£30m): £1,395k vs £1,485k (+£90k bias).
        self.assertEqual(q.expectation(F(3, 5), limit=30), (F(1395000), F(1485000), F(90000)))
        # Probability endpoints 0 and 1 have zero bias; p=1/2 at limit=30 hits peak £112,500.
        self.assertEqual(q.expectation(0, limit=30)[2], F(0))
        self.assertEqual(q.expectation(1, limit=30)[2], F(0))
        self.assertEqual(q.expectation(F(1, 2), limit=30)[2], F(112500))
        # Limit sweep at p=3/5 peaks at limit=36 (£108,000).
        gaps = [q.expectation(F(3, 5), limit=k)[2] for k in range(61)]
        self.assertEqual(max(gaps), F(108000))
        self.assertEqual(gaps.index(max(gaps)), 36)
        self.assertRaisesRegex(Hold, 'probability', q.expectation, F(6, 5), 30)
        self.assertRaisesRegex(Hold, 'probability', q.expectation, F(-1, 5), 30)

    def test_sound_transfer_and_last_opening(self):
        self.assertEqual(q.project('Sound', None, limit=48)['total'], F(780000))
        self.assertEqual(q.project('Sound', None, limit=24)['total'], F(780000))
        self.assertEqual(q.project('Sound', 2, limit=48)['total'], F(540000))
        self.assertEqual(q.project('Sound', 2, limit=24)['total'], F(380000))
        # Last-opening repayment (opening=3) alters only month 3.
        self.assertEqual(q.project('Sound', 3, limit=48)['total'], F(660000))
        self.assertEqual(q.project('Sound', 3, limit=24)['total'], F(580000))
        # Invalid opening or unfunded placement rejected.
        self.assertRaisesRegex(Hold, 'opening', q.project, 'Sound', 4)
        self.assertRaisesRegex(Hold, 'unfunded placement', q.project, 'Sound', None, 10)
        self.assertRaisesRegex(Hold, 'book', q.project, 'Other')


class PlanBridgeTests(unittest.TestCase):
    def setUp(self):
        self.d = pb.read()

    def test_p22_four_cells_and_reconciliation(self):
        res = pb.bridge(self.d)
        self.assertEqual([x['nii'] for x in res['cells']], [240000, 320000, 160000, 230000])
        self.assertEqual((res['volume'], res['market'], res['joint'], res['score']), (-80000, 80000, -10000, -10000))
        self.assertEqual(res['residual'], 0)
        self.assertEqual(res['opening_difference'], 0)
        self.assertEqual(res['monthly'], [[0, 0], [0, 0], [0, 0]])
        # Market effect on delivered volumes is +70,000; volume + delivered-market = score.
        delivered_market = res['cells'][3]['nii'] - res['cells'][2]['nii']
        self.assertEqual(delivered_market, 70000)
        self.assertEqual(res['volume'] + delivered_market, res['score'])
        self.assertEqual(res['volume'] + res['market'] + res['joint'], res['score'])

    def test_p22_faulty_spread_and_bypass(self):
        cand = pb.bridge(self.d, 150)
        self.assertEqual([x['nii'] for x in cand['cells']], [210000, 290000, 140000, 210000])
        self.assertEqual(cand['opening_difference'], -30000)
        self.assertEqual(cand['residual'], 20000)
        self.assertEqual(cand['monthly'], [[0, 0], [5000, 0], [15000, 0]])
        # Four-piece reconciliation back to signed score (-10,000):
        # opening_difference (-30k) + delivered_vol (-70k) + delivered_mkt (+70k) + residual (+20k) == -10k.
        self.assertEqual(cand['opening_difference'] + (140000 - 210000) + (210000 - 140000) + cand['residual'], -10000)
        # Directly supplied paid customer rates bypass ANY configured spread, even an absurd 1000 bp.
        for bad_spread in (150, 0, 1000):
            bypass = pb.price(self.d, 'delivered', 'paid', spread=bad_spread)
            self.assertIsNone(bypass['spread'])
            self.assertEqual((bypass['income'], bypass['cost'], bypass['nii']), (310000, 80000, 230000))

    def test_p22_rejects_future_inputs_and_bad_issue_versions(self):
        self.assertRaisesRegex(Hold, 'future input', pb.price, self.d, 'planned', 'observed', 200, 'issue')
        self.assertRaisesRegex(Hold, 'future input', pb.price, self.d, 'delivered', 'curve', 200, 'issue')
        self.assertRaisesRegex(Hold, 'future input', pb.price, self.d, 'delivered', 'paid', 200, 'issue')
        self.assertRaisesRegex(Hold, 'version', pb.price, self.d, 'planned', 'curve', 150, 'issue')
        # Tampered known timestamp after lock fails even on planned/curve.
        late = deepcopy(self.d)
        late['known']['curve'] = '2030-12-18T12:01Z'
        self.assertRaisesRegex(Hold, 'future input', pb.price, late, 'planned', 'curve', 200, 'issue')
        # Tampered signed components fail reproduction check.
        bad_signed = deepcopy(self.d)
        bad_signed['signed'] = [360000, 119000]
        self.assertRaisesRegex(Hold, 'signed components', pb.price, bad_signed, 'planned', 'curve', 200, 'issue')
        # Paid rates cannot be combined with planned volumes or missing quote on active month.
        self.assertRaisesRegex(Hold, 'paid exposure', pb.price, self.d, 'planned', 'paid', 200, 'diagnosis')
        bad_paid = deepcopy(self.d)
        bad_paid['paid'] = [None, None, 800]
        self.assertRaisesRegex(Hold, 'paid exposure', pb.price, bad_paid, 'delivered', 'paid', 200, 'diagnosis')

    def test_p22_rival_delivery_and_name_swap(self):
        # [1, 3, 4] has 4 counters (1 in Jan, 1 in Feb, 2 in Mar): 160k at plan rates, 210k at observed.
        alt = deepcopy(self.d)
        alt['delivered'] = [1, 3, 4]
        self.assertEqual(pb.price(alt, 'delivered', 'curve', 200)['nii'], 160000)
        self.assertEqual(pb.price(alt, 'delivered', 'observed', 200)['nii'], 210000)
        # Swapping customer A and B ([3, 2, 3]) matches totals but changes named customer keys in Feb.
        swapped = deepcopy(self.d)
        swapped['delivered'] = [3, 2, 3]
        orig_row2 = pb.price(self.d, 'delivered', 'observed', 200)['rows'][1]
        swap_row2 = pb.price(swapped, 'delivered', 'observed', 200)['rows'][1]
        self.assertEqual((orig_row2['income'], orig_row2['cost']), (swap_row2['income'], swap_row2['cost']))
        self.assertEqual((orig_row2['keys'], swap_row2['keys']), (['A'], ['B']))


if __name__ == '__main__':
    unittest.main()
