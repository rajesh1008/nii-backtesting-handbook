"""Chapter 19: Time-series inference — overlapping multi-step forecast loss differentials,
exact MA(h-1) serial correlation, naive vs Newey-West HAC long-run variance vs deterministic
circular block bootstrap, and small-sample power limits."""
from fractions import Fraction as F
import json, math
from desk import require, Hold


def loss_differentials(actuals, pred_a, pred_b, loss='abs'):
    """d_t = L(y_t, A_t) - L(y_t, B_t). Negative d_t favours Model A."""
    require(len(actuals) == len(pred_a) == len(pred_b) >= 2, 'aligned length')
    out = []
    for y, a, b in zip(actuals, pred_a, pred_b):
        ea, eb = F(y) - F(a), F(y) - F(b)
        if loss == 'abs':
            out.append(abs(ea) - abs(eb))
        elif loss == 'sq':
            out.append(ea * ea - eb * eb)
        else:
            raise Hold('unknown loss')
    return out


def naive_se(d):
    """Naive i.i.d. standard error of the sample mean (understates uncertainty under positive autocorrelation)."""
    n = len(d)
    require(n >= 2, 'length')
    mean = sum(d) / n
    var = sum((x - mean) ** 2 for x in d) / (n * (n - 1))
    return mean, math.sqrt(float(var))


def hac_se(d, lag=None):
    """Newey-West Bartlett-weighted long-run variance estimator for mean of d_t."""
    n = len(d)
    require(n >= 2, 'length')
    if lag is None:
        lag = max(1, min(n - 1, int(round(n ** (1 / 3)))))
    mean = sum(d) / n
    centered = [float(x - mean) for x in d]
    gamma0 = sum(c * c for c in centered) / n
    lrv = gamma0
    for k in range(1, lag + 1):
        w = 1.0 - k / (lag + 1.0)
        gammak = sum(centered[t] * centered[t - k] for t in range(k, n)) / n
        lrv += 2.0 * w * gammak
    lrv = max(0.0, lrv)
    return mean, math.sqrt(lrv / n), lrv


def circular_block_bootstrap_se(d, block_len=3):
    """Deterministic exhaustive circular block mean variance (for small n) or exact block-start average SE.
    Computes the exact analytical standard error of a single-stage circular block mean over all n starting blocks."""
    n = len(d)
    require(1 <= block_len <= n, 'block length')
    # Circular blocks B_i of length block_len starting at index i = 0..n-1
    block_means = []
    for i in range(n):
        blk = [d[(i + j) % n] for j in range(block_len)]
        block_means.append(sum(blk) / block_len)
    grand = sum(block_means) / n  # equals mean(d) identically!
    # Resampling K = n / block_len independent circular blocks has variance Var(block_mean) / K
    var_blk = sum((bm - grand) ** 2 for bm in block_means) / n
    k_blocks = F(n, block_len)
    se = math.sqrt(float(var_blk / k_blocks))
    return grand, se, float(var_blk)


def dm_stat(d, lag=2):
    """Diebold-Mariano statistic using Newey-West HAC SE vs naive i.i.d. SE."""
    mean, se_iid = naive_se(d)
    _, se_hac, lrv = hac_se(d, lag=lag)
    t_iid = float(mean) / se_iid if se_iid > 0 else 0.0
    t_hac = float(mean) / se_hac if se_hac > 0 else 0.0
    return dict(
        n=len(d),
        mean=str(mean),
        se_naive=round(se_iid, 6),
        se_hac=round(se_hac, 6),
        t_naive=round(t_iid, 4),
        t_hac=round(t_hac, 4),
        inflation_ratio=round(se_hac / se_iid, 4) if se_iid > 0 else 1.0,
    )


def run():
    # 12 overlapping h=3 quarterly loss differentials with strong positive serial persistence:
    # Two persistent rate-regime waves where Model A beats Model B on average (-2.0),
    # naive i.i.d. t-stat looks falsely "significant" (> 2.5), while HAC and block bootstrap widen SE sharply!
    d = [F(x) for x in (-6, -6, -5, -4, 1, 2, 2, 1, -5, -5, -4, -1)]
    dm = dm_stat(d, lag=3)
    _, se_bb3, _ = circular_block_bootstrap_se(d, block_len=3)
    _, se_bb4, _ = circular_block_bootstrap_se(d, block_len=4)
    # Small-sample 3-observation annual window (uninformative for tail inference)
    d_small = [F(-2), F(-1), F(0)]
    dm_small = dm_stat(d_small, lag=1)
    return dict(
        overlapping_12=dm,
        block_bootstrap_se_b3=round(se_bb3, 6),
        block_bootstrap_se_b4=round(se_bb4, 6),
        small_3_obs=dm_small,
    )


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
