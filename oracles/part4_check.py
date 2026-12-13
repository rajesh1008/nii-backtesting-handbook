"""Independent computational oracle for Part 4 (Chapters 16–20)."""
import sys, json
sys.path.insert(0, '.')
from pathlib import Path
from fractions import Fraction as Q
import metrics16 as m16, horizon17 as h17, coverage18 as c18, inference19 as i19, comparison20 as c20


def check():
    out = {}
    # 1. Exact analytical check of asymmetric switch point across w in 1/2 .. 4
    act, pc, pv = [50, 50, 50], [49, 49, 54], [46, 46, 51]
    for num in range(1, 9):
        w = Q(num, 2)
        lc = m16.asymmetric_loss(act, pc, w, Q(1))
        lv = m16.asymmetric_loss(act, pv, w, Q(1))
        assert lc == (Q(2) + Q(4) * w) / 3
        assert lv == (Q(8) + w) / 3
        if w < 2:
            assert lc < lv
        elif w == 2:
            assert lc == lv
        else:
            assert lc > lv
    out['ch16_switch_verified'] = True

    # 2. Macro vs exposure-weighted check on horizon17
    fp = h17.run()['full_paired']
    # Retail (exp 80): X errors [2,2,12,12] mean 7; Corporate (exp 20): X errors [4,4,16,16] mean 10
    # Macro X = (7+10)/2 = 17/2; Exposure-weighted X = (80*7 + 20*10)/100 = 760/100 = 38/5 (7.6)!
    assert fp['macro_segment']['X'] == Q(17, 2)
    assert fp['exposure_weighted']['X'] == Q(38, 5)
    out['ch17_macro_vs_exp_X'] = [str(fp['macro_segment']['X']), str(fp['exposure_weighted']['X'])]

    # 3. Winkler score exact check: narrow (8*10 + 2*(10 + 10*15))/10 = (80 + 320)/10 = 40
    assert c18.run()['narrow']['mean_interval_score'] == Q(40)
    assert c18.run()['calibrated']['mean_interval_score'] == Q(8 * 20 + 2 * 40, 10) == Q(24)
    out['ch18_winkler_verified'] = True

    # 4. Circular block mean invariance: average of all n circular block means MUST equal sample mean identically
    d = [Q(x) for x in (-6, -6, -5, -4, 1, 2, 2, 1, -5, -5, -4, -1)]
    for b in range(1, 7):
        g, _, _ = i19.circular_block_bootstrap_se(d, b)
        assert g == sum(d) / len(d), b
    out['ch19_circular_invariance_blocks'] = 6
    out['ch20_bonferroni_12'] = str(c20.bonferroni_family_alpha(Q(1, 20), 12))
    return out


if __name__ == '__main__':
    res = check()
    Path('evidence/part4_check.json').write_text(json.dumps(res, default=str, indent=2) + '\n')
    print(res)
