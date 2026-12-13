"""Unit and negative tests for Part 4 (Chapters 16–20)."""
import unittest
from fractions import Fraction as F
import metrics16 as m16, horizon17 as h17, coverage18 as c18, inference19 as i19, comparison20 as c20
from desk import Hold


class Part4Tests(unittest.TestCase):
    def test_ch16_metrics_and_switch(self):
        out = m16.run()
        # MAE reversal: B (5/2) beats A (3); RMSE reversal: A (3.0) beats B (5.0)
        self.assertEqual(out['reversal']['A']['mae'], '3')
        self.assertEqual(out['reversal']['B']['mae'], '5/2')
        self.assertLess(out['reversal']['A']['rmse'], out['reversal']['B']['rmse'])
        self.assertIn('zero actual', out['near_zero']['mape_with_zero'])
        # Switch point at w=2 -> exact tie 10/3 vs 10/3
        self.assertEqual(out['asymmetric_switch']['grid']['2']['C'], out['asymmetric_switch']['grid']['2']['V'])
        self.assertEqual(out['asymmetric_switch']['grid']['2']['C'], '10/3')

    def test_ch17_unequal_horizon_pooling_reversal(self):
        out = h17.run()
        # Full paired: X beats Y overall (8.5 vs 11.5) and at both h=1 (3 vs 5) and h=3 (14 vs 18)
        self.assertEqual(out['full_paired']['paired_overall']['X'], F(17, 2))
        self.assertEqual(out['full_paired']['paired_overall']['Y'], F(23, 2))
        # When Y drops h=3, naive unpaired pooled says Y=5 beats X=8.5 (REVERSAL!),
        # while strict paired intersection still shows X=3 beats Y=5!
        d = out['y_dropped_h3']
        self.assertLess(d['naive_unpaired_pooled']['Y'], d['naive_unpaired_pooled']['X'])
        self.assertLess(d['paired_overall']['X'], d['paired_overall']['Y'])

    def test_ch18_interval_score_and_regime_clustering(self):
        out = c18.run()
        # Narrow hits 80% unconditionally, 0% in hike regime!
        self.assertEqual(out['narrow']['coverage'], F(4, 5))
        self.assertEqual(out['narrow']['by_regime']['hike']['coverage'], F(0))
        # Calibrated beats both narrow (40) and wide (80) on mean interval score (24)!
        self.assertEqual(out['narrow']['mean_interval_score'], F(40))
        self.assertEqual(out['wide']['mean_interval_score'], F(80))
        self.assertEqual(out['calibrated']['mean_interval_score'], F(24))

    def test_ch19_hac_and_block_bootstrap_widen_se(self):
        out = i19.run()
        dm = out['overlapping_12']
        # Under positive serial persistence, HAC SE and block-bootstrap SE strictly exceed naive SE!
        self.assertGreater(dm['se_hac'], dm['se_naive'])
        self.assertGreater(out['block_bootstrap_se_b3'], dm['se_naive'])
        self.assertLess(abs(dm['t_hac']), abs(dm['t_naive']))

    def test_ch20_equal_info_and_confirmation_reversal(self):
        out = c20.run()
        self.assertEqual(out['comparison']['val_mae_A'], '2')
        self.assertEqual(out['comparison']['val_mae_B'], '4')
        self.assertEqual(out['comparison']['conf_mae_A'], '6')
        self.assertEqual(out['comparison']['conf_mae_B'], '3')
        self.assertRaisesRegex(Hold, 'unequal information', c20.enforce_equal_info,
                               '2030-01-25T12:01Z', '2030-01-25T11:00Z', '2030-01-25T12:00Z')


if __name__ == '__main__':
    unittest.main()
