"""Chapter 18: Uncertainty and coverage — empirical coverage by horizon, Winkler/Gneiting interval
score, regime clustering failure (80% unconditional coverage failing 100% during a rate shock),
and narrow-vs-wide interval diagnostics. Exact rational arithmetic."""
from fractions import Fraction as F
import json
from desk import require, Hold


def interval_score(y, lo, hi, alpha=F(1, 5)):
    """Proper scoring rule for (1 - alpha) central prediction interval [lo, hi]. Exact Fraction."""
    fy, fl, fh, fa = F(y), F(lo), F(hi), F(alpha)
    require(fl <= fh and 0 < fa < 1, 'interval bounds')
    width = fh - fl
    penalty = F(0)
    if fy < fl:
        penalty = (F(2) / fa) * (fl - fy)
    elif fy > fh:
        penalty = (F(2) / fa) * (fy - fh)
    return width + penalty


def evaluate_intervals(records, alpha=F(1, 5)):
    """Evaluate unconditional coverage, regime-split coverage, mean width, and mean interval score."""
    require(len(records) > 0, 'records')
    hits = 0
    widths = []
    scores = []
    by_regime = {}
    for rec in records:
        y, lo, hi, reg = F(rec['y']), F(rec['lo']), F(rec['hi']), rec['regime']
        inside = lo <= y <= hi
        hits += int(inside)
        w = hi - lo
        sc = interval_score(y, lo, hi, alpha)
        widths.append(w)
        scores.append(sc)
        st = by_regime.setdefault(reg, [0, 0, F(0)])
        st[0] += int(inside)
        st[1] += 1
        st[2] += sc
    return dict(
        n=len(records),
        coverage=F(hits, len(records)),
        mean_width=sum(widths) / len(widths),
        mean_interval_score=sum(scores) / len(scores),
        by_regime={k: dict(hits=v[0], n=v[1], coverage=F(v[0], v[1]), mean_score=v[2] / v[1]) for k, v in by_regime.items()},
    )


def run():
    # 10 monthly observations: 8 calm months (y=100), 2 hiking-shock months (y=80)
    # Model N (narrow, width 10, [95, 105]): hits all 8 calm (80% overall!), misses BOTH shock months by 15 -> huge penalty!
    # Model W (excessively wide, width 80, [60, 140]): 100% coverage, zero penalty, terrible width score = 80!
    # Model C (calibrated regime-aware, width 20 calm [90, 110], width 40 shock [75, 115]): 100% coverage, score 24!
    actuals = [('calm', 100)] * 8 + [('hike', 80)] * 2
    narrow = [dict(regime=r, y=y, lo=95, hi=105) for r, y in actuals]
    wide = [dict(regime=r, y=y, lo=60, hi=140) for r, y in actuals]
    calibrated = [dict(regime=r, y=y, lo=90 if r == 'calm' else 75, hi=110 if r == 'calm' else 115) for r, y in actuals]
    return dict(
        narrow=evaluate_intervals(narrow),
        wide=evaluate_intervals(wide),
        calibrated=evaluate_intervals(calibrated),
    )


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
