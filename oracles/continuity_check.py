"""Independent computational oracle for C22 continuity, Quay/Sound, and P22 plan bridge.
Never calls continuity.bounds, continuity.risk, quay.project, or plan_bridge.price as its own check."""
import sys, itertools, json
sys.path.insert(0, '.')
from pathlib import Path
from fractions import Fraction as Q
import continuity as c, quay as q, plan_bridge as pb


def reachable_original_set(opening, changes):
    """Exact state enumeration of every feasible blue-counter count under all valid cashier choices."""
    states = {opening}
    bal = opening
    for delta in changes:
        nxt = set()
        if delta >= 0:
            for b in states:
                nxt.add(b)
        else:
            w = -delta
            for b in states:
                white = bal - b
                lo_take = max(0, w - white)
                hi_take = min(w, b)
                for take_blue in range(lo_take, hi_take + 1):
                    nxt.add(b - take_blue)
        bal += delta
        states = nxt
    return min(states), max(states), len(states)


def independent_customer_price(starts, ref_rates, spread, funding=200, principal_m=12):
    """Price each individual customer independently across months 1..3, then sum."""
    cust_income = 0
    cust_cost = 0
    per_customer = {}
    for name, start in zip('ABC', starts):
        inc = 0
        cst = 0
        for m in range(1, 4):
            if start <= m:
                inc += principal_m * (ref_rates[m - 1] + spread) * 100 // 12
                cst += principal_m * funding * 100 // 12
        per_customer[name] = (inc, cst, inc - cst)
        cust_income += inc
        cust_cost += cst
    return dict(income=cust_income, cost=cust_cost, nii=cust_income - cust_cost, per_customer=per_customer)


def check():
    out = {}
    # 1. Exhaustive enumeration of small withdrawal/deposit histories for bounds()
    histories_checked = 0
    for opening in (0, 2, 4, 5):
        for steps in itertools.product((-3, -2, -1, 0, 1, 2, 3), repeat=4):
            bal = opening
            feasible = True
            for x in steps:
                bal += x
                if bal < 0:
                    feasible = False
                    break
            if not feasible:
                continue
            lo, hi, _ = reachable_original_set(opening, steps)
            assert c.bounds(opening, list(steps)) == (lo, hi), (opening, steps)
            histories_checked += 1
    # Also check exact B paths scaled by 5 (30m -> 6 units of 5m) and direct £m units
    for path in ([-25, 25], [20, -25, -20, 25], [30, -30], [-30, 30]):
        lo, hi, _ = reachable_original_set(30, path)
        assert c.bounds(30, path) == (lo, hi)
    out['bounds_histories_checked'] = histories_checked

    # 2. Independent risk-set product and censoring bounds across all feasible 3-step n=4 histories
    risk_checked = 0
    for l1 in range(5):
        for c1 in range(5 - l1):
            a1 = 4 - l1 - c1
            for l2 in range(a1 + 1):
                for c2 in range(a1 - l2 + 1):
                    a2 = a1 - l2 - c2
                    for l3 in range(a2 + 1):
                        for c3 in range(a2 - l3 + 1):
                            events = [[l1, c1], [l2, c2], [l3, c3]]
                            got = c.risk(4, events)
                            # Recompute independently
                            rem = 4
                            unk = 0
                            prod = Q(1)
                            for step, (lo_ev, ce_ev) in zip(got, events):
                                if rem > 0:
                                    prod = prod * Q(rem - lo_ev, rem)
                                elif unk > 0:
                                    prod = None
                                rem -= (lo_ev + ce_ev)
                                unk += ce_ev
                                assert step['estimate'] == prod
                                assert step['lower'] == Q(rem, 4)
                                assert step['upper'] == Q(rem + unk, 4)
                                if prod is not None:
                                    assert step['lower'] <= prod <= step['upper']
                            risk_checked += 1
    out['risk_histories_checked'] = risk_checked

    # 3. Independent decay expense and gap-pricing check
    d = c.read()
    base_quarter = 3 * 120 * 180 * Q(100, 12)
    plan_gaps = [120 - Q(x) for x in d['plan'][:-1]]
    act_gaps = [120 - Q(x) for x in d['actual'][:-1]]
    plan_indep = base_quarter + sum(g * (420 - 180) * Q(100, 12) for g in plan_gaps)
    act_indep = base_quarter + sum(g * (420 - 180) * Q(100, 12) for g in act_gaps)
    assert c.expense(d['plan'])['total'] == plan_indep == Q(674400)
    assert c.expense(d['actual'])['total'] == act_indep == Q(696000)
    assert sum((a - p) * (420 - 180) * Q(100, 12) for a, p in zip(act_gaps, plan_gaps)) == Q(21600)
    # Overflow at limit=45, overflow=600 -> only month 3 exceeds 45 (by 3m at +180bp/12 = 4500)
    assert c.expense(d['actual'], 420, 45, 600)['total'] == act_indep + Q(3 * 180 * 100, 12) == Q(700500)
    out['decay_gap_gbp'] = int(act_indep - plan_indep)

    # 4. Independent group consolidation identity check across all 31 access days and 5 internal rates
    group_checks = 0
    for day in range(1, 32):
        ext_days = day - 1
        int_days = 31 - day
        # Independent external-only derivation of group delta:
        # Customer cost delta (+30k) + external borrowing (105k * ext/30) - external placement (60k * ext/30)
        indep_group = -Q(30000) - Q(45000) * Q(ext_days, 30)
        for internal in (0, 180, 360, 400, 500):
            dom, ovs, grp = c.group(day, internal)
            assert grp == indep_group == dom + ovs
            # Domestic delta = +45k saved customer - external borrow - internal borrow
            indep_dom = Q(45000) - Q(105000) * Q(ext_days, 30) - Q(30 * internal * 100, 12) * Q(int_days, 30)
            assert dom == indep_dom
            group_checks += 1
    out['group_checks'] = group_checks

    # 5. Independent Quay & Sound coupon-loss reconciliation and capacity option check
    # Quay lost coupons from month 4: 3 months * 60m * 8%/12 = 1.2m; July cash +100k; Aug-Sep +500k -> -600k
    assert q.project()['total'] == Q(1800000)
    assert q.project(opening=4)['total'] == Q(1800000) - Q(3 * 60 * (800 - 500) * 100, 12) == Q(1350000)
    assert q.project(opening=4, delay=1)['total'] == Q(1800000) - Q(1200000) + Q(100000) + Q(500000) == Q(1200000)
    # Closed-form bias for Quay expectation(p, L): (min(60*p, L) - p*min(60, L)) * 300bp * 3/12 * 10000?
    # 1m at 300bp for 3 months = £7,500.
    opt_checks = 0
    for num in range(0, 11):
        p = Q(num, 10)
        for L in range(0, 61):
            w, s, diff = q.expectation(p, L)
            extra_space = min(60 * p, L) - p * min(60, L)
            assert diff == extra_space * Q(7500), (p, L, diff)
            opt_checks += 1
    out['quay_option_checks'] = opt_checks

    # Sound independent coupon reconciliation (3 months: 48m@9%, 12m@5%, 60m@3%)
    sound_base = 3 * Q((48 * 900 + 12 * 500 - 60 * 300) * 100, 12)
    assert q.project('Sound', None, limit=48)['total'] == sound_base == Q(780000)
    assert q.project('Sound', 2, limit=48)['total'] == sound_base - 2 * Q(48 * 300 * 100, 12) == Q(540000)
    assert q.project('Sound', 2, limit=24)['total'] == sound_base - 2 * Q((24 * 300 + 24 * 700) * 100, 12) == Q(380000)
    out['sound_totals'] = [780000, 540000, 380000]

    # 6. Independent per-customer P22 enumeration across ALL 4^3 = 64 drawing-date combinations
    p22 = pb.read()
    draw_checks = 0
    for starts in itertools.product((1, 2, 3, 4), repeat=3):
        test_d = dict(p22, delivered=list(starts))
        for rates_key in ('curve', 'observed'):
            for spread in (150, 200):
                got = pb.price(test_d, 'delivered', rates_key, spread)
                indep = independent_customer_price(starts, p22[rates_key], spread)
                assert (got['income'], got['cost'], got['nii']) == (indep['income'], indep['cost'], indep['nii'])
                draw_checks += 1
    out['p22_customer_date_checks'] = draw_checks

    # Verify four-cell bridge and ledger reconciliation independently
    b200 = pb.bridge(p22, 200)
    b150 = pb.bridge(p22, 150)
    assert [x['nii'] for x in b200['cells']] == [240000, 320000, 160000, 230000]
    assert (b200['volume'], b200['market'], b200['joint'], b200['score']) == (-80000, 80000, -10000, -10000)
    assert (b150['opening_difference'], b150['residual']) == (-30000, 20000)
    out['p22_cells_200'] = [240000, 320000, 160000, 230000]
    out['p22_candidate_150'] = dict(opening_difference=-30000, residual=20000)
    return out


if __name__ == '__main__':
    res = check()
    Path('evidence/continuity_check.json').write_text(json.dumps(res, default=str, indent=2) + '\n')
    print(res)
