#!/usr/bin/env python3
"""Compare the two arms of run_leg3_ab.sh. Criteria are in PREREGISTRATION_LEG3.md.

Usage: analyze_leg3_ab.py   (reads ../stall_detector_control/data/ab{old,new}_normal_*.npz)
"""
import itertools, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
SC = os.path.join(HERE, '..', 'stall_detector_control')
sys.path.insert(0, SC); os.chdir(SC)
from aggregate import normal_report      # noqa: E402


def mann_whitney_exact(a, b):
    """Two-sided exact p for the rank-sum statistic, ties given mid-ranks."""
    allv = sorted(a + b)
    rank = {v: sum(i + 1 for i, x in enumerate(allv) if x == v) / allv.count(v) for v in set(allv)}
    obs = sum(rank[v] for v in a); mean = len(a) * (len(allv) + 1) / 2
    ranks = [rank[v] for v in allv]
    sums = [sum(c) for c in itertools.combinations(ranks, len(a))]
    return sum(abs(s - mean) >= abs(obs - mean) - 1e-9 for s in sums) / len(sums)


old, new = normal_report('abold'), normal_report('abnew')
print(f'sessions: {len(old)} on the detector before the change, {len(new)} on the installed one; completed {sum(r["ok"] for r in old)}/{len(old)} and {sum(r["ok"] for r in new)}/{len(new)}')
for key, name in (('l3_stalled_s', 'seconds stall-latched in leg 3 (gated)'), ('l3_false', 'false latches in leg 3'),
                  ('false', 'false latches, whole session'), ('leg3_s', 'leg-3 duration (s)')):
    a, b = [round(r[key], 1) for r in old], [round(r[key], 1) for r in new]
    print(f'{name:40s} before {a} mean {sum(a) / len(a):.1f} | installed {b} mean {sum(b) / len(b):.1f} | exact Mann-Whitney p = {mann_whitney_exact(a, b):.4f}')
for lab, rows in (('before', old), ('installed', new)):
    print(f'{lab}: leg 3 latched {100 * sum(r["l3_stalled_s"] for r in rows) / sum(r["leg3_s"] for r in rows):.1f} % of its time')
