"""Chapter 15: Residual diagnosis taxonomy, six break detectors, mandatory unresolved hold,
discriminating counterfactual gates, and Exam 3 boundary failure mechanism. Exact Fractions."""
from fractions import Fraction as F
import json
from desk import ROOT, require, Hold

BUCKETS = ('data', 'model', 'assumptions', 'management_action', 'unresolved')


def read_breaks():
    return json.loads((ROOT / 'data/residual/breaks.json').read_text())


def detect_six(cfg):
    """Compute exact rational GBP impacts for the six embedded break types."""
    cal = cfg['calendar']
    eq_month = F(cal['principal_m'] * cal['rate_bp'] * 100, 12)
    feb_act = F(cal['principal_m'] * cal['rate_bp'] * 100 * cal['feb_days'], cal['basis'])
    mar_act = F(cal['principal_m'] * cal['rate_bp'] * 100 * cal['mar_days'], cal['basis'])

    bk = cfg['booking']
    bk_full = F(bk['principal_m'] * bk['rate_bp'] * 100, 12)
    bk_loss = -bk_full * F(bk['late_days'], bk['month_days'])

    mp = cfg['mapping']
    mp_cost = -F(mp['principal_m'] * (mp['new_bp'] - mp['old_bp']) * 100, 12)

    rc = cfg['rate_curve']
    rc_shift = F(rc['principal_m'] * rc['shift_bp'] * 100, 12)

    pp = cfg['prepayment']
    pp_loss = -F(pp['principal_m'] * (pp['old_bp'] - pp['cash_bp']) * 100, 12)

    ov = cfg['override']
    ov_diff = F(ov['published_gbp'] - ov['engine_gbp'])

    return dict(
        calendar_feb=feb_act - eq_month,
        calendar_mar=mar_act - eq_month,
        booking_late=bk_loss,
        mapping_reclass=mp_cost,
        rate_curve_shift=rc_shift,
        prepayment_drag=pp_loss,
        override_gap=ov_diff,
    )


def discriminate_residual(residual_gbp=-30000, principal_gap_m=None, floating_rate_gap_bp=None,
                          fixed_cohort_gap_gbp=None, floating_book_m=120, loan_rate_bp=600):
    """Leave a residual UNRESOLVED until discriminating evidence separates booking vs rate_curve."""
    if principal_gap_m is None or floating_rate_gap_bp is None:
        return dict(
            status='UNRESOLVED',
            residual_gbp=F(residual_gbp),
            candidates=['rate_curve', 'booking'],
            allocated=dict(rate_curve=F(0), booking=F(0), unresolved=F(residual_gbp)),
            reason='missing discriminating principal control or floating-rate observation',
        )
    booking_eff = F(principal_gap_m * loan_rate_bp * 100, 12)
    curve_eff = F(floating_book_m * floating_rate_gap_bp * 100, 12)
    leftover = F(residual_gbp) - booking_eff - curve_eff
    if fixed_cohort_gap_gbp is not None and fixed_cohort_gap_gbp != 0 and curve_eff != 0:
        return dict(
            status='DISCONFIRMED',
            residual_gbp=F(residual_gbp),
            candidates=['mixed_or_unexplained'],
            allocated=dict(rate_curve=F(0), booking=F(0), unresolved=F(residual_gbp)),
            reason='fixed-rate cohort moved, rejecting pure floating-curve hypothesis',
        )
    if leftover != 0:
        status = 'PARTIAL_UNRESOLVED'
    elif booking_eff != 0 and curve_eff != 0:
        status = 'COMPOUND_RESOLVED'
    elif booking_eff != 0:
        status = 'RESOLVED_BOOKING'
    elif curve_eff != 0:
        status = 'RESOLVED_RATE_CURVE'
    else:
        status = 'UNRESOLVED'
    return dict(
        status=status,
        residual_gbp=F(residual_gbp),
        allocated=dict(booking=booking_eff, rate_curve=curve_eff, unresolved=leftover),
    )


def ledger_summary(entries, total_residual):
    """Validate five-bucket break ledger conservation and mandatory falsifiable counterfactuals."""
    require(isinstance(entries, list) and len(entries) > 0, 'entries')
    seen_ids = set()
    by_bucket = {b: F(0) for b in BUCKETS}
    for e in entries:
        require(e['id'] not in seen_ids, 'duplicate break id')
        seen_ids.add(e['id'])
        require(e['bucket'] in BUCKETS, 'unknown bucket')
        require(bool(e.get('owner', '').strip()), 'missing owner')
        require(bool(e.get('counterfactual', '').strip()), 'missing counterfactual')
        by_bucket[e['bucket']] += F(e['amount_gbp'])
    total = sum(by_bucket.values())
    require(total == F(total_residual), 'conservation failure')
    return dict(
        buckets=by_bucket,
        total=total,
        unresolved_share=abs(by_bucket['unresolved']) / abs(total) if total else F(0),
        closable=by_bucket['unresolved'] == 0,
    )


def exam3_boundary_compare(principal_m=100, paydown_m=20, paydown_day=15, feb_days=29,
                           step_threshold_m=100, base_bp=400, step_bp=500):
    """Exam 3 mechanism: exact daily stepped-rate leap-February accrual vs naive average-balance approximation."""
    require(1 <= paydown_day <= feb_days and 0 <= paydown_m <= principal_m, 'bounds')
    before_days = paydown_day - 1
    after_days = feb_days - before_days
    after_bal = principal_m - paydown_m
    r_before = step_bp if principal_m >= step_threshold_m else base_bp
    r_after = step_bp if after_bal >= step_threshold_m else base_bp
    exact_gbp = (F(principal_m * r_before * before_days, 365) + F(after_bal * r_after * after_days, 365)) * 100
    avg_bal = F(principal_m * before_days + after_bal * after_days, feb_days)
    # Naive approximation prices average balance at the tier of the average balance (below 100 -> 400 bp!)
    naive_rate = step_bp if avg_bal >= step_threshold_m else base_bp
    naive_avg_gbp = F(avg_bal * naive_rate * feb_days, 365) * 100
    # Even coarser month-end equal-month approximation
    month_end_eq_gbp = F(after_bal * r_after * 100, 12)
    return dict(
        exact_gbp=exact_gbp,
        naive_avg_gbp=naive_avg_gbp,
        month_end_eq_gbp=month_end_eq_gbp,
        avg_proxy_error=naive_avg_gbp - exact_gbp,
        month_end_error=month_end_eq_gbp - exact_gbp,
    )


def run():
    d = read_breaks()
    return dict(
        six=detect_six(d['six_detectors']),
        unresolved=discriminate_residual(),
        resolved_curve=discriminate_residual(-30000, 0, -30, 0),
        resolved_booking=discriminate_residual(-30000, -6, 0, 0),
        resolved_compound=discriminate_residual(-30000, -3, -15, 0),
        disconfirmed=discriminate_residual(-30000, 0, -30, -5000),
        ledger=ledger_summary(d['break_ledger_entries'], -166600),
        exam3=exam3_boundary_compare(**{k: d['exam3_boundary'][k] for k in ('principal_m', 'paydown_m', 'paydown_day', 'step_threshold_m', 'base_bp', 'step_bp')}, feb_days=d['exam3_boundary']['feb_leap_days']),
    )


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
