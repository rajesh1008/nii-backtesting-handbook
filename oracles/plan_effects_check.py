"""Independent computational oracle for Chapter 14.4-14.17 commercial plan effects."""
import sys, json, math
sys.path.insert(0, '.')
from pathlib import Path
from fractions import Fraction as Q
import plan_effects as pe, plan_bridge as pb


def check():
    d14 = pe.read_ch14()
    p22 = pb.read()
    out = {}

    # 1. Independent binomial closed-form check for pipeline convexity across p in 0..1 step 1/4 and cap in 0..48
    conv_checks = 0
    for num in range(5):
        p = Q(num, 4)
        for cap in (0, 12, 24, 36, 48):
            res = pe.pipeline_convexity(p=p, cap_m=cap)
            # Closed-form binomial sum over k = 0..4
            exp_val = Q(0)
            for k in range(5):
                prob = Q(math.comb(4, k)) * (p ** k) * ((1 - p) ** (4 - k))
                vol = 12 * k
                base_v = min(vol, cap)
                over_v = max(0, vol - cap)
                # 3 months = 1/4 year; 1m at 100bp for 1/4 year = £2,500
                nii = Q(vol * 600 - base_v * 200 - over_v * 450) * Q(25)
                exp_val += prob * nii
            assert res['expected_nii'] == exp_val, (p, cap)
            conv_checks += 1
    out['pipeline_binomial_checks'] = conv_checks

    # 2. Independent Alder-Crown FX decomposition check
    cb = pe.crossborder_bridge(d14)
    # Month 1: planned 1 loan (24m @ 350bp/12 = 70k crowns), delivered 0 -> 0
    # Month 2: planned 2 loans (140k @ plan, 160k @ obs), delivered 1 loan (80k @ obs)
    # Month 3: planned 2 loans (140k @ plan, 180k @ obs), delivered 2 loans (180k @ obs)
    assert cb['alder_crowns']['pp'] == Q(70000 + 140000 + 140000) == Q(350000)
    assert cb['alder_crowns']['dr'] == Q(0 + 80000 + 180000) == Q(260000)
    assert cb['alder_gbp_reported'] == Q(80000) * Q(55, 100) + Q(180000) * Q(60, 100) == Q(152000)
    assert cb['alder_fx_translation'] == Q(80000) * Q(5, 100) + Q(180000) * Q(10, 100) == Q(22000)
    out['alder_fx_translation_gbp'] = int(cb['alder_fx_translation'])

    # 3. Independent specialist overhedge check
    sp = pe.specialist_overhedge(d14)
    # Idle 16m in month 2 loses (300 - 200) bp for 1 month = £16m * 1% / 12 = £13,333.33 = £40,000/3
    assert sp['overhedge_drag'] == -Q(16 * 100 * 100, 12) == -Q(40000, 3)
    assert sp['locked_score'] == (Q(300000) - Q(360000)) - Q(40000, 3) == -Q(220000, 3)
    out['specialist_overhedge_drag'] = str(sp['overhedge_drag'])

    # 4. Independent Moor Commercial hand check
    m = pe.moor_transfer(d14)
    # Planned [1,1,2,3], curve 400+250=650bp: vols 20, 30, 40 -> 90m loan-months @ 650bp/12 = £487,500
    # Funding: 20m@220 + 30m@220 + (30m@220 + 10m@340) = (80*220 + 10*340)*100/12 = 2100000/12 = £175,000
    # Planned NII = 487,500 - 175,000 = £312,500!
    assert m['pp'] == Q(312500), m['pp']
    # Delivered [1,2,3,3], vols 10, 20, 40 -> 70m loan-months; obs rates 400, 450, 500 -> quotes 650, 700, 750
    # Income without conc: (10*650 + 20*700 + 40*750)*100/12 = (6500+14000+30000)*100/12 = 5050000/12 = £1,262,500/3
    # Funding: (10*220 + 20*220 + 30*220 + 10*340)*100/12 = (13200+3400)*100/12 = 1660000/12 = £415,000/3
    # NII without conc = 847,500/3 = £282,500!
    assert m['dr_no_conc'] == Q(282500), m['dr_no_conc']
    # With B concession (-50bp on 10m for 2 months = -25,000/3): £822,500/3
    assert m['dr_actual'] == Q(822500, 3), m['dr_actual']
    out['moor_pp'] = int(m['pp'])
    out['moor_dr_no_conc'] = int(m['dr_no_conc'])
    out['moor_dr_actual'] = str(m['dr_actual'])
    return out


if __name__ == '__main__':
    res = check()
    Path('evidence/plan_effects_check.json').write_text(json.dumps(res, default=str, indent=2) + '\n')
    print(res)
