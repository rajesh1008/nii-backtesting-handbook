"""Chapter 23: Fixes and retests — freezing challenger logic before holdout, separating mapping repair /
recalibration / redevelopment, prospective shadow-run gates, and rollback triggers."""
from fractions import Fraction as F
import json
from desk import require, Hold


def evaluate_retest(challenger_frozen_utc, holdout_rows, fail_threshold_mae=F(8000), max_single_miss=F(15000)):
    """Verify challenger fix strictly on untouched prospective origins after freeze timestamp.
    Rejects any holdout origin preceding the challenger freeze."""
    require(len(holdout_rows) > 0, 'holdout rows')
    inc_errs, chl_errs = [], []
    for r in holdout_rows:
        require(r['origin_utc'] > challenger_frozen_utc, 'lookahead: origin predates challenger freeze')
        inc_errs.append(abs(F(r['actual']) - F(r['incumbent'])))
        chl_errs.append(abs(F(r['actual']) - F(r['challenger'])))
    inc_mae = sum(inc_errs) / len(inc_errs)
    chl_mae = sum(chl_errs) / len(chl_errs)
    worst_chl = max(chl_errs)
    rollback = (chl_mae > fail_threshold_mae) or (worst_chl > max_single_miss)
    improved = chl_mae < inc_mae
    decision = 'ROLLBACK_OR_HOLD' if (rollback or not improved) else 'APPROVE_PROSPECTIVE_CLOSURE'
    return dict(
        n_origins=len(holdout_rows),
        incumbent_mae=inc_mae,
        challenger_mae=chl_mae,
        worst_challenger_miss=worst_chl,
        rollback_triggered=rollback,
        decision=decision,
    )


def run():
    freeze = '2031-05-01T12:00Z'
    # Clean prospective shadow run (June-September 2031): challenger beats incumbent and passes both gates
    clean_holdout = [
        dict(origin_utc='2031-05-25T12:00Z', actual=200000, incumbent=214000, challenger=205000),
        dict(origin_utc='2031-06-25T12:00Z', actual=210000, incumbent=222000, challenger=204000),
        dict(origin_utc='2031-07-25T12:00Z', actual=205000, incumbent=219000, challenger=209000),
        dict(origin_utc='2031-08-25T12:00Z', actual=215000, incumbent=229000, challenger=210000),
    ]
    # Single severe miss triggers rollback even though average MAE looks acceptable!
    tail_breach = [
        dict(origin_utc='2031-05-25T12:00Z', actual=200000, incumbent=214000, challenger=201000),
        dict(origin_utc='2031-06-25T12:00Z', actual=210000, incumbent=222000, challenger=211000),
        dict(origin_utc='2031-07-25T12:00Z', actual=205000, incumbent=219000, challenger=206000),
        dict(origin_utc='2031-08-25T12:00Z', actual=215000, incumbent=229000, challenger=235000),  # 20k > 15k cap!
    ]
    return dict(
        clean_shadow=evaluate_retest(freeze, clean_holdout),
        tail_rollback=evaluate_retest(freeze, tail_breach),
    )


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
