#!/usr/bin/env python3
"""Where do ground truth and odometry part on the ramp-1 and ramp-2 ascent legs?

Compares the delivery missions (payload on the side chute) with the two-ramp trips
(payload lumped on the centreline, or none) over the same two legs:
  - steady flat driving in EXIT: ground-truth distance against odometry distance over 2 s
    windows, the mean commanded yaw rate, and the ground-truth lateral offset;
  - the change in (ground truth - odometry) across each HALT stop and restart on the flat.

Usage: analyze_leg_disagreement.py <run.json> [...]
"""
import json, sys
import numpy as np

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
for path in sys.argv[1:]:
    d = json.load(open(path))
    gz = np.array([g[:4] for g in d['gz']]); S = d['samples']; cmd = np.array(d['cmd'])
    st = np.array([s['t'] for s in S]); ox = np.array([s['odom_x'] for s in S])
    state = np.array([s['state'] for s in S]); pitch = np.array([s['pitch'] for s in S]); vx = np.array([s['vx'] for s in S])
    L2, L3 = d['legs'][1], d['legs'][2]
    gx = np.interp(st, gz[:, 0], gz[:, 1]); gy = np.interp(st, gz[:, 0], gz[:, 2])
    ok = (st >= L2['t0']) & (st <= L3['t1']) & (state == 'EXIT') & (np.abs(pitch) < 0.5) & (vx > 0.4)
    dg, do, wz = [], [], []
    for i in np.where(ok)[0]:
        j = i + 4
        if j < len(st) and ok[i:j + 1].all():
            dg.append(np.hypot(gx[j] - gx[i], gy[j] - gy[i])); do.append(ox[j] - ox[i])
            m = (cmd[:, 0] >= st[i]) & (cmd[:, 0] <= st[j]); wz.append(cmd[m, 2].mean() if m.any() else np.nan)
    dg, do, wz = map(np.array, (dg, do, wz))
    err = lambda t: np.interp(t, gz[:, 0], gz[:, 1]) - np.interp(t, st, ox)
    T = [x for x in d['transitions'] if L2['t0'] <= x['t'] <= L3['t1'] and abs(x['pitch']) < 1.0]
    stop = sum(err(x['t'] + 3) - err(x['t'] - 1) for x in T if x['to'] == 'HALT')
    start = sum(err(x['t'] + 4) - err(x['t'] - 0.5) for x in T if x['frm'] == 'HALT')
    print(f"{path.split('/')[-1]:18s} legs 2+3 gt-odom {L2['gt_minus_odom'] + L3['gt_minus_odom']:+.3f} m | steady flat: odometry over-reads "
          f"{100 * (1 - dg.sum() / do.sum()):.2f} % over {len(dg)} windows, mean commanded yaw rate {np.nanmean(wz):+.4f} rad/s, "
          f"gt y {gy[ok].min():+.2f}..{gy[ok].max():+.2f} m | flat HALT stops {stop:+.3f} m, restarts {start:+.3f} m")
