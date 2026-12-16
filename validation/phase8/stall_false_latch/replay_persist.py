#!/usr/bin/env python3
"""Replay a persistence gate on the installed (either-LiDAR) stall rule: latch only once
'no movement' has held without a break for P seconds. P = 0 is the installed detector.

Per P, against Gazebo ground truth: open-loop latches (all / while moving / justified),
and for each blocked episode of 2 s or more how long after its start the first latch
comes. Unlatching, window, cooldown and the gyro override are as installed.

Usage: replay_persist.py <session.npz> [...]
"""
import os, sys
import numpy as np

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay_either as R                                    # noqa: E402
from analyze_events import Session, justified, blocked_episodes   # noqa: E402

PS = (0.0, 0.25, 0.5, 1.0, 2.0)
tot = {p: [0, 0, 0] for p in PS}; lat = {p: [] for p in PS}; missed = {p: 0 for p in PS}
for path in sys.argv[1:]:
    S = Session(path); z = np.load(path, allow_pickle=True)
    eps = []
    if '_freeze_' in path:
        for ev in S.events:
            if ev['ok'] and 't_obs_end' in ev:
                eps += blocked_episodes(S, ev['t_done'] + 0.3, ev['t_obs_end'])
    base = None
    for p in PS:
        edges, _ = R.run(S, z, True, persist=p)
        tot[p][0] += len(edges); tot[p][1] += sum(S.moving_at(e) for e in edges); tot[p][2] += sum(justified(S, e) for e in edges)
        first = [next((e - a for e in edges if a + 2.0 <= e <= b + 0.3), None) for a, b in eps]
        if p == 0.0:
            base = first
        for f0, f in zip(base, first):
            if f0 is not None:                       # an episode the installed rule latches
                if f is None: missed[p] += 1
                else: lat[p].append(f)
print(f'{len(sys.argv) - 1} sessions')
print(f"{'persist s':>9s} {'latches all/moving/justified':>30s} {'episodes latched':>17s} {'no longer latched':>18s} {'latency median / max s':>24s}")
for p in PS:
    l = lat[p]
    print(f"{p:9.2f} {'/'.join(map(str, tot[p])):>30s} {len(l):17d} {missed[p]:18d} {np.median(l):12.2f} / {max(l):.2f}")
