#!/usr/bin/env python3
"""Does any scan statistic separate a moving robot from a stuck one?

For every scan, compare it with the scan 5 s earlier (the detector's own window) and
label the window from ground truth: MOVING if the chassis travelled 0.5 m or more,
STUCK if under 0.05 m. Only windows commanded throughout are kept, since those are
the only ones the detector evaluates.

Usage: analyze_scans.py [record_logs dir]
"""
import bisect, csv, glob, json, math, os, re, statistics, sys

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), 'record_logs')
WINDOW_S, MIN_BEAMS, CMD_MIN = 5.0, 30, 0.05


def load(cell):
    scans = {'scan': [], 'scan_360': []}; cmd = []
    for line in open(os.path.join(D, cell + '_scans.jsonl')):
        row = json.loads(line)
        if row['k'] in scans: scans[row['k']].append((row['t'], row['r']))
        elif row['k'] == 'cmd': cmd.append((row['t'], abs(row['vx']) >= CMD_MIN or abs(row['wz']) >= CMD_MIN, row['vx'], row['wz']))
    gt = [(float(r['t_wall']), float(r['x']), float(r['y']), float(r['z']), float(r['yaw'])) for r in csv.DictReader(open(os.path.join(D, cell + '_gt.csv')))]
    latches = [float(m.group(1)) for m in re.finditer(r'\[(\d+\.\d+)\] \[motion_stall_detector\]: MOTION STALL CONFIRMED', open(os.path.join(D, cell + '_launch.log')).read())]
    return scans, cmd, gt, latches


def nearest(seq, t):
    i = bisect.bisect_left([s[0] for s in seq], t)
    return min(seq[max(0, i - 1):i + 1], key=lambda s: abs(s[0] - t))


def stats(a, b):
    d = [abs(x - y) for x, y in zip(a, b) if x is not None and y is not None]
    appeared = sum((x is None) != (y is None) for x, y in zip(a, b))     # beams that gained or lost a return
    if not d: return dict(n=0, mean=float('nan'), n05=0, n10=0, mx=float('nan'), appeared=appeared)
    return dict(n=len(d), mean=sum(d) / len(d), n05=sum(v > 0.05 for v in d), n10=sum(v > 0.10 for v in d), mx=max(d), appeared=appeared)


def windows(cell):
    scans, cmd, gt, latches = load(cell)
    ct = [c[0] for c in cmd]
    out = []
    for key in scans:
        seq = scans[key]; ts = [s[0] for s in seq]
        for t, r in seq:
            j = bisect.bisect_right(ts, t - WINDOW_S) - 1
            if j < 0: continue
            lo, hi = bisect.bisect_left(ct, t - WINDOW_S), bisect.bisect_right(ct, t)
            c = cmd[lo:hi]
            if len(c) < 20 or not all(x[1] for x in c): continue
            a, b = nearest(gt, t - WINDOW_S), nearest(gt, t)
            disp = math.dist(a[1:4], b[1:4]); dyaw = abs(math.atan2(math.sin(b[4] - a[4]), math.cos(b[4] - a[4])))
            straight = all(abs(x[3]) < CMD_MIN for x in c)
            s = stats(seq[j][1], r); s.update(sensor=key, t=t, disp=disp, dyaw=dyaw, straight=straight,
                                             label='MOVING' if disp >= 0.5 else 'STUCK' if disp < 0.05 and dyaw < 0.05 else 'between')
            out.append(s)
    return out, latches


def q(v, p):
    v = sorted(v); return v[min(len(v) - 1, int(p * len(v)))]


def main():
    allw = []
    for f in sorted(glob.glob(os.path.join(D, '*_scans.jsonl'))):
        cell = os.path.basename(f)[:-len('_scans.jsonl')]
        w, latches = windows(cell); allw += [dict(x, cell=cell) for x in w]
        print(f'\n=== {cell}: {len(latches)} latch(es)')
        for sensor in ('scan_360', 'scan'):
            for label in ('MOVING', 'STUCK'):
                g = [x for x in w if x['sensor'] == sensor and x['label'] == label]
                if not g: print(f'  {sensor:8s} {label:6s} no windows'); continue
                ok = [x for x in g if x['n'] >= MIN_BEAMS]
                line = f'  {sensor:8s} {label:6s} {len(g):4d} windows, {len(ok):4d} with >= {MIN_BEAMS} comparable beams'
                if ok:
                    line += (f' | mean diff min/med/max {min(x["mean"] for x in ok):.4f}/{statistics.median(x["mean"] for x in ok):.4f}/{max(x["mean"] for x in ok):.4f}'
                             f' | beams>0.05 min/med/max {min(x["n05"] for x in ok)}/{statistics.median(x["n05"] for x in ok):.0f}/{max(x["n05"] for x in ok)}'
                             f' | beams>0.10 min/med/max {min(x["n10"] for x in ok)}/{statistics.median(x["n10"] for x in ok):.0f}/{max(x["n10"] for x in ok)}'
                             f' | n beams med {statistics.median(x["n"] for x in ok):.0f}')
                print(line)
        for t in latches:
            for sensor in ('scan_360', 'scan'):
                g = [x for x in w if x['sensor'] == sensor]
                if not g: continue
                x = min(g, key=lambda x: abs(x['t'] - t))
                if abs(x['t'] - t) > 0.3: continue
                print(f'  latch {t:.1f} {sensor:8s}: gt disp {x["disp"]:.3f} m ({x["label"]}), n {x["n"]}, mean diff {x["mean"]:.4f}, beams>0.05 {x["n05"]}, beams>0.10 {x["n10"]}, max {x["mx"]:.3f}, gained/lost {x["appeared"]}')

    print('\n=== all cells, /scan fallback windows the detector would act on (scan_360 below the beam floor is assumed; see per-cell lines)')
    for label in ('MOVING', 'STUCK'):
        g = [x for x in allw if x['sensor'] == 'scan' and x['label'] == label and x['n'] >= MIN_BEAMS]
        if not g: continue
        below = sum(x['mean'] < 0.05 for x in g)
        print(f'  {label:6s} {len(g)} windows: current rule (mean diff < 0.05) says "no movement" in {below} ({100 * below / len(g):.0f}%)')
        for name in ('mean', 'n05', 'n10', 'mx'):
            v = [x[name] for x in g]
            print(f'      {name:5s} p05 {q(v, 0.05):.4g}  p50 {q(v, 0.5):.4g}  p95 {q(v, 0.95):.4g}  max {max(v):.4g}')
        st = [x for x in g if x['straight']]
        print(f'      straight-commanded windows: {len(st)}; of those "no movement" by the current rule: {sum(x["mean"] < 0.05 for x in st)}')


if __name__ == '__main__':
    main()


def rules():
    """Replay the detector's sensor choice on every window, old rule against the candidate."""
    K, STEP = 3, 0.10
    print(f'\n=== combined two-sensor verdict per window: current rule against the candidate (>= {K} beams changed by > {STEP} m on either sensor)')
    tot = {}
    for f in sorted(glob.glob(os.path.join(D, '*_scans.jsonl'))):
        cell = os.path.basename(f)[:-len('_scans.jsonl')]
        w, _ = windows(cell)
        ring = sorted((x for x in w if x['sensor'] == 'scan_360'), key=lambda x: x['t']); rt = [x['t'] for x in ring]
        for x in (x for x in w if x['sensor'] == 'scan' and x['label'] in ('MOVING', 'STUCK')):
            i = bisect.bisect_left(rt, x['t']); cand = ring[max(0, i - 1):i + 1]
            r = min(cand, key=lambda y: abs(y['t'] - x['t'])) if cand else None
            if r is not None and abs(r['t'] - x['t']) > 0.15: r = None
            if r is not None and r['n'] >= MIN_BEAMS: old = r['mean'] < 0.05
            elif x['n'] >= MIN_BEAMS: old = x['mean'] < 0.05
            else: continue
            have = [y for y in (r, x) if y is not None and y['n'] >= MIN_BEAMS]
            new = not any(y['n10'] >= K for y in have)
            for key in ((cell, x['label']), ('ALL', x['label'])):
                a = tot.setdefault(key, [0, 0, 0]); a[0] += 1; a[1] += old; a[2] += new
    for (cell, label), (n, old, new) in sorted(tot.items()):
        print(f'  {cell:30s} {label:6s} {n:5d} windows: "no movement" under the current rule {old:4d}, under the candidate {new:4d}')


if __name__ == '__main__':
    rules()
