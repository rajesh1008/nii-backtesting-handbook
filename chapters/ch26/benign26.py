"""Chapter 26: Benign-looking close — equal and opposite segment errors evading an aggregate
threshold, aggregate trap autopsy, and dual-gate escalation (aggregate + segment L1/Linf norms)."""
from fractions import Fraction as F
import json
from desk import require, Hold


def evaluate_portfolio_netting(segments, agg_limit=F(10000), seg_limit=F(15000), l1_limit=F(30000)):
    """Restore component breaks hidden by netting across desks/segments."""
    require(len(segments) > 0, 'segments')
    errs = {s['name']: F(s['actual']) - F(s['forecast']) for s in segments}
    net_err = sum(errs.values())
    l1_err = sum(abs(v) for v in errs.values())
    linf_err = max(abs(v) for v in errs.values())
    pos_sum = sum(v for v in errs.values() if v > 0)
    neg_sum = sum(-v for v in errs.values() if v < 0)
    matched_offset = min(pos_sum, neg_sum)

    agg_breach = abs(net_err) > agg_limit
    seg_breach = any(abs(v) > seg_limit for v in errs.values())
    l1_breach = l1_err > l1_limit
    return dict(
        segment_errors=errs,
        net_error=net_err,
        l1_norm=l1_err,
        linf_norm=linf_err,
        matched_offset=matched_offset,
        aggregate_only_escalates=agg_breach,
        dual_gate_escalates=(agg_breach or seg_breach or l1_breach),
        hidden_break=(not agg_breach) and (seg_breach or l1_breach),
    )


def run():
    # Portfolio A (truly calm): four segments each miss by ±£2k -> net £0, L1 £8k, Linf £2k -> NO escalation
    calm = [
        dict(name='Retail', forecast=100000, actual=102000),
        dict(name='SME', forecast=80000, actual=78000),
        dict(name='Corporate', forecast=120000, actual=122000),
        dict(name='Treasury', forecast=50000, actual=48000),
    ]
    # Portfolio B (benign-looking close trap!): identical £0 aggregate net error, yet Retail +£40k & Corporate -£40k!
    trap = [
        dict(name='Retail', forecast=100000, actual=140000),
        dict(name='SME', forecast=80000, actual=80000),
        dict(name='Corporate', forecast=120000, actual=80000),
        dict(name='Treasury', forecast=50000, actual=50000),
    ]
    return dict(calm=evaluate_portfolio_netting(calm), trap=evaluate_portfolio_netting(trap))


if __name__ == '__main__':
    print(json.dumps(run(), default=str, indent=2))
