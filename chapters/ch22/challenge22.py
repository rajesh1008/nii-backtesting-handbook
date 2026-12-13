"""Chapter 22: Independent challenge — blind validator reperformance, exclusion register,
reinstating excluded outliers, and contrasting original validation policy vs post-hoc exclusion."""
from fractions import Fraction as F
import json
from desk import require, Hold


def evaluate_exclusions(rows, policy_exclusions=()):
    """Compare score under proposed post-hoc exclusions vs full reinstated population (all exclusions restored)."""
    require(len(rows) > 0, 'rows')
    pol_set = set(policy_exclusions)
    all_abs = [abs(F(r['actual']) - F(r['forecast'])) for r in rows]
    # Proposed post-hoc set removes every row marked proposed_exclude
    kept_posthoc = [abs(F(r['actual']) - F(r['forecast'])) for r in rows if not r.get('proposed_exclude')]
    # Policy-only set removes only pre-committed exclusions (approved before outcomes observed)
    kept_policy = [abs(F(r['actual']) - F(r['forecast'])) for r in rows if r['id'] not in pol_set]
    require(len(kept_posthoc) > 0 and len(kept_policy) > 0, 'non-empty score')

    mae_reinstated = sum(all_abs) / len(all_abs)
    mae_posthoc = sum(kept_posthoc) / len(kept_posthoc)
    mae_policy = sum(kept_policy) / len(kept_policy)
    return dict(
        n_total=len(rows),
        n_posthoc_kept=len(kept_posthoc),
        n_excluded_posthoc=len(rows) - len(kept_posthoc),
        mae_reinstated=mae_reinstated,
        mae_policy=mae_policy,
        mae_posthoc=mae_posthoc,
        cosmetic_reduction=mae_reinstated - mae_posthoc,
        policy_pass_reinstated=(mae_reinstated <= F(10000)),
        policy_pass_posthoc=(mae_posthoc <= F(10000)),
    )


def run():
    # Six monthly backtest errors: four normal (£6k each), two severe rate-jump misses (£24k each)
    # Post-hoc exclusion drops the two £24k outliers -> MAE drops from £12k (FAIL > £10k) to £6k (PASS <= £10k)!
    rows = [
        dict(id='M1', forecast=100000, actual=106000, proposed_exclude=False, reason=None),
        dict(id='M2', forecast=100000, actual=94000,  proposed_exclude=False, reason=None),
        dict(id='M3', forecast=100000, actual=124000, proposed_exclude=True,  reason='post-hoc: volatile rate month'),
        dict(id='M4', forecast=100000, actual=106000, proposed_exclude=False, reason=None),
        dict(id='M5', forecast=100000, actual=76000,  proposed_exclude=True,  reason='post-hoc: unusual deposit outflow'),
        dict(id='M6', forecast=100000, actual=94000,  proposed_exclude=False, reason=None),
    ]
    return evaluate_exclusions(rows, policy_exclusions=())


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
