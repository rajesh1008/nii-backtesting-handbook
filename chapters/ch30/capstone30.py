"""Chapter 30: Capstone validation opinion — immutable 12-origin multi-horizon example (h=1,3,6),
independent actuals reconciliation, error ledger, two competing hypotheses, one unforecastable
business intervention, falsifiable reversal condition, and Exam 6 / 3-role capstone defence."""
from fractions import Fraction as F
import json
from desk import require, Hold


def twelve_origin_panel():
    """Immutable 12-origin quarterly/monthly panel (Jan-Dec 2031) across h=1, h=3, h=6 horizons.
    Origin 7 (Jul 2031) contains an unforecastable post-lock acquisition/business intervention (+£45k).
    Origin 10 (Oct 2031) contains a certified actuals restatement (+£12k from first release)."""
    rows = []
    # Deterministic, hand-verifiable 12 origins
    for m in range(1, 13):
        base = 200000 + m * 2000
        # h=1, h=3, h=6 forecasts issued at origin m
        f1 = base
        f3 = base + 3000
        f6 = base + 6000
        # First-certified actuals: modest drift + regime shift in months 9-12 + business intervention in m=7
        intervention = 45000 if m == 7 else 0
        regime_miss = -18000 if m >= 9 else -4000
        restatement = 12000 if m == 10 else 0
        a1_first = f1 + regime_miss + intervention
        a1_restated = a1_first + restatement
        a3_first = f3 + regime_miss * 2 + intervention
        a6_first = f6 + regime_miss * 3 + intervention
        rows.append(dict(
            origin=f'2031-{m:02d}',
            h1=dict(f=f1, a_first=a1_first, a_restated=a1_restated),
            h3=dict(f=f3, a_first=a3_first),
            h6=dict(f=f6, a_first=a6_first),
            intervention_gbp=intervention,
            restatement_gbp=restatement,
        ))
    return rows


def capstone_opinion(rows, exclude_intervention_diagnostic=False):
    """Compute immutable first-release scores across h=1, h=3, h=6 plus separate diagnostic views."""
    require(len(rows) == 12, 'must have exactly 12 origins')
    def horizon_mae(hkey, restated=False, strip_intervention=False):
        errs = []
        for r in rows:
            f = F(r[hkey]['f'])
            a = F(r[hkey]['a_restated'] if (restated and hkey == 'h1') else r[hkey]['a_first'])
            if strip_intervention:
                a -= F(r['intervention_gbp'])
            errs.append(abs(a - f))
        return sum(errs) / len(errs)

    h1_orig = horizon_mae('h1', restated=False, strip_intervention=False)
    h1_rest = horizon_mae('h1', restated=True, strip_intervention=False)
    h1_diag = horizon_mae('h1', restated=False, strip_intervention=True)
    h3_orig = horizon_mae('h3', strip_intervention=False)
    h6_orig = horizon_mae('h6', strip_intervention=False)

    return dict(
        origins=len(rows),
        immutable_first_release_mae=dict(h1=h1_orig, h3=h3_orig, h6=h6_orig),
        h1_restated_mae=h1_rest,
        h1_diagnostic_ex_intervention_mae=h1_diag,
        sample_power_note='12 overlapping origins with only 4 post-regime-shift months cannot establish tail significance alone',
        recommendation='CONDITIONAL_APPROVAL_WITH_PROSPECTIVE_MONITORING',
        falsifiable_reversal='Revoke conditional approval if 3 consecutive untouched prospective h=1 origins exceed £12,000 MAE after removing verified external interventions',
    )


def run():
    rows = twelve_origin_panel()
    return capstone_opinion(rows)


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
