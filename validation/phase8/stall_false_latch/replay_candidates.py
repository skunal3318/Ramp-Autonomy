#!/usr/bin/env python3
"""Replay the installed stall rule and beam-count candidates over the positive-control sessions
recorded by ../stall_detector_control/freeze_session.py, scored against Gazebo ground truth.

  installed   : mean range change on the preferred LiDAR below 0.05 m, with the gyro yaw override
  both(K,S)   : 'no movement' only if the installed test AND count(K,S) both say so - the rule as implemented
  count(K,S)  : 'no movement' only if NO LiDAR with enough comparable beams has K or more beams whose
                range changed by more than S metres; same yaw override, same window, latch and cooldown

Scoring follows ../stall_detector_control/replay_detectors.py: per-tick false positives on ticks where
ground truth says the robot is moving, justified (true) latches kept, and the node's latch logic run
open-loop on the recorded inputs.

Usage: replay_candidates.py <session.npz> [...]
"""
import os, sys
import numpy as np

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'stall_detector_control'))
from analyze_events import Session, justified          # noqa: E402
from replay_detectors import imu_yaw, rotating_at      # noqa: E402

WINDOW, COOLDOWN, THR, MINB, DEBOUNCE, CMD_MIN, YAW_W, YAW_TH = 5.0, 10.0, 0.05, 30, 0.5, 0.05, 2.0, 0.10


def scan_stats(scans, times, now):
    i = np.searchsorted(times, now, side='right') - 1
    j = np.searchsorted(times, now - WINDOW, side='right') - 1
    if i < 0 or j < 0 or i == j:
        return 0, None, None
    a, b = scans[i], scans[j]
    ok = np.isfinite(a) & np.isfinite(b)
    n = int(ok.sum())
    if not n:
        return 0, None, None
    d = np.abs(a[ok] - b[ok])
    return n, float(d.mean()), d


def run(S, z, rule):
    st, sc, s3t, s3 = z['scan_t'], z['scan'], z['scan360_t'], z['scan360']
    it, iy = imu_yaw(S)
    act = S.act
    cmd_since = below_since = latched_since = None
    latched = prev = False
    ai = 0
    edges, ticks = [], []
    for now in np.sort(np.r_[st, s3t]):
        while ai < len(act) and act[ai, 0] <= now:
            t, vx, wz = act[ai]
            if abs(vx) >= CMD_MIN or abs(wz) >= CMD_MIN:
                below_since = None
                if cmd_since is None:
                    cmd_since = t
            elif below_since is None:
                below_since = t
            elif t - below_since >= DEBOUNCE:
                cmd_since = None
            ai += 1
        n3, m3, d3 = scan_stats(s3, s3t, now)
        nr, mr, dr = scan_stats(sc, st, now)
        have = n3 >= MINB or nr >= MINB
        if rule is None:                                   # installed rule
            no_move = (m3 < THR) if n3 >= MINB else (mr < THR) if nr >= MINB else False
        else:
            k, step = rule[:2]
            moved = any(int((d > step).sum()) >= k for n, d in ((n3, d3), (nr, dr)) if n >= MINB)
            no_move = have and not moved
            if len(rule) > 2:                              # 'both': the installed test must also say no movement
                no_move = no_move and ((m3 < THR) if n3 >= MINB else (mr < THR) if nr >= MINB else False)
        if no_move and abs(np.interp(now, it, iy) - np.interp(now - YAW_W, it, iy)) >= YAW_TH:
            no_move = False
        commanded5 = cmd_since is not None and now - cmd_since >= WINDOW
        ticks.append((now, bool(no_move and have and commanded5), commanded5))
        if latched:
            if (have and not no_move) or (latched_since is not None and now - latched_since >= COOLDOWN):
                latched, latched_since, result = False, None, False
            else:
                result = True
        elif cmd_since is None or now - cmd_since < WINDOW or not have:
            result = False
        else:
            latched = bool(no_move)
            latched_since = now if latched else None
            result = latched
        if result and not prev:
            edges.append(float(now))
        prev = bool(result)
    return edges, ticks


def main():
    rules = [('installed', None), ('both(K=3,S=0.1)', (3, 0.10, 'both'))] + [(f'count(K={k},S={s})', (k, s)) for k in (2, 3, 5) for s in (0.10, 0.15, 0.20)]
    tot = {n: dict(rot=[0, 0], straight=[0, 0], just=[0, 0], sim=[0, 0, 0]) for n, _ in rules}
    live = [0, 0, 0]
    for p in sys.argv[1:]:
        S = Session(p); z = np.load(p, allow_pickle=True)
        live_just = [e for e in S.edges if justified(S, e)]
        live[0] += len(S.edges); live[1] += sum(S.moving_at(e) for e in S.edges); live[2] += len(live_just)
        for name, rule in rules:
            edges, ticks = run(S, z, rule)
            tt = np.array([t for t, _, _ in ticks]); cond = np.array([c for _, c, _ in ticks])
            T = tot[name]
            for t, c, c5 in ticks:
                if c5 and S.moving_at(t):
                    d = T['rot'] if rotating_at(S, t) else T['straight']
                    d[0] += 1; d[1] += c
            for e in live_just:
                k = (tt >= e - 0.3) & (tt <= e + 0.3)
                T['just'][0] += 1; T['just'][1] += bool(cond[k].any()) if k.any() else False
            for e in edges:
                T['sim'][0] += 1; T['sim'][1] += S.moving_at(e); T['sim'][2] += justified(S, e)
    print(f'{len(sys.argv) - 1} sessions; the live node latched {live[0]} times: {live[1]} while moving (false), {live[2]} justified (true)')
    print('FP ticks: stall condition true on ticks commanded >= 5 s where ground truth says the robot is moving')
    print('true latches kept: of the live node\'s justified latches, how many the rule still makes')
    print('sim latches: the latch logic run open-loop on the recorded inputs, total / while moving / justified')
    print(f"{'rule':20s} {'FP ticks, rotating':>20s} {'FP ticks, straight':>22s} {'true latches kept':>18s} {'sim latches':>14s}")
    for name, _ in rules:
        T = tot[name]
        f = lambda d: f'{d[1]}/{d[0]}' + (f' ({100 * d[1] / d[0]:.1f}%)' if d[0] else '')
        print(f"{name:20s} {f(T['rot']):>20s} {f(T['straight']):>22s} {f(T['just']):>18s} {'/'.join(map(str, T['sim'])):>14s}")


if __name__ == '__main__':
    main()
