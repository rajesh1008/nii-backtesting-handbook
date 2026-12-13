"""Chapter 27: Changing perimeter — acquired/divested business bridge, like-for-like backtest,
and impact of perimeter change on both error numerator and asset/NII denominator."""
from fractions import Fraction as F
import json
from desk import require, Hold


def perimeter_bridge(continuing_f, continuing_a, acquired_a, continuing_assets_m=1000, acquired_assets_m=250):
    """Compare raw reported error (mixing acquired book into actuals) vs like-for-like continuing perimeter
    on both absolute NII error and NII-margin / denominator basis."""
    cf, ca, aa = F(continuing_f), F(continuing_a), F(acquired_a)
    raw_actual = ca + aa
    raw_error = raw_actual - cf
    lfl_error = ca - cf
    # NIM (annualised bp on quarterly NII = 4 * nii / (assets_m * 100))
    # Suppose quarterly NII in GBP thousands, assets in £m -> bp = 4 * nii_k / (assets_m * 100) * 10000?
    # Keep direct ratio: error per £1m of assets (in GBP per £1m)
    raw_err_per_m = raw_error / F(continuing_assets_m + acquired_assets_m)
    lfl_err_per_m = lfl_error / F(continuing_assets_m)
    return dict(
        continuing_forecast=cf,
        continuing_actual=ca,
        acquired_actual=aa,
        reported_actual=raw_actual,
        reported_error=raw_error,
        like_for_like_error=lfl_error,
        perimeter_effect=aa,
        reported_err_per_m=raw_err_per_m,
        lfl_err_per_m=lfl_err_per_m,
        reconciliation_ok=(lfl_error + aa == raw_error),
    )


def run():
    # Continuing book forecast £500k, actual £440k (true miss -£60k!), acquired book adds +£90k actual ->
    # Raw reported actual £530k falsely looks like +£30k BEAT!
    return perimeter_bridge(500000, 440000, 90000, 1000, 250)


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
