"""Unit and negative tests for Part 6 (Chapters 26–30)."""
import unittest
from fractions import Fraction as F
import benign26 as b26, perimeter27 as p27, regime28 as r28, lookback29 as l29, capstone30 as c30


class Part6Tests(unittest.TestCase):
    def test_ch26_benign_close_trap(self):
        out = b26.run()
        self.assertFalse(out['calm']['dual_gate_escalates'])
        self.assertEqual(out['trap']['net_error'], F(0))
        self.assertEqual(out['trap']['l1_norm'], F(80000))
        self.assertEqual(out['trap']['matched_offset'], F(40000))
        self.assertFalse(out['trap']['aggregate_only_escalates'])
        self.assertTrue(out['trap']['dual_gate_escalates'])
        self.assertTrue(out['trap']['hidden_break'])

    def test_ch27_perimeter_bridge(self):
        out = p27.run()
        self.assertEqual(out['reported_error'], F(30000))
        self.assertEqual(out['like_for_like_error'], F(-60000))
        self.assertEqual(out['perimeter_effect'], F(90000))
        self.assertTrue(out['reconciliation_ok'])
        self.assertEqual(out['reported_err_per_m'], F(24))
        self.assertEqual(out['lfl_err_per_m'], F(-60))

    def test_ch28_causal_regime_sufficiency(self):
        out = r28.run()
        self.assertTrue(out['rising']['statistically_sufficient'])
        self.assertEqual(out['rising']['mae'], F(4000))
        self.assertFalse(out['near_floor']['statistically_sufficient'])
        self.assertEqual(out['near_floor']['n'], 2)
        self.assertEqual(out['near_floor']['mae'], F(28000))

    def test_ch29_lookback_attribution(self):
        out = l29.run()
        self.assertEqual(out['immutable_original_error'], F(80000))
        self.assertEqual(out['data_alone'], F(40000))
        self.assertEqual(out['model_alone'], F(30000))
        self.assertEqual(out['interaction'], F(5000))
        self.assertEqual(out['data_alone'] + out['model_alone'] + out['interaction'], out['total_improvement'])
        self.assertTrue(out['prospective_gate_required'])

    def test_ch30_capstone_twelve_origins(self):
        out = c30.run()
        self.assertEqual(out['origins'], 12)
        # h1 first release: 7 months @ 4k, m=7 @ |45k-4k|=41k, 4 months @ 18k -> sum = 28k+41k+72k = 141k -> 141k/12 = 11,750
        self.assertEqual(out['immutable_first_release_mae']['h1'], F(11750))
        # Stripping m=7 intervention (+45k): 8 months @ 4k + 4 months @ 18k = 104k -> 104k/12 = 26,000/3
        self.assertEqual(out['h1_diagnostic_ex_intervention_mae'], F(26000, 3))
        # Restated m=10 (+12k shifts -18k to -6k): sum drops by 12k -> 129k/12 = 10,750
        self.assertEqual(out['h1_restated_mae'], F(10750))


if __name__ == '__main__':
    unittest.main()
