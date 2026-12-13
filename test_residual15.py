"""Unit and negative tests for Chapter 15 residual diagnosis and Exam 3 boundary case."""
import unittest
from copy import deepcopy
from fractions import Fraction as F
import residual_diag as rd
from desk import Hold


class ResidualDiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.d = rd.read_breaks()

    def test_six_detectors_exact(self):
        six = rd.detect_six(self.d['six_detectors'])
        # Calendar Feb (28/365 - 1/12) * 7.2m is negative; Mar (31/365 - 1/12) * 7.2m is positive!
        self.assertLess(six['calendar_feb'], 0)
        self.assertGreater(six['calendar_mar'], 0)
        self.assertEqual(six['mapping_reclass'], F(-156250, 3))  # -£52,083.33
        self.assertEqual(six['rate_curve_shift'], F(50000))
        self.assertEqual(six['prepayment_drag'], F(-150000))
        self.assertEqual(six['override_gap'], F(15000))

    def test_unresolved_until_discriminated(self):
        u = rd.discriminate_residual(-30000)
        self.assertEqual(u['status'], 'UNRESOLVED')
        self.assertEqual(u['allocated']['unresolved'], F(-30000))

        rc = rd.discriminate_residual(-30000, 0, -30, 0)
        self.assertEqual(rc['status'], 'RESOLVED_RATE_CURVE')
        self.assertEqual(rc['allocated']['rate_curve'], F(-30000))

        bk = rd.discriminate_residual(-30000, -6, 0, 0)
        self.assertEqual(bk['status'], 'RESOLVED_BOOKING')
        self.assertEqual(bk['allocated']['booking'], F(-30000))

        cmpd = rd.discriminate_residual(-30000, -3, -15, 0)
        self.assertEqual(cmpd['status'], 'COMPOUND_RESOLVED')
        self.assertEqual((cmpd['allocated']['booking'], cmpd['allocated']['rate_curve']), (F(-15000), F(-15000)))

        dis = rd.discriminate_residual(-30000, 0, -30, -5000)
        self.assertEqual(dis['status'], 'DISCONFIRMED')

    def test_ledger_conservation_and_counterfactual_guards(self):
        s = rd.ledger_summary(self.d['break_ledger_entries'], -166600)
        self.assertEqual(s['total'], F(-166600))
        self.assertFalse(s['closable'])  # unresolved bucket = -30,000 blocks closure

        bad_total = deepcopy(self.d['break_ledger_entries'])
        self.assertRaisesRegex(Hold, 'conservation', rd.ledger_summary, bad_total, -160000)

        no_cf = deepcopy(self.d['break_ledger_entries'])
        no_cf[0]['counterfactual'] = ''
        self.assertRaisesRegex(Hold, 'counterfactual', rd.ledger_summary, no_cf, -166600)

        bad_bucket = deepcopy(self.d['break_ledger_entries'])
        bad_bucket[0]['bucket'] = 'misc'
        self.assertRaisesRegex(Hold, 'unknown bucket', rd.ledger_summary, bad_bucket, -166600)

    def test_exam3_boundary_failure(self):
        e = rd.exam3_boundary_compare()
        # Exact daily stepped: 14 days @ £100m*500bp/365 + 15 days @ £80m*400bp/365 = (700m + 480m)/365 * 100 = 118,000,000/365 = 23,600,000/73
        self.assertEqual(e['exact_gbp'], F(23600000, 73))
        # Naive avg balance drops below £100m threshold -> prices ALL 29 days at 400 bp, missing £100m*100bp*14/365 = £14,000,000/365 = £2,800,000/73!
        self.assertEqual(e['avg_proxy_error'], -F(2800000, 73))
        # When paydown_m=0 (no crossing), naive avg proxy has zero error!
        self.assertEqual(rd.exam3_boundary_compare(paydown_m=0)['avg_proxy_error'], F(0))


if __name__ == '__main__':
    unittest.main()
