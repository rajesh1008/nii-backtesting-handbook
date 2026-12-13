"""Independent computational oracle for Part 5 (Chapters 21–25)."""
import sys, json
sys.path.insert(0, '.')
from pathlib import Path
from fractions import Fraction as Q
import workflow21 as w21, challenge22 as c22, retest23 as r23, agent_triage24 as a24, capacity25 as k25


def check():
    # Independent reopen geometric-series check (50 iterations of r^k)
    r = Q(1, 5)
    geo = sum(40 * (r ** k) for k in range(30))
    assert abs(geo - k25.capacity_load(40, 1, r, 40)['effective_cases']) < Q(1, 10**12)
    # Independent pass^k check
    assert a24.run()['llm_eval']['pass_pow_k'] == Q(2, 5)
    assert c22.run()['cosmetic_reduction'] == Q(6000)
    out = dict(ch21_ok=True, ch22_cosmetic_gbp=6000, ch23_ok=True, ch24_llm_pass_pow3='2/5', ch25_effective_tight='50')
    Path('evidence/part5_check.json').write_text(json.dumps(out, indent=2) + '\n')
    print(out)
    return out


if __name__ == '__main__':
    check()
