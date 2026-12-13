"""Unit and negative tests for Chapter 14.4-14.17 commercial plan effects."""
import unittest
from fractions import Fraction as F
import plan_effects as pe, plan_bridge as pb
from desk import Hold


class PlanEffectsTests(unittest.TestCase):
    def setUp(self):
        self.d14 = pe.read_ch14()
        self.p22 = pb.read()

    def test_four_causal_classifications_preserve_original_score(self):
        out = {x['id']: x for x in [pe.classify_authority(c) for c in self.d14['causal_cases']]}
        self.assertEqual(out['customer_delay']['classification'], 'customer_delay')
        self.assertEqual(out['strategy_change']['classification'], 'post_issue_strategy_change')
        self.assertEqual(out['undelivered_schedule']['classification'], 'pre_lock_authorised_undelivered')
        self.assertEqual(out['retrospective_story']['classification'], 'unauthorised_retrospective')
        # Original issued score stays -10,000 across ALL four histories.
        for item in out.values():
            self.assertEqual(item['issued_nii'], 240000)
            self.assertEqual(item['original_score'], -10000)
        # Only pre-lock authorised schedule changes policy replay from 240k -> 160k (and raises handover_exception).
        self.assertEqual(out['undelivered_schedule']['policy_replay_plan_rates'], 160000)
        self.assertTrue(out['undelivered_schedule']['handover_exception'])
        self.assertEqual(out['strategy_change']['policy_replay_plan_rates'], 240000)
        self.assertEqual(out['retrospective_story']['policy_replay_plan_rates'], 240000)

    def test_causal_insufficient_evidence_holds(self):
        blank = dict(id='blank', schedule=[2, 3, 3], credit_ready=None, customer_request=None,
                     committee_approved=None, service_received=None)
        self.assertRaisesRegex(Hold, 'insufficient', pe.classify_authority, blank)

    def test_fees_and_perimeter(self):
        f = pe.fee_perimeter(self.p22['delivered'], self.p22['planned'])
        self.assertEqual(f['undrawn_months'], 2)
        self.assertEqual(f['commitment_income'], F(6000))
        self.assertEqual(f['standby_cost'], F(3000))
        self.assertEqual(f['net_fee_offset'], F(3000))
        # On-time delivery generates zero undrawn fees.
        self.assertEqual(pe.fee_perimeter([1, 2, 3], [1, 2, 3])['net_fee_offset'], F(0))

    def test_balance_sheet_views_srp98(self):
        v = pe.balance_sheet_views(self.d14, self.p22)
        # Existing back book: Jan 24m@300bp=60k, Feb 12m@300bp=30k, Mar 0 -> runoff 90k
        self.assertEqual(v['runoff_total'], F(90000))
        # Constant BS replacement: Feb 12m@400bp=40k, Mar 24m@400bp=80k -> +120k -> 210k
        self.assertEqual(v['constant_total'], F(210000))
        # Dynamic plan: 90k + 240k = 330k
        self.assertEqual(v['dynamic_total'], F(330000))

    def test_concession_vs_delay(self):
        c = pe.concession_bridge(self.p22, [1, 2, 3], {'A': -50, 'B': -50})
        self.assertEqual(c['base_nii'], 320000)
        self.assertEqual(c['concession_effect'], -25000)
        self.assertEqual(c['conceded_nii'], 295000)

    def test_reforecast_f2(self):
        r = pe.reforecast_f2(self.p22)
        self.assertEqual(r['f1_nii'], 240000)
        self.assertEqual(r['f1_score'], -10000)
        self.assertEqual(r['f2_nii'], 200000)
        self.assertEqual(r['f2_score'], 30000)
        self.assertEqual(r['revision_f2_minus_f1'], -40000)

    def test_pipeline_convexity(self):
        p = pe.pipeline_convexity()
        self.assertEqual(p['states'], 16)
        self.assertEqual(p['expected_volume_m'], F(36))
        # At 4 deals all converting (prob (3/4)^4 = 81/256), 12m overflows cap 36m by 12m at +250bp for 3m = £75,000 penalty!
        # Expected overstatement = (81/256) * 75,000 = 6,075,000 / 256 = 1,518,750 / 64 = 759,375 / 32 = £23,730.46875
        self.assertEqual(p['overstatement'], F(81, 256) * F(75000))
        self.assertEqual(p['shortcut_nii'], F(360000))
        # Unlimited cap (48m): zero overstatement.
        self.assertEqual(pe.pipeline_convexity(cap_m=48)['overstatement'], F(0))

    def test_crossborder_sign_reversal(self):
        cb = pe.crossborder_bridge(self.d14)
        # Alder local crowns: planned [1,2] -> 5 counters * 24m * 350bp/12 = 350k crowns;
        # delivered [2,3] -> 3 counters (Feb 1@400bp=80k, Mar 2@450bp=180k) = 260k crowns -> local score -90k crowns!
        self.assertEqual(cb['alder_crowns']['pp'], F(350000))
        self.assertEqual(cb['alder_crowns']['dr'], F(260000))
        self.assertEqual(cb['alder_crowns']['score'], F(-90000))
        # Constant-FX GBP (50p): 175k plan vs 130k actual -> -45k GBP!
        self.assertEqual(cb['alder_gbp_constant_fx']['score'], F(-45000))
        # Reported GBP (55p Feb, 60p Mar): 80k*0.55 + 180k*0.60 = 44k + 108k = 152k -> FX translation +22k!
        self.assertEqual(cb['alder_gbp_reported'], F(152000))
        self.assertEqual(cb['alder_fx_translation'], F(22000))
        self.assertEqual(cb['alder_reported_score'], F(-23000))

    def test_specialist_overhedge(self):
        sp = pe.specialist_overhedge(self.d14)
        # Planned: 6 tranches of 16m @ (750-300)=450bp/12 -> each tranche-month = £60k -> 360k.
        # Actual: Feb misses 1 tranche (16m parked in 200bp cash vs 300bp locked funding = -13,333.33 net carry,
        # vs planned +60k -> total drop -73,333.33 = -220,000/3).
        self.assertEqual(sp['planned_total'], F(360000))
        self.assertEqual(sp['actual_locked_total'], F(860000, 3))
        self.assertEqual(sp['matched_actual_total'], F(300000))
        self.assertEqual(sp['overhedge_drag'], F(-40000, 3))

    def test_moor_transfer(self):
        m = pe.moor_transfer(self.d14)
        # Planned [1,1,2,3]: monthly vols 20, 30, 40 (month 3 overflows 30m cap by 10m @ 340bp).
        self.assertEqual(m['score'], m['volume'] + m['market_on_plan'] + m['joint'] + m['concession_effect'])
        # Customer B starts in month 2 (2 months: Feb, Mar) with -50 bp on £10m = -£4,166.67 * 2 = -£25,000/3
        self.assertEqual(m['concession_effect'], F(-25000, 3))

    def test_sql_audit_separates_leaky_and_eligible(self):
        res = pe.sql_audit()
        self.assertEqual(res['leaky'], [('RETRO', 'unauthorised', 4)])
        self.assertEqual(res['eligible_at_lock'], [('V1', 'approved', 6)])


if __name__ == '__main__':
    unittest.main()
