"""Chapter 28: Unseen rate regime — origin-causal regime classification (rising, falling, near-floor
defined strictly without future outcomes), sample-size sufficiency check, and stress sensitivity."""
from fractions import Fraction as F
import json
from desk import require, Hold


def classify_regime_causal(prev_rate_bp, curr_rate_bp, floor_band_bp=50):
    """Define rate regime strictly from origin-available current and lagged policy rates (zero lookahead)."""
    if curr_rate_bp <= floor_band_bp:
        return 'near_floor'
    if curr_rate_bp > prev_rate_bp:
        return 'rising'
    if curr_rate_bp < prev_rate_bp:
        return 'falling'
    return 'flat'


def regime_holdout_audit(observations, min_independent_origins=12):
    """Group errors by origin-causal regime and flag regimes with insufficient sample power."""
    buckets = {}
    for obs in observations:
        reg = classify_regime_causal(obs['prev_bp'], obs['curr_bp'])
        err = abs(F(obs['actual']) - F(obs['forecast']))
        buckets.setdefault(reg, []).append(err)
    report = {}
    for reg, errs in buckets.items():
        n = len(errs)
        report[reg] = dict(
            n=n,
            mae=sum(errs) / n,
            statistically_sufficient=(n >= min_independent_origins),
            verdict='SUFFICIENT_FOR_INFERENCE' if n >= min_independent_origins else 'INSUFFICIENT_SAMPLE_USE_SEPARATE_STRESS',
        )
    return report


def run():
    # 15 calm/rising origins with tight £4k errors, only 2 near-floor origins with £28k errors!
    obs = [dict(prev_bp=300, curr_bp=350, forecast=200000, actual=204000) for _ in range(15)]
    obs += [
        dict(prev_bp=100, curr_bp=25, forecast=150000, actual=122000),
        dict(prev_bp=25,  curr_bp=10, forecast=140000, actual=112000),
    ]
    return regime_holdout_audit(obs)


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
