"""Chapter 21: Investigation workflow — tracing a failed tolerance via target period and model vintage
to product, assumption version, and signed journal lines; separating intake-to-investigate vs closure evidence."""
from fractions import Fraction as F
import json
from desk import require, Hold


def trace_exception(break_rec, ledger_lines, assumption_registry, model_registry):
    """Link a failed segment tolerance to exact ledger lines, assumption version, and model vintage.
    Distinguishes minimal investigation evidence from full closure evidence."""
    require(break_rec['tolerance_gbp'] > 0, 'tolerance')
    err = F(break_rec['actual_gbp']) - F(break_rec['forecast_gbp'])
    breached = abs(err) > F(break_rec['tolerance_gbp'])

    matched_lines = [
        r for r in ledger_lines
        if r['period'] == break_rec['period'] and r['product'] == break_rec['product']
        and r['release'] == break_rec['release']
    ]
    require(len(matched_lines) > 0, 'unlinked ledger lines')
    ledger_sum = sum(F(r['signed_gbp']) for r in matched_lines)
    require(ledger_sum == F(break_rec['actual_gbp']), 'ledger control tie')

    model_meta = model_registry.get(break_rec['model_version'])
    assump_meta = assumption_registry.get(break_rec['assumption_version'])
    require(model_meta is not None and assump_meta is not None, 'missing vintage metadata')

    # Closure requires: (1) independent replay hash, (2) owner sign-off != model owner, (3) counterfactual recorded
    closure_gaps = []
    if not break_rec.get('independent_replay_hash'):
        closure_gaps.append('missing independent replay receipt')
    if not break_rec.get('validator_signoff') or break_rec.get('validator_signoff') == model_meta['owner']:
        closure_gaps.append('missing independent validator sign-off')
    if not break_rec.get('counterfactual'):
        closure_gaps.append('missing falsifiable counterfactual')

    return dict(
        case_id=break_rec['case_id'],
        signed_error=err,
        breached=breached,
        linked_journal_ids=[r['entry_id'] for r in matched_lines],
        ledger_tie_gbp=ledger_sum,
        model_vintage=model_meta,
        assumption_vintage=assump_meta,
        ready_to_investigate=True,
        ready_to_close=(len(closure_gaps) == 0),
        closure_gaps=closure_gaps,
    )


def run():
    ledger = [
        dict(entry_id='J2101', period='2031-04', product='Savings', release='C', signed_gbp=-240000),
        dict(entry_id='J2102', period='2031-04', product='Savings', release='C', signed_gbp=-45000),
    ]
    models = {'M-DEP-4.2': dict(owner='Behaviour Modeller', frozen_at='2031-03-25T12:00Z')}
    assumps = {'A-BETA-09': dict(owner='Pricing Desk', approved_at='2031-03-24T16:00Z')}
    intake = dict(
        case_id='INV-21-01', period='2031-04', product='Savings', release='C',
        forecast_gbp=-250000, actual_gbp=-285000, tolerance_gbp=20000,
        model_version='M-DEP-4.2', assumption_version='A-BETA-09',
        independent_replay_hash=None, validator_signoff='Behaviour Modeller', counterfactual=None,
    )
    closed = dict(
        intake,
        independent_replay_hash='sha256:9f84b2', validator_signoff='Validation Chair',
        counterfactual='Rate-beta frozen at 0.50 leaves £15k residual under verified pass-through',
    )
    return dict(
        at_intake=trace_exception(intake, ledger, assumps, models),
        at_closure=trace_exception(closed, ledger, assumps, models),
    )


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
