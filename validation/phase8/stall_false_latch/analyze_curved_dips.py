#!/usr/bin/env python3
"""Classify every stall latch in the curved-cell recordings. Rule in PREREGISTRATION_CURVED_DIPS.md.

Usage: analyze_curved_dips.py [dir of recordings]   (default: curved_dips_logs/)
"""
import bisect, glob, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'curved_dips_logs')
sys.argv = sys.argv[:1]
sys.path.insert(0, HERE)
import analyze_scans as A      # noqa: E402
A.D = D
WINDOW, THR, MINB, GATE = 5.0, 0.05, 30, 0.5


def pose(gt, t):
    return A.nearest(gt, t)


def no_movement(scans, t):
    """The installed rule at time t: every LiDAR with enough comparable beams reads a mean under THR."""
    usable = []
    for seq in scans.values():
        ts = [s[0] for s in seq]
        i, j = bisect.bisect_right(ts, t) - 1, bisect.bisect_right(ts, t - WINDOW) - 1
        if i < 0 or j < 0 or i == j:
            continue
        s = A.stats(seq[j][1], seq[i][1])
        if s['n'] >= MINB:
            usable.append(s['mean'])
    return (bool(usable) and all(m < THR for m in usable)), usable


def main():
    tot = dict(latches=0, false=0, dip=0, real=0, unclear=0)
    for f in sorted(glob.glob(os.path.join(D, '*_scans.jsonl'))):
        cell = os.path.basename(f)[:-len('_scans.jsonl')]
        scans, cmd, gt, latches = A.load(cell)
        halts = next((l.split()[1] for l in open(os.path.join(D, cell + '_result.log')) if l.startswith('halt_count')), '?')
        print(f'{cell}: {len(latches)} stall latch(es), halt_count {halts}')
        for t in latches:
            tot['latches'] += 1
            a, b = pose(gt, t - WINDOW), pose(gt, t)
            disp = math.dist(a[1:4], b[1:4])
            c = pose(gt, t + GATE); after = math.dist(b[1:4], c[1:4])
            at, means = no_movement(scans, t)
            times = sorted(s[0] for seq in scans.values() for s in seq if t < s[0] <= t + GATE)
            back = next((round(x - t, 2) for x in times if not no_movement(scans, x)[0]), None)
            if disp < 0.05:
                kind = 'REAL STALL'; tot['real'] += 1
            elif disp < 0.5:
                kind = 'unclear'; tot['unclear'] += 1
            else:
                tot['false'] += 1
                dip = back is not None and after > 0.02
                tot['dip'] += dip
                kind = 'false latch, SHORT DIP' if dip else 'false latch, not a short dip'
            print(f'   {kind:30s} moved {disp:.2f} m in the 5 s before, {after:.2f} m in the {GATE} s after; '
                  f'means at latch {[round(m, 4) for m in means]}; condition false again after {back} s')
    print(f"\n{tot['latches']} latches: {tot['false']} false, {tot['real']} real, {tot['unclear']} unclear. "
          f"Short dips: {tot['dip']} of {tot['false']} false latches.")


if __name__ == '__main__':
    main()
