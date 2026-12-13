"""Chapter 20: Model comparison — equal information sets, paired predictive-accuracy protocol,
repeated-selection / multiple-horizon winner's curse, untouched confirmation holdout, and Exam 4."""
from fractions import Fraction as F
import json
from desk import require, Hold
import inference19 as inf


def enforce_equal_info(origin_a, origin_b, lock_utc):
    """Reject any model comparison where one candidate saw inputs after the shared lock."""
    require(origin_a <= lock_utc and origin_b <= lock_utc, 'unequal information set: post-lock leakage')
    return True


def compare_candidates(records, lock_field='lock_utc'):
    """Strict paired comparison across validation and untouched confirmation periods."""
    require(len(records) > 0, 'records')
    val_y, val_a, val_b = [], [], []
    conf_y, conf_a, conf_b = [], [], []
    for r in records:
        enforce_equal_info(r['info_a'], r['info_b'], r[lock_field])
        if r['split'] == 'validation':
            val_y.append(r['y']); val_a.append(r['A']); val_b.append(r['B'])
        elif r['split'] == 'confirmation':
            conf_y.append(r['y']); conf_a.append(r['A']); conf_b.append(r['B'])
        else:
            raise Hold('unknown split')
    d_val = inf.loss_differentials(val_y, val_a, val_b, 'abs')
    d_conf = inf.loss_differentials(conf_y, conf_a, conf_b, 'abs')
    return dict(
        validation=inf.dm_stat(d_val, lag=2),
        confirmation=inf.dm_stat(d_conf, lag=2),
        val_mae_A=str(sum(abs(F(y) - F(a)) for y, a in zip(val_y, val_a)) / len(val_y)),
        val_mae_B=str(sum(abs(F(y) - F(b)) for y, b in zip(val_y, val_b)) / len(val_y)),
        conf_mae_A=str(sum(abs(F(y) - F(a)) for y, a in zip(conf_y, conf_a)) / len(conf_y)),
        conf_mae_B=str(sum(abs(F(y) - F(b)) for y, b in zip(conf_y, conf_b)) / len(conf_y)),
    )


def bonferroni_family_alpha(alpha=F(1, 20), tests=12):
    """Simple family-wise multiplicity control across M horizon-segment comparisons."""
    require(0 < alpha < 1 and tests >= 1, 'multiplicity')
    return alpha / tests


def run():
    # Candidate A overfits validation (beats B on validation MAE 2 vs 4),
    # then LOSES on the untouched confirmation period (A MAE 6 vs B MAE 3)!
    recs = [
        dict(split='validation', lock_utc='2030-01-25T12:00Z', info_a='2030-01-25T11:00Z', info_b='2030-01-25T11:00Z', y=100, A=98, B=96),
        dict(split='validation', lock_utc='2030-02-25T12:00Z', info_a='2030-02-25T11:00Z', info_b='2030-02-25T11:00Z', y=102, A=100, B=98),
        dict(split='validation', lock_utc='2030-03-25T12:00Z', info_a='2030-03-25T11:00Z', info_b='2030-03-25T11:00Z', y=104, A=102, B=100),
        dict(split='validation', lock_utc='2030-04-25T12:00Z', info_a='2030-04-25T11:00Z', info_b='2030-04-25T11:00Z', y=106, A=104, B=102),
        dict(split='confirmation', lock_utc='2030-05-25T12:00Z', info_a='2030-05-25T11:00Z', info_b='2030-05-25T11:00Z', y=90, A=96, B=93),
        dict(split='confirmation', lock_utc='2030-06-25T12:00Z', info_a='2030-06-25T11:00Z', info_b='2030-06-25T11:00Z', y=88, A=94, B=91),
        dict(split='confirmation', lock_utc='2030-07-25T12:00Z', info_a='2030-07-25T11:00Z', info_b='2030-07-25T11:00Z', y=86, A=92, B=89),
        dict(split='confirmation', lock_utc='2030-08-25T12:00Z', info_a='2030-08-25T11:00Z', info_b='2030-08-25T11:00Z', y=84, A=90, B=87),
    ]
    return dict(
        comparison=compare_candidates(recs),
        bonferroni_12=str(bonferroni_family_alpha(F(1, 20), 12)),
    )


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
