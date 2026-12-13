"""Chapter 14.4-14.17 commercial plan effects: authority classification, fees, back-book vs dynamic
plans, concessions, mid-quarter re-forecasts, lumpy pipeline convexity, cross-border FX bridge,
specialist over-hedged carry, and Moor Commercial transfer. Exact rational arithmetic throughout."""
from fractions import Fraction as F
import itertools, json, sqlite3
from desk import ROOT, checkdate, require, Hold
import plan_bridge as pb


def read_ch14():
    return json.loads((ROOT / 'data/continuity/ch14.json').read_text())


def classify_authority(case, lock='2030-12-18T12:00Z'):
    """Distinguish customer delay, post-issue strategy change, pre-lock undelivered schedule,
    and unauthorised retrospective narrative using dated evidence while keeping original score fixed."""
    checkdate(lock)
    for field in ('credit_ready', 'customer_request', 'committee_approved', 'service_received'):
        if case[field] is not None:
            checkdate(case[field])
    approved = case['committee_approved']
    received = case['service_received']
    if approved is not None:
        if approved <= lock:
            status = 'pre_lock_authorised_undelivered' if (received is None or received > lock) else 'pre_lock_authorised_delivered'
            replay_sched = case['schedule']
            engine_exception = received is not None and received <= lock
            handover_exception = received is None or received > lock
        else:
            status = 'post_issue_strategy_change'
            replay_sched = [1, 2, 3]
            engine_exception = False
            handover_exception = False
    else:
        if received is not None:
            status = 'unauthorised_retrospective'
            replay_sched = [1, 2, 3]
            engine_exception = False
            handover_exception = False
        elif case['customer_request'] is not None and case['customer_request'] > '2031-01-01T00:00Z':
            status = 'customer_delay'
            replay_sched = [1, 2, 3]
            engine_exception = False
            handover_exception = False
        else:
            raise Hold('insufficient causal evidence')
    d = pb.read()
    issue = pb.price(d, 'planned', 'curve', 200, 'issue')
    replay_d = dict(d, planned=replay_sched)
    policy_plan_rates = pb.price(replay_d, 'planned', 'curve', 200, 'diagnosis')['nii']
    policy_obs_rates = pb.price(replay_d, 'planned', 'observed', 200, 'diagnosis')['nii']
    actual = sum(i - c for i, c in d['ledger'])
    return dict(
        id=case['id'],
        classification=status,
        issued_nii=issue['nii'],
        original_score=actual - issue['nii'],
        policy_replay_plan_rates=policy_plan_rates,
        policy_replay_obs_rates=policy_obs_rates,
        engine_exception=engine_exception,
        handover_exception=handover_exception,
    )


def fee_perimeter(starts, planned, commit_bp=30, standby_bp=15, principal_m=12):
    """Compute undrawn commitment fees and Treasury standby charges across months 1..3."""
    require(len(starts) == len(planned) == 3, 'schedule')
    undrawn_months = 0
    for s, p in zip(starts, planned):
        require(1 <= s <= 4 and 1 <= p <= 4, 'month bounds')
        if s > p:
            undrawn_months += s - p
    commit_income = F(undrawn_months * principal_m * commit_bp * 100, 12)
    standby_cost = F(undrawn_months * principal_m * standby_bp * 100, 12)
    return dict(
        undrawn_months=undrawn_months,
        commitment_income=commit_income,
        standby_cost=standby_cost,
        net_fee_offset=commit_income - standby_cost,
    )


def balance_sheet_views(d14, p22):
    """Compare run-off, constant-balance-sheet, and dynamic-plan NII (SRP98.24-25)."""
    existing = d14['back_book']['existing_loans']
    runoff_months = []
    for m in (1, 2, 3):
        inc = sum(F(x['principal_m'] * x['rate_bp'] * 100, 12) for x in existing if m in x['active_months'])
        cst = sum(F(x['principal_m'] * x['funding_bp'] * 100, 12) for x in existing if m in x['active_months'])
        runoff_months.append(inc - cst)
    runoff_total = sum(runoff_months)
    # Constant balance sheet: replace maturing £12m at end of Jan and Feb with 600 bp loan / 200 bp fund
    # so £24m stays constant (month 1: 24m old; month 2: 12m old + 12m new; month 3: 24m new)
    repl_months = [
        F(0),
        F(12 * (600 - 200) * 100, 12),
        F(24 * (600 - 200) * 100, 12),
    ]
    constant_total = runoff_total + sum(repl_months)
    # Dynamic plan: existing run-off + P22 planned new lending (6 counters @ £40k = £240k)
    new_plan = F(pb.price(p22, 'planned', 'curve', 200)['nii'])
    dynamic_total = runoff_total + new_plan
    return dict(
        runoff_months=runoff_months,
        runoff_total=runoff_total,
        replacement_addon=sum(repl_months),
        constant_total=constant_total,
        dynamic_new_plan=new_plan,
        dynamic_total=dynamic_total,
    )


def concession_bridge(p22, starts, concessions, rates_key='observed'):
    """Price P22 with explicit per-customer spread concessions (bp, signed)."""
    require(rates_key in ('curve', 'observed'), 'rates')
    ref = p22[rates_key]
    total_inc = 0
    total_cst = 0
    base_inc = 0
    for name, st in zip('ABC', starts):
        conc = concessions.get(name, 0)
        for m in (1, 2, 3):
            if st <= m:
                base_inc += (ref[m - 1] + 200) * 100
                total_inc += (ref[m - 1] + 200 + conc) * 100
                total_cst += 20000
    return dict(
        base_nii=base_inc - total_cst,
        conceded_nii=total_inc - total_cst,
        concession_effect=total_inc - base_inc,
        income=total_inc,
        cost=total_cst,
    )


def reforecast_f2(p22, feb_mar_curve=(500, 500)):
    """Mid-quarter forecast F2 issued 28 Jan 2031 noon UTC after empty January."""
    # Jan realised £0; Feb 1 counter, Mar 3 counters on [2, 3, 3]
    f2_inc = (feb_mar_curve[0] + 200) * 100 * 1 + (feb_mar_curve[1] + 200) * 100 * 3
    f2_cst = 20000 * 1 + 20000 * 3
    f2_nii = f2_inc - f2_cst
    f1_nii = pb.price(p22, 'planned', 'curve', 200, 'issue')['nii']
    actual_nii = sum(i - c for i, c in p22['ledger'])
    return dict(
        f1_nii=f1_nii,
        f1_score=actual_nii - f1_nii,
        f2_income=f2_inc,
        f2_cost=f2_cst,
        f2_nii=f2_nii,
        f2_score=actual_nii - f2_nii,
        revision_f2_minus_f1=f2_nii - f1_nii,
    )


def pipeline_convexity(p=F(3, 4), deals=4, deal_m=12, loan_bp=600, base_fund_bp=200, cap_m=36, overflow_fund_bp=450, months=3):
    """Exact rational expectation over all 2^deals independent conversion outcomes vs average-volume shortcut."""
    require(0 <= p <= 1 and deals >= 1 and cap_m >= 0, 'pipeline')
    def nii_for_vol(vol_m):
        base_v = min(vol_m, cap_m)
        over_v = max(F(0), vol_m - cap_m)
        inc = vol_m * loan_bp * F(100 * months, 12)
        cst = (base_v * base_fund_bp + over_v * overflow_fund_bp) * F(100 * months, 12)
        return inc - cst

    expected_nii = F(0)
    outcomes = []
    for bits in itertools.product((0, 1), repeat=deals):
        k = sum(bits)
        prob = (p ** k) * ((1 - p) ** (deals - k))
        vol = F(k * deal_m)
        val = nii_for_vol(vol)
        expected_nii += prob * val
        outcomes.append((k, prob, val))
    avg_vol = p * deals * deal_m
    shortcut_nii = nii_for_vol(avg_vol)
    return dict(
        expected_volume_m=avg_vol,
        expected_nii=expected_nii,
        shortcut_nii=shortcut_nii,
        overstatement=shortcut_nii - expected_nii,
        states=len(outcomes),
    )


def crossborder_bridge(d14):
    """Domestic sterling P22 + Overseas Alder-Crown bridge separating volume, rate, joint, and FX."""
    alder = d14['group_crossborder']['overseas_alder']
    def alder_nii(vol_key, rate_key, fx_key):
        starts = alder[vol_key]
        ref = alder[rate_key]
        fx = alder[fx_key]
        tot_crowns = F(0)
        tot_gbp = F(0)
        for m in (1, 2, 3):
            cnt = sum(1 for s in starts if s <= m)
            local = F(cnt * alder['principal_m_crowns'] * (ref[m - 1] + alder['spread'] - alder['funding']) * 100, 12)
            tot_crowns += local
            tot_gbp += local * F(fx[m - 1], 100)
        return tot_crowns, tot_gbp

    # Local crowns cells
    c_pp, g_pp = alder_nii('planned', 'curve', 'fx_plan_pence')
    c_pr, g_pr = alder_nii('planned', 'observed', 'fx_plan_pence')
    c_dp, g_dp = alder_nii('delivered', 'curve', 'fx_plan_pence')
    c_dr, g_dr_cc = alder_nii('delivered', 'observed', 'fx_plan_pence')
    _, g_dr_rep = alder_nii('delivered', 'observed', 'fx_actual_pence')

    dom = pb.bridge(pb.read())
    dom_plan = F(dom['cells'][0]['nii'])
    dom_actual = F(dom['cells'][3]['nii'])
    return dict(
        alder_crowns=dict(pp=c_pp, pr=c_pr, dp=c_dp, dr=c_dr, score=c_dr - c_pp),
        alder_gbp_constant_fx=dict(pp=g_pp, pr=g_pr, dp=g_dp, dr=g_dr_cc, score=g_dr_cc - g_pp),
        alder_gbp_reported=g_dr_rep,
        alder_fx_translation=g_dr_rep - g_dr_cc,
        alder_reported_score=g_dr_rep - g_pp,
        group_plan_gbp=dom_plan + g_pp,
        group_actual_constant_fx_gbp=dom_actual + g_dr_cc,
        group_actual_reported_gbp=dom_actual + g_dr_rep,
        group_score_constant_fx=(dom_actual + g_dr_cc) - (dom_plan + g_pp),
        group_score_reported=(dom_actual + g_dr_rep) - (dom_plan + g_pp),
    )


def specialist_overhedge(d14):
    """Specialist staged tranches with locked December funding (negative carry on delayed tranche 2)."""
    sp = d14['specialist_tranches']
    def calc(delivered_starts):
        rows = []
        for m in (1, 2, 3):
            planned_m = sum(sp['tranche_m'] for s in sp['planned_starts'] if s <= m)
            drawn_m = sum(sp['tranche_m'] for s in delivered_starts if s <= m)
            idle_cash_m = max(0, planned_m - drawn_m)
            loan_inc = F(drawn_m * sp['loan_bp'] * 100, 12)
            cash_inc = F(idle_cash_m * sp['cash_bp'] * 100, 12)
            fund_cst = F(planned_m * sp['locked_funding_bp'] * 100, 12)
            rows.append(dict(month=m, planned_m=planned_m, drawn_m=drawn_m, idle_cash_m=idle_cash_m,
                             loan_inc=loan_inc, cash_inc=cash_inc, fund_cst=fund_cst, nii=loan_inc + cash_inc - fund_cst))
        return dict(rows=rows, total=sum(r['nii'] for r in rows))

    planned = calc(sp['planned_starts'])
    actual = calc(sp['delivered_starts'])
    # Compare with matched funding (no locked funding on undrawn tranche)
    matched_actual_total = sum(F(r['drawn_m'] * (sp['loan_bp'] - sp['locked_funding_bp']) * 100, 12) for r in actual['rows'])
    return dict(
        planned_total=planned['total'],
        actual_locked_total=actual['total'],
        locked_score=actual['total'] - planned['total'],
        matched_actual_total=matched_actual_total,
        overhedge_drag=actual['total'] - matched_actual_total,
        actual_rows=actual['rows'],
    )


def moor_transfer(d14, use_concession=True, cap_m=None):
    """Independent transfer institution Moor Commercial with stepped funding cap and concession."""
    m = d14['moor_transfer']
    cap = m['funding_cap_m'] if cap_m is None else cap_m
    def eval_case(starts, ref, apply_conc):
        inc = F(0)
        cst = F(0)
        for mo in (1, 2, 3):
            active = [name for name, s in zip('ABCD', starts) if s <= mo]
            vol = len(active) * m['principal_m']
            for name in active:
                sp = m['spread'] + (m['concessions'].get(name, 0) if apply_conc else 0)
                inc += F(m['principal_m'] * (ref[mo - 1] + sp) * 100, 12)
            base_v = min(vol, cap)
            over_v = max(0, vol - cap)
            cst += F((base_v * m['funding_base_bp'] + over_v * m['funding_overflow_bp']) * 100, 12)
        return dict(income=inc, cost=cst, nii=inc - cst)

    pp = eval_case(m['planned'], m['curve'], False)
    pr = eval_case(m['planned'], m['observed'], False)
    dp = eval_case(m['delivered'], m['curve'], False)
    dr_no_conc = eval_case(m['delivered'], m['observed'], False)
    dr_actual = eval_case(m['delivered'], m['observed'], use_concession)
    return dict(
        pp=pp['nii'], pr=pr['nii'], dp=dp['nii'],
        dr_no_conc=dr_no_conc['nii'], dr_actual=dr_actual['nii'],
        score=dr_actual['nii'] - pp['nii'],
        volume=dp['nii'] - pp['nii'],
        market_on_plan=pr['nii'] - pp['nii'],
        joint=(dr_no_conc['nii'] - dp['nii']) - (pr['nii'] - pp['nii']),
        concession_effect=dr_actual['nii'] - dr_no_conc['nii'],
    )


def sql_audit():
    """Run plan_audit.sql in memory and compare leaky vs point-in-time queries."""
    db = sqlite3.connect(':memory:')
    db.executescript((ROOT / 'plan_audit.sql').read_text())
    leaky = db.execute("SELECT version, status, total_counters FROM v_leaky_latest").fetchall()
    pit = db.execute("SELECT version, status, total_counters FROM v_eligible_at_lock").fetchall()
    return dict(leaky=leaky, eligible_at_lock=pit)


def run():
    d14 = read_ch14()
    p22 = pb.read()
    return dict(
        causal=[classify_authority(c, d14['p22_lock']) for c in d14['causal_cases']],
        fees=fee_perimeter(p22['delivered'], p22['planned']),
        views=balance_sheet_views(d14, p22),
        concession_full_vol=concession_bridge(p22, [1, 2, 3], {'A': -50, 'B': -50}),
        reforecast=reforecast_f2(p22),
        pipeline=pipeline_convexity(),
        crossborder=crossborder_bridge(d14),
        specialist=specialist_overhedge(d14),
        moor=moor_transfer(d14),
        sql=sql_audit(),
    )


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
