"""Chapter 29: Post-remediation lookback — frozen original, corrected-data run, changed-model run,
interaction attribution, and immutable original score preservation."""
from fractions import Fraction as F
import json
from desk import require, Hold


def lookback_attribution(actual, frozen_orig, data_fixed, model_fixed, both_fixed):
    """Decompose retrospective improvement without altering frozen_orig historical score."""
    y, f0, fd, fm, fb = map(F, (actual, frozen_orig, data_fixed, model_fixed, both_fixed))
    orig_err = abs(y - f0)
    data_err = abs(y - fd)
    model_err = abs(y - fm)
    both_err = abs(y - fb)

    total_improvement = orig_err - both_err
    data_alone = orig_err - data_err
    model_alone = orig_err - model_err
    interaction = total_improvement - data_alone - model_alone
    return dict(
        immutable_original_error=orig_err,
        data_fixed_error=data_err,
        model_fixed_error=model_err,
        both_fixed_error=both_err,
        total_improvement=total_improvement,
        data_alone=data_alone,
        model_alone=model_alone,
        interaction=interaction,
        prospective_gate_required=True,
    )


def run():
    # Actual 200k; frozen original 120k (err 80k); data-fixed 160k (err 40k, +40k improvement);
    # model-fixed 150k (err 50k, +30k improvement); both-fixed 195k (err 5k, +75k total -> interaction +5k!)
    return lookback_attribution(200000, 120000, 160000, 150000, 195000)


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
