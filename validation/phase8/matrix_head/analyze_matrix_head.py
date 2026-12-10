#!/usr/bin/env python3
"""Tabulate the three-pass 7-cell matrix. Criteria are in PREREGISTRATION.md.

Usage: analyze_matrix_head.py [dir holding passN_logs/]   (default: this directory)
"""
import json, os, re, statistics, sys

D = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
CELLS = [('sharp / normal / unloaded', 'sharp_unloaded_normal'), ('sharp / normal / loaded', 'sharp_loaded_normal'),
         ('sharp / 0.45 / loaded', 'sharp_loaded_mu045'), ('curved / normal / unloaded', 'curved_unloaded_normal'),
         ('curved / 0.45 / unloaded', 'curved_unloaded_mu045'), ('curved / normal / loaded', 'curved_loaded_normal'),
         ('curved / 0.45 / loaded', 'curved_loaded_mu045')]
RANK = {'PASS': 0, 'MARGINAL': 1, 'FAIL': 2}


def parse(base):
    """Same fields and completion rule as crest_freeze/analyze_reverify.py."""
    t = open(base + '_result.log').read()
    g = lambda k: (re.search(rf'^{k}: (.*)$', t, re.M) or [None, ''])[1]
    h = json.load(open(base + '_health.json'))
    y = re.search(r'max \|y\|=([\d.]+)', g('ground_truth_verdict'))
    tr = re.search(r'gt_trace_json: (.*)', t)
    tr = json.loads(tr.group(1)) if tr else []
    r = dict(overall=g('overall_verdict'), asc=g('ascent_verdict').split(' (')[0], des=g('descent_verdict'),
             gt=g('ground_truth_verdict').split(' (')[0], halts=int(g('halt_count') or -1),
             y=float(y.group(1)) if y else float('nan'), travel=(tr[0][1] - tr[-1][1]) if len(tr) > 1 else float('nan'),
             dis=float(g('ascent_gt_vs_odom_disagreement_m') or 'nan'), rtf=h['min_rtf'], starved=h['starved'], lost=h['lost_nodes'],
             states=' > '.join(m.group(1) for m in re.finditer(r"'->', '(\w+)'\)", t) if m.group(1) != 'HALT'))
    r['complete'] = r['asc'] == 'PASS' and r['travel'] >= 4.5 and r['y'] <= 1.5
    return r


def main():
    passes = sorted(p for p in os.listdir(D) if re.fullmatch(r'pass\d+_logs', p))
    print(f'passes: {", ".join(passes)}')
    total = done = 0
    for title, cell in CELLS:
        runs = [parse(os.path.join(D, p, cell)) for p in passes if os.path.exists(os.path.join(D, p, cell + '_result.log'))]
        traced = [r for r in runs if r['travel'] == r['travel']]   # completion needs the ground-truth trace (GT_TRACE=1)
        total += len(traced); done += sum(r['complete'] for r in traced)
        med = sorted(runs, key=lambda r: r['halts'])[len(runs) // 2]
        print(f'\n=== {title}: median-HALT verdict {med["overall"]}, completed {sum(r["complete"] for r in traced)}/{len(traced)} '
              f'of the runs with a trace ({len(runs)} runs in all)')
        for p, r in zip(passes, runs):
            print(f'  {p[:5]}: {r["overall"]:8s} ascent {r["asc"]} descent {r["des"]} gt {r["gt"]}  HALTs {r["halts"]}  max|y| {r["y"]:.2f} m  '
                  f'travel {r["travel"]:.2f} m  asc gt-odom {r["dis"]:+.3f} m  min RTF {r["rtf"]}  starved {r["starved"]}  lost {r["lost"]}')
            print(f'         {r["states"]}')
        print(f'  HALTs {[r["halts"] for r in runs]} median {statistics.median(r["halts"] for r in runs)}; '
              f'worst verdict {max((r["overall"] for r in runs), key=RANK.get)}')
    print(f'\nall cells: {done}/{total} completions, counted on the runs with a ground-truth trace')


if __name__ == '__main__':
    main()
