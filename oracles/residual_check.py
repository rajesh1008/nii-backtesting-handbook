"""Independent computational oracle for Chapter 15 residual diagnosis and Exam 3."""
import sys, json
sys.path.insert(0, '.')
from pathlib import Path
from fractions import Fraction as Q
import residual_diag as rd


def check():
    out = {}
    # 1. Independent day-by-day sum for Exam 3 across all paydown days 1..29 and thresholds
    day_checks = 0
    for day in range(1, 30):
        got = rd.exam3_boundary_compare(paydown_day=day)
        indep_exact = Q(0)
        for d in range(1, 30):
            bal = 100 if d < day else 80
            rate = 500 if bal >= 100 else 400
            indep_exact += Q(bal * rate * 100, 365)
        assert got['exact_gbp'] == indep_exact, day
        # Analytical error of avg-balance proxy when paydown_day > 1: loses 100bp on £100m for (day-1) days
        expected_err = -Q(100 * 100 * 100 * (day - 1), 365) if day < 30 else Q(0)
        assert got['avg_proxy_error'] == expected_err, day
        day_checks += 1
    out['exam3_daily_checks'] = day_checks

    # 2. Exhaustive grid of booking vs curve splits summing to -£30,000
    splits = 0
    for bk_m in range(-6, 1):
        for bp in range(-30, 1, 5):
            res = rd.discriminate_residual(-30000, bk_m, bp, 0)
            assert res['allocated']['booking'] + res['allocated']['rate_curve'] + res['allocated']['unresolved'] == Q(-30000)
            splits += 1
    out['discrimination_grid_checks'] = splits

    # 3. Independent conservation check on break ledger
    d = rd.read_breaks()
    s = rd.ledger_summary(d['break_ledger_entries'], -166600)
    assert sum(Q(e['amount_gbp']) for e in d['break_ledger_entries']) == s['total'] == Q(-166600)
    out['ledger_total_gbp'] = int(s['total'])
    return out


if __name__ == '__main__':
    res = check()
    Path('evidence/residual_check.json').write_text(json.dumps(res, default=str, indent=2) + '\n')
    print(res)
