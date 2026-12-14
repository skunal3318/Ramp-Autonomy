#!/usr/bin/env python3
"""For each true latch the installed rule made, when would count(K,S) first see 'no movement'?

The open-loop replay stops being informative once the live node latches, because HALT zeroes the
command. The scans keep coming though, and the chassis stays caged, so the scan-side verdict of a
candidate can still be read after the live latch. This ignores the 5 s commanded clock.

Usage: missed_latches.py K S <session.npz> [...]
"""
import os, sys
import numpy as np

if len(sys.argv) < 4:
    raise SystemExit(__doc__)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stall_detector_control'))
from analyze_events import Session, justified   # noqa: E402
from replay_candidates import scan_stats, MINB  # noqa: E402

K, STEP = int(sys.argv[1]), float(sys.argv[2])
delays = []
for p in sys.argv[3:]:
    S = Session(p); z = np.load(p, allow_pickle=True)
    for e in (e for e in S.edges if justified(S, e)):
        first = None
        for now in z['scan_t'][(z['scan_t'] >= e - 0.3) & (z['scan_t'] <= e + 12.0)]:
            got = [(n, d) for n, _, d in (scan_stats(z['scan360'], z['scan360_t'], now), scan_stats(z['scan'], z['scan_t'], now)) if n >= MINB]
            if got and not any(int((d > STEP).sum()) >= K for _, d in got):
                first = now; break
        n3, _, d3 = scan_stats(z['scan360'], z['scan360_t'], e); nr, _, dr = scan_stats(z['scan'], z['scan_t'], e)
        c = lambda n, d: f'{int((d > STEP).sum())}/{n}' if n else '-'
        delay = None if first is None else first - e
        delays.append(delay)
        print(f'{os.path.basename(p):32s} latch at +{e - S.tt[0]:6.1f} s  beams>{STEP} ring {c(n3, d3):>7s} profile {c(nr, dr):>7s}  '
              f'candidate sees no movement {"never within 12 s" if delay is None else f"{max(0.0, delay):.1f} s after the live latch"}')
d = [max(0.0, x) for x in delays if x is not None]
print(f'\n{len(delays)} true latches: candidate agrees within 0.3 s in {sum(x <= 0.3 for x in d)}, later in {sum(x > 0.3 for x in d)} '
      f'(max {max(d):.1f} s), never within 12 s in {sum(x is None for x in delays)}')
