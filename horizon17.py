"""Chapter 17: Horizon and segments — paired horizon/product cohorts, macro vs exposure-weighted
scores, and unequal-horizon pooling bias (how dropping hard long-horizon rows reverses rankings)."""
from fractions import Fraction as F
import json
from desk import require, Hold


def paired_panel():
    """Eight origin-target-segment rows across horizons h=1 and h=3, two models X and Y.
    Model X beats Y at BOTH h=1 AND h=3 individually, yet if Y drops its two worst h=3 rows
    and someone pools unpaired rows, Y falsely appears better!"""
    return [
        # (id, horizon, segment, exposure_m, actual, pred_X, pred_Y)
        ('R1', 1, 'Retail',    80, 200, 198, 196),  # |eX|=2,  |eY|=4
        ('R2', 1, 'Retail',    80, 205, 203, 201),  # |eX|=2,  |eY|=4
        ('R3', 1, 'Corporate', 20, 100,  96,  94),  # |eX|=4,  |eY|=6
        ('R4', 1, 'Corporate', 20, 102,  98,  96),  # |eX|=4,  |eY|=6
        ('R5', 3, 'Retail',    80, 210, 198, 194),  # |eX|=12, |eY|=16
        ('R6', 3, 'Retail',    80, 215, 203, 199),  # |eX|=12, |eY|=16
        ('R7', 3, 'Corporate', 20, 110,  94,  90),  # |eX|=16, |eY|=20
        ('R8', 3, 'Corporate', 20, 112,  96,  92),  # |eX|=16, |eY|=20
    ]


def score_cohorts(rows, drop_y_ids=()):
    """Compute strict paired comparison vs naive unpaired pooled comparison, plus macro & exposure-weighted scores."""
    require(len(rows) > 0, 'rows')
    drop_set = set(drop_y_ids)
    # Naive unpaired pooled MAE (BAD PRACTICE when drop_y_ids is non-empty!)
    x_all = [abs(F(a) - F(px)) for _, _, _, _, a, px, _ in rows]
    y_avail = [abs(F(a) - F(py)) for rid, _, _, _, a, _, py in rows if rid not in drop_set]
    naive_pooled = dict(X=sum(x_all) / len(x_all), Y=sum(y_avail) / len(y_avail), nX=len(x_all), nY=len(y_avail))

    # Strict paired cohort (intersection of available keys)
    paired = [r for r in rows if r[0] not in drop_set]
    require(len(paired) > 0, 'empty intersection')
    by_h = {}
    for h in sorted({r[1] for r in paired}):
        sub = [r for r in paired if r[1] == h]
        by_h[h] = dict(
            n=len(sub),
            X=sum(abs(F(r[4]) - F(r[5])) for r in sub) / len(sub),
            Y=sum(abs(F(r[4]) - F(r[6])) for r in sub) / len(sub),
        )
    # Macro (equal weight per segment) vs Exposure-weighted across segments on full paired rows
    segs = sorted({r[2] for r in paired})
    seg_scores = {}
    for s in segs:
        sub = [r for r in paired if r[2] == s]
        seg_scores[s] = dict(
            X=sum(abs(F(r[4]) - F(r[5])) for r in sub) / len(sub),
            Y=sum(abs(F(r[4]) - F(r[6])) for r in sub) / len(sub),
            exposure_m=sum(r[3] for r in sub),
        )
    macro_x = sum(seg_scores[s]['X'] for s in segs) / len(segs)
    macro_y = sum(seg_scores[s]['Y'] for s in segs) / len(segs)
    tot_exp = sum(r[3] for r in paired)
    exp_x = sum(F(r[3]) * abs(F(r[4]) - F(r[5])) for r in paired) / tot_exp
    exp_y = sum(F(r[3]) * abs(F(r[4]) - F(r[6])) for r in paired) / tot_exp

    return dict(
        naive_unpaired_pooled=naive_pooled,
        paired_overall=dict(
            n=len(paired),
            X=sum(abs(F(r[4]) - F(r[5])) for r in paired) / len(paired),
            Y=sum(abs(F(r[4]) - F(r[6])) for r in paired) / len(paired),
        ),
        by_horizon=by_h,
        by_segment=seg_scores,
        macro_segment=dict(X=macro_x, Y=macro_y),
        exposure_weighted=dict(X=exp_x, Y=exp_y),
    )


def run():
    rows = paired_panel()
    full = score_cohorts(rows)
    # If Y drops all four h=3 rows (R5..R8), naive pooled gives Y MAE=5 vs X MAE=8.5 — COMPLETE REVERSAL!
    dropped = score_cohorts(rows, drop_y_ids=('R5', 'R6', 'R7', 'R8'))
    return dict(full_paired=full, y_dropped_h3=dropped)


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
