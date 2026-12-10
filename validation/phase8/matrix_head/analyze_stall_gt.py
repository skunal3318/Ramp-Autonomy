#!/usr/bin/env python3
"""Ground-truth chassis displacement in the 5 s before each motion-stall latch.

Usage: analyze_stall_gt.py [stall_gt_logs dir]
"""
import csv, glob, math, os, re, sys

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stall_gt_logs')
WINDOW_S = 5.0


def at(rows, t):
    return min(rows, key=lambda r: abs(r[0] - t))


for launch in sorted(glob.glob(os.path.join(D, '*_launch.log'))):
    cell = os.path.basename(launch)[:-len('_launch.log')]
    rows = [(float(r['t_wall']), float(r['x']), float(r['y']), float(r['z']), float(r['pitch']))
            for r in csv.DictReader(open(os.path.join(D, cell + '_gt.csv')))]
    print(f'\n=== {cell}: {len(rows)} ground-truth samples')
    for m in re.finditer(r'\[(\d+\.\d+)\] \[motion_stall_detector\]: MOTION STALL CONFIRMED', open(launch).read()):
        t = float(m.group(1)); a, b = at(rows, t - WINDOW_S), at(rows, t)
        d = math.dist(a[1:4], b[1:4])
        kind = 'REAL STALL' if d < 0.05 else 'FALSE LATCH' if d >= 0.5 else 'UNCLEAR'
        print(f'  latch at t={t:.2f}: chassis moved {d:.3f} m in the prior {WINDOW_S:.0f} s ({d / WINDOW_S:.3f} m/s), '
              f'from x={a[1]:.2f} z={a[3]:.2f} to x={b[1]:.2f} z={b[3]:.2f}, pitch {math.degrees(b[4]):+.1f} deg -> {kind}')
