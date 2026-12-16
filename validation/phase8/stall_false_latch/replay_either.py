#!/usr/bin/env python3
"""Replay the 'either sensor' rule against the installed one.

  installed : mean range change below 0.05 m on /scan_360 if it has 30 comparable beams, else on /scan
  either    : 'no movement' only if EVERY LiDAR with 30 comparable beams has a mean below 0.05 m

Three checks, all against Gazebo ground truth:
  1. construction-site sessions: false-positive ticks, true latches kept, open-loop latches
  2. the same sessions: how long after a blocked episode starts each rule first latches
  3. ramp-world recordings (record_logs/): 'no movement' verdicts on MOVING and STUCK windows

Usage: replay_either.py <session.npz> [...]
"""
import bisect, glob, os, sys
import numpy as np

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'stall_detector_control'))
sys.path.insert(0, HERE)
from analyze_events import Session, justified, blocked_episodes      # noqa: E402
from replay_detectors import imu_yaw, rotating_at                     # noqa: E402
import replay_candidates as rc                                         # noqa: E402
import analyze_scans as scans                                          # noqa: E402

THR, MINB = rc.THR, rc.MINB
scans.D = os.path.join(HERE, 'record_logs')      # analyze_scans takes its directory from argv; point it at the recordings


def run(S, z, either, persist=0.0):
    """replay_candidates.run with the scan verdict swapped; latch, cooldown, window and yaw override are its own."""
    if not either and not persist:
        return rc.run(S, z, None)
    st, sc, s3t, s3 = z['scan_t'], z['scan'], z['scan360_t'], z['scan360']
    it, iy = imu_yaw(S)
    act = S.act
    cmd_since = below_since = latched_since = None
    latched = prev = False
    still_since = None            # start of the current unbroken run of 'no movement'
    ai = 0
    edges, ticks = [], []
    for now in np.sort(np.r_[st, s3t]):
        while ai < len(act) and act[ai, 0] <= now:
            t, vx, wz = act[ai]
            if abs(vx) >= rc.CMD_MIN or abs(wz) >= rc.CMD_MIN:
                below_since = None
                if cmd_since is None:
                    cmd_since = t
            elif below_since is None:
                below_since = t
            elif t - below_since >= rc.DEBOUNCE:
                cmd_since = None
            ai += 1
        n3, m3, _ = rc.scan_stats(s3, s3t, now)
        nr, mr, _ = rc.scan_stats(sc, st, now)
        usable = [m for n, m in ((n3, m3), (nr, mr)) if n >= MINB]
        have = bool(usable)
        no_move = have and all(m < THR for m in usable)
        if no_move and abs(np.interp(now, it, iy) - np.interp(now - rc.YAW_W, it, iy)) >= rc.YAW_TH:
            no_move = False
        commanded5 = cmd_since is not None and now - cmd_since >= rc.WINDOW
        still_since = (still_since if still_since is not None else now) if no_move else None
        held = no_move and now - still_since >= persist      # persist = 0 is the rule as installed
        ticks.append((now, bool(held and have and commanded5), commanded5))
        if latched:
            if (have and not no_move) or (latched_since is not None and now - latched_since >= rc.COOLDOWN):
                latched, latched_since, result = False, None, False
            else:
                result = True
        elif cmd_since is None or now - cmd_since < rc.WINDOW or not have:
            result = False
        else:
            latched = bool(held)
            latched_since = now if latched else None
            result = latched
        if result and not prev:
            edges.append(float(now))
        prev = bool(result)
    return edges, ticks


def sessions(paths):
    tot = {k: dict(rot=[0, 0], straight=[0, 0], just=[0, 0], sim=[0, 0, 0]) for k in (False, True)}
    lat = []
    for p in paths:
        S = Session(p); z = np.load(p, allow_pickle=True)
        live_just = [e for e in S.edges if justified(S, e)]
        res = {k: run(S, z, k) for k in (False, True)}
        for k, (edges, ticks) in res.items():
            tt = np.array([t for t, _, _ in ticks]); cond = np.array([c for _, c, _ in ticks]); T = tot[k]
            for t, c, c5 in ticks:
                if c5 and S.moving_at(t):
                    d = T['rot'] if rotating_at(S, t) else T['straight']
                    d[0] += 1; d[1] += c
            for e in live_just:
                m = (tt >= e - 0.3) & (tt <= e + 0.3)
                T['just'][0] += 1; T['just'][1] += bool(cond[m].any()) if m.any() else False
            for e in edges:
                T['sim'][0] += 1; T['sim'][1] += S.moving_at(e); T['sim'][2] += justified(S, e)
        if '_freeze_' in p:
            for ev in S.events:
                if not ev['ok'] or 't_obs_end' not in ev:
                    continue
                for a, b in blocked_episodes(S, ev['t_done'] + 0.3, ev['t_obs_end']):
                    first = lambda edges: next((round(e - a, 2) for e in edges if a + 2.0 <= e <= b + 0.3), None)
                    lat.append((os.path.basename(p), ev['kind'], round(b - a, 1), first(S.edges), first(res[False][0]), first(res[True][0])))
    f = lambda d: f'{d[1]}/{d[0]}' + (f' ({100 * d[1] / d[0]:.1f}%)' if d[0] else '')
    print(f'1. {len(paths)} construction-site sessions')
    print(f"   {'rule':10s} {'FP ticks, rotating':>20s} {'FP ticks, straight':>22s} {'true latches kept':>18s} {'sim latches all/moving/justified':>34s}")
    for k, name in ((False, 'installed'), (True, 'either')):
        T = tot[k]
        print(f"   {name:10s} {f(T['rot']):>20s} {f(T['straight']):>22s} {f(T['just']):>18s} {'/'.join(map(str, T['sim'])):>34s}")
    print('\n2. blocked episodes the live node latched, or 8 s and longer: seconds from episode start to the first latch')
    print(f"   {'session':34s} {'event':13s} {'length':>7s} {'live':>7s} {'installed':>10s} {'either':>7s}")
    worse = 0
    for name, kind, length, live, old, new in lat:
        if live is None and length < 8.0:
            continue
        print(f'   {name:34s} {kind:13s} {length:7.1f} {str(live):>7s} {str(old):>10s} {str(new):>7s}')
        worse += (old is not None) and (new is None or new > old + 0.3)
    print(f'   episodes where either latches later than installed by more than 0.3 s, or not at all: {worse}')


def ramp_worlds():
    print('\n3. ramp-world recordings: "no movement" verdicts per window')
    tot = {}
    for f in sorted(glob.glob(os.path.join(scans.D, '*_scans.jsonl'))):
        cell = os.path.basename(f)[:-len('_scans.jsonl')]
        w, _ = scans.windows(cell)
        ring = sorted((x for x in w if x['sensor'] == 'scan_360'), key=lambda x: x['t']); rt = [x['t'] for x in ring]
        for x in (x for x in w if x['sensor'] == 'scan' and x['label'] in ('MOVING', 'STUCK')):
            i = bisect.bisect_left(rt, x['t']); cand = ring[max(0, i - 1):i + 1]
            r = min(cand, key=lambda y: abs(y['t'] - x['t'])) if cand else None
            if r is not None and abs(r['t'] - x['t']) > 0.15:
                r = None
            have = [y for y in (r, x) if y is not None and y['n'] >= MINB]
            if not have:
                continue
            a = tot.setdefault((cell, x['label']), [0, 0, 0])
            a[0] += 1; a[1] += have[0]['mean'] < THR; a[2] += all(y['mean'] < THR for y in have)
    for (cell, label), (n, old, new) in sorted(tot.items()):
        print(f'   {cell:30s} {label:6s} {n:4d} windows: installed {old:3d}, either {new:3d}')


if __name__ == '__main__':
    sessions(sys.argv[1:])
    ramp_worlds()
