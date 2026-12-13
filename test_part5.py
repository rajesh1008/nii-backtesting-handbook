"""Unit and negative tests for Part 5 (Chapters 21–25)."""
import unittest
from fractions import Fraction as F
import workflow21 as w21, challenge22 as c22, retest23 as r23, agent_triage24 as a24, capacity25 as k25
from desk import Hold


class Part5Tests(unittest.TestCase):
    def test_ch21_intake_vs_closure(self):
        out = w21.run()
        self.assertTrue(out['at_intake']['ready_to_investigate'])
        self.assertFalse(out['at_intake']['ready_to_close'])
        self.assertEqual(len(out['at_intake']['closure_gaps']), 3)
        self.assertTrue(out['at_closure']['ready_to_close'])

    def test_ch22_reinstate_exclusions(self):
        out = c22.run()
        self.assertEqual(out['mae_reinstated'], F(12000))
        self.assertEqual(out['mae_posthoc'], F(6000))
        self.assertFalse(out['policy_pass_reinstated'])
        self.assertTrue(out['policy_pass_posthoc'])

    def test_ch23_prospective_freeze_and_rollback(self):
        out = r23.run()
        self.assertEqual(out['clean_shadow']['decision'], 'APPROVE_PROSPECTIVE_CLOSURE')
        self.assertEqual(out['tail_rollback']['decision'], 'ROLLBACK_OR_HOLD')
        self.assertTrue(out['tail_rollback']['rollback_triggered'])
        # Origin before freeze must raise Hold
        self.assertRaisesRegex(Hold, 'lookahead', r23.evaluate_retest, '2031-05-01T12:00Z',
                               [dict(origin_utc='2031-04-25T12:00Z', actual=100, incumbent=110, challenger=102)])

    def test_ch24_corpus_filter_validator_and_pass_metrics(self):
        out = a24.run()
        self.assertEqual(out['retrieved_doc_ids'], ['POL-2031-CURR', 'NUM-2031-04'])
        self.assertEqual(out['rules_accuracy'], F(1))
        self.assertEqual(out['llm_eval']['pass_at_k'], F(1))
        self.assertEqual(out['llm_eval']['pass_pow_k'], F(2, 5))
        # Semantic validator rejects auto-close and informal-only citation
        bad = dict(case_id='C1', business_date='2031-04-30', known_at='2031-05-05T10:00Z', perimeter='D',
                   role='assistant', task_type='triage', unit='GBP', evidence_refs=['NOTE-CONTRADICT'],
                   outcome='PROPOSE_MODEL', reason='email said so', alternative_tested='none',
                   next_step='REVIEW', receipt='R1')
        self.assertRaisesRegex(Hold, 'unsupported', a24.validate_tool_call, bad)
        bad2 = dict(bad, evidence_refs=['NUM-2031-04'], next_step='AUTO_CLOSE')
        self.assertRaisesRegex(Hold, 'auto-close', a24.validate_tool_call, bad2)

    def test_ch25_reopen_amplification_and_staffing(self):
        out = k25.run()
        # 40 arrivals at 20% reopen -> 50 effective cases (10 reopened!), exceeding 40h budget
        self.assertEqual(out['tight_threshold']['effective_cases'], F(50))
        self.assertEqual(out['tight_threshold']['reopened_cases'], F(10))
        self.assertTrue(out['tight_threshold']['overloaded'])
        # Loose threshold avoids overload (22.5h <= 40h) but 2 missed breaks cost £100,000!
        self.assertFalse(out['loose_threshold']['overloaded'])
        self.assertEqual(out['loose_threshold']['missed_break_cost_gbp'], F(100000))
        # At 50% exception rate, assisted route crosses 1 reviewer (56h -> 2 reviewers!)
        self.assertEqual(out['routes_20pct_exc']['assisted']['staff'], 1)
        self.assertEqual(out['routes_50pct_exc']['assisted']['staff'], 2)


if __name__ == '__main__':
    unittest.main()
