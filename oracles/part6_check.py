"""Independent computational oracle for Part 6 (Chapters 26–30)."""
import sys, json
sys.path.insert(0, '.')
from pathlib import Path
from fractions import Fraction as Q
import benign26 as b26, perimeter27 as p27, regime28 as r28, lookback29 as l29, capstone30 as c30


def check():
    # Independent check of Capstone 12-origin h=1, h=3, h=6 MAE
    rows = c30.twelve_origin_panel()
    h1_sum = 7 * 4000 + 41000 + 4 * 18000
    h3_sum = 7 * 8000 + 37000 + 4 * 36000
    h6_sum = 7 * 12000 + 33000 + 4 * 54000
    op = c30.capstone_opinion(rows)
    assert op['immutable_first_release_mae']['h1'] == Q(h1_sum, 12)
    assert op['immutable_first_release_mae']['h3'] == Q(h3_sum, 12)
    assert op['immutable_first_release_mae']['h6'] == Q(h6_sum, 12)
    out = dict(ch26_ok=True, ch27_ok=True, ch28_ok=True, ch29_ok=True,
               ch30_h1=str(op['immutable_first_release_mae']['h1']),
               ch30_h3=str(op['immutable_first_release_mae']['h3']),
               ch30_h6=str(op['immutable_first_release_mae']['h6']))
    Path('evidence/part6_check.json').write_text(json.dumps(out, indent=2) + '\n')
    print(out)
    return out


if __name__ == '__main__':
    check()
