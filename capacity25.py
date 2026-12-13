"""Chapter 25: Controls and costs — queueing/capacity model with reopen rates, threshold trade-off
at fixed reviewer budget, unit economics (manual vs rules vs assisted), and break-even reviewer staffing."""
from fractions import Fraction as F
import json, math
from desk import require, Hold


def capacity_load(arrivals_per_close, service_hours, reopen_rate, reviewer_hours_budget,
                  missed_material_count=0, cost_per_missed_gbp=50000, hourly_rate_gbp=120):
    """Exact effective workload including geometric reopen amplification: effective = arrivals / (1 - r)
    or first-pass + reopened passes. Uses exact infinite-series multiplier 1 / (1 - reopen_rate)."""
    a = F(arrivals_per_close)
    s = F(service_hours)
    r = F(reopen_rate)
    b = F(reviewer_hours_budget)
    require(a >= 0 and s > 0 and 0 <= r < 1 and b > 0, 'capacity inputs')
    effective_cases = a / (1 - r)
    reopened_cases = effective_cases - a
    total_hours = effective_cases * s
    utilisation = total_hours / b
    reviewers_needed = math.ceil(float(total_hours / b)) if total_hours > 0 else 0
    labour_cost = total_hours * F(hourly_rate_gbp)
    miss_cost = F(missed_material_count) * F(cost_per_missed_gbp)
    return dict(
        arrivals=a,
        reopened_cases=reopened_cases,
        effective_cases=effective_cases,
        total_hours=total_hours,
        utilisation=utilisation,
        overloaded=(total_hours > b),
        reviewers_needed=reviewers_needed,
        labour_cost_gbp=labour_cost,
        missed_break_cost_gbp=miss_cost,
        total_cost_gbp=labour_cost + miss_cost,
    )


def compare_routes(n_cases=60, exception_rate=F(1, 5), reviewer_hours_per_staff=40):
    """Compare manual, deterministic rules, and LLM-assisted routes on identical 60-case close."""
    exc = F(n_cases) * F(exception_rate)
    routine = F(n_cases) - exc
    # Manual: 1.5h routine + 3.0h exception, reopen 1/10, £120/h
    man_hours = (routine * F(3, 2) + exc * F(3)) / F(9, 10)
    # Deterministic rules: 0.1h routine + 2.5h exception, reopen 1/20, £120/h + £100 compute
    rul_hours = (routine * F(1, 10) + exc * F(5, 2)) / F(19, 20)
    # Assisted: 0.1h routine + 1.5h exception review, reopen 1/10 (hallucination/recheck), £120/h + £20/case API
    ast_hours = (routine * F(1, 10) + exc * F(3, 2)) / F(9, 10)
    return dict(
        manual=dict(hours=man_hours, staff=math.ceil(float(man_hours / reviewer_hours_per_staff)), cost_gbp=man_hours * 120),
        rules=dict(hours=rul_hours, staff=math.ceil(float(rul_hours / reviewer_hours_per_staff)), cost_gbp=rul_hours * 120 + 100),
        assisted=dict(hours=ast_hours, staff=math.ceil(float(ast_hours / reviewer_hours_per_staff)), cost_gbp=ast_hours * 120 + n_cases * 20),
    )


def run():
    # Compare tight threshold (40 arrivals, 0 missed material breaks) vs loose threshold (18 arrivals, 2 missed breaks)
    # at fixed 40-hour reviewer budget, 1 hour/case, 20% reopen rate (1/(1-0.2) = 1.25x load!)
    tight = capacity_load(40, 1, F(1, 5), 40, missed_material_count=0)
    loose = capacity_load(18, 1, F(1, 5), 40, missed_material_count=2)
    # Break-even exception rate where assisted route crosses 1 reviewer (40h) on 60 cases
    routes_20 = compare_routes(60, F(1, 5))
    routes_50 = compare_routes(60, F(1, 2))
    return dict(tight_threshold=tight, loose_threshold=loose, routes_20pct_exc=routes_20, routes_50pct_exc=routes_50)


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
