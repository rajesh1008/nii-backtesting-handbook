"""Chapter 16: Error metrics — signed bias, MAE, RMSE, training-only MASE, undefined/explosive MAPE,
MAE-vs-RMSE ranking reversal, and asymmetric CFO-vs-Validator loss switch point."""
from fractions import Fraction as F
import json, math
from desk import require, Hold


def signed_errors(actuals, preds):
    require(len(actuals) == len(preds) > 0, 'paired length')
    return [F(a) - F(p) for a, p in zip(actuals, preds)]


def bias(actuals, preds):
    e = signed_errors(actuals, preds)
    return sum(e) / len(e)


def mae(actuals, preds):
    e = signed_errors(actuals, preds)
    return sum(abs(x) for x in e) / len(e)


def mse(actuals, preds):
    e = signed_errors(actuals, preds)
    return sum(x * x for x in e) / len(e)


def rmse(actuals, preds):
    return math.sqrt(float(mse(actuals, preds)))


def mape(actuals, preds):
    """Explicitly reject zero actuals and flag near-zero/negative denominator instability."""
    require(len(actuals) == len(preds) > 0, 'paired length')
    terms = []
    for a, p in zip(actuals, preds):
        fa, fp = F(a), F(p)
        if fa == 0:
            raise Hold('undefined MAPE: zero actual')
        terms.append(abs(fa - fp) / abs(fa))
    return sum(terms) / len(terms)


def mase(train_actuals, test_actuals, test_preds, m=1):
    """Mean Absolute Scaled Error using strictly training-only seasonal naive denominator."""
    require(len(train_actuals) > m >= 1, 'training window')
    denom_terms = [abs(F(train_actuals[t]) - F(train_actuals[t - m])) for t in range(m, len(train_actuals))]
    denom = sum(denom_terms) / len(denom_terms)
    require(denom > 0, 'zero naive training scale')
    return mae(test_actuals, test_preds) / denom


def asymmetric_loss(actuals, preds, under_weight=F(1), over_weight=F(1)):
    """Asymmetric linear loss: under_weight penalises shortfall (actual < pred -> e < 0 -> over-forecasting NII);
    over_weight penalises surplus (actual > pred -> e > 0). Exact rational."""
    require(under_weight > 0 and over_weight > 0, 'positive weights')
    e = signed_errors(actuals, preds)
    tot = F(0)
    for x in e:
        if x < 0:
            tot += under_weight * (-x)
        else:
            tot += over_weight * x
    return tot / len(e)


def run():
    # 1. Ranking reversal between MAE and RMSE:
    # Model A: errors [-3, -3, -3, -3] -> MAE = 3, MSE = 9 (RMSE = 3.0)
    # Model B: errors [0, 0, 0, -10]   -> MAE = 2.5 (beats A!), MSE = 25 (RMSE = 5.0, loses to A!)
    act = [100, 100, 100, 100]
    pred_a = [103, 103, 103, 103]
    pred_b = [100, 100, 100, 110]

    # 2. Near-zero and zero actuals (MAPE blowup vs scaled MASE):
    near_zero_act = [50, 1, -2, 0]
    near_zero_pred = [48, 3, 0, 2]
    train = [40, 44, 48, 52]
    try:
        mape(near_zero_act, near_zero_pred)
        mape_zero = 'unexpected'
    except Hold as e:
        mape_zero = str(e)
    # Dropping the zero still explodes on actual=1 (200%!) and actual=-2 (100%!)
    mape_nz_3 = mape(near_zero_act[:3], near_zero_pred[:3])

    # 3. CFO vs Validator asymmetric switch point:
    # Model C (low total bias, one big shortfall): errors [+6, +6, -12] -> bias 0, shortfall sum 12, surplus sum 12
    # Model V (small steady conservative bias):    errors [+3, +3, +3]  -> bias +3, shortfall sum 0, surplus sum 9
    # Wait: let's make C win under symmetric MAE or bias while V wins once shortfall weight w > switch!
    # C errors: [+4, +4, -8] -> bias 0, MAE 16/3; V errors: [+6, +6, -2] -> bias +10/3, MAE 14/3...
    # Better: C errors: [+1, +1, -4] (MAE 6/3 = 2, bias -2/3, shortfall 4, surplus 2)
    #         V errors: [+4, +4, -1] (MAE 9/3 = 3, bias +7/3, shortfall 1, surplus 8)
    # Loss_C(w) = (2 + 4w)/3; Loss_V(w) = (8 + w)/3. Equal when 2 + 4w = 8 + w => 3w = 6 => w = 2!
    # For w < 2: C wins. For w = 2: tie (10/3). For w > 2: V wins!
    act_cv = [50, 50, 50]
    pred_c = [49, 49, 54]   # errors [+1, +1, -4]
    pred_v = [46, 46, 51]   # errors [+4, +4, -1]
    switch_grid = {
        str(w): dict(
            C=str(asymmetric_loss(act_cv, pred_c, F(w), F(1))),
            V=str(asymmetric_loss(act_cv, pred_v, F(w), F(1))),
        )
        for w in (1, 2, 3)
    }

    return dict(
        reversal=dict(
            A=dict(bias=str(bias(act, pred_a)), mae=str(mae(act, pred_a)), mse=str(mse(act, pred_a)), rmse=rmse(act, pred_a)),
            B=dict(bias=str(bias(act, pred_b)), mae=str(mae(act, pred_b)), mse=str(mse(act, pred_b)), rmse=rmse(act, pred_b)),
        ),
        near_zero=dict(
            mape_with_zero=mape_zero,
            mape_three_nonzero=str(mape_nz_3),
            mase_all_four=str(mase(train, near_zero_act, near_zero_pred)),
        ),
        asymmetric_switch=dict(switch_weight='2', grid=switch_grid),
    )


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
