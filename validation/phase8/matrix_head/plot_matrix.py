#!/usr/bin/env python3
"""Draw the verdict grid for the 7-cell matrix from the passN_logs/ result files.

Usage: plot_matrix.py <out.png> [dir holding passN_logs/] [run date]
"""
import os, re, sys
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

if len(sys.argv) < 2:
    raise SystemExit(__doc__)
OUT = sys.argv[1]
D = sys.argv[2] if len(sys.argv) > 2 else os.path.dirname(os.path.abspath(__file__))
DATE = sys.argv[3] if len(sys.argv) > 3 else '2026-12-10'
sys.argv = sys.argv[:1]          # analyze_matrix_head reads its own argv at import
import analyze_matrix_head as A  # noqa: E402
FILL = {'PASS': '#8fd19e', 'MARGINAL': '#f6d365', 'FAIL': '#f1948a'}
INK, MUTED = '#1f2328', '#6b7280'
ROWS = ['sharp / normal friction', 'sharp / 0.45 friction', 'curved / normal friction', 'curved / 0.45 friction']
GRID = {(0, 0): 'sharp_unloaded_normal', (0, 1): 'sharp_loaded_normal', (1, 1): 'sharp_loaded_mu045',
        (2, 0): 'curved_unloaded_normal', (2, 1): 'curved_loaded_normal', (3, 0): 'curved_unloaded_mu045', (3, 1): 'curved_loaded_mu045'}

passes = sorted(p for p in os.listdir(D) if re.fullmatch(r'pass\d+_logs', p))
fig, ax = plt.subplots(figsize=(9.2, 6.2), dpi=110)
for (row, col) in [(r, c) for r in range(4) for c in range(2)]:
    x, y = col, 3 - row
    cell = GRID.get((row, col))
    if cell is None:
        ax.add_patch(Rectangle((x + 0.01, y + 0.02), 0.98, 0.96, color='#f3f4f6'))
        ax.text(x + 0.5, y + 0.5, 'not part of\nthe 7-cell set', ha='center', va='center', color=MUTED, fontsize=11)
        continue
    runs = [A.parse(os.path.join(D, p, cell)) for p in passes]
    verdict = sorted(runs, key=lambda r: r['halts'])[len(runs) // 2]['overall']
    counts = ', '.join(f'{sum(r["overall"] == v for r in runs)} {v}' for v in ('PASS', 'MARGINAL', 'FAIL') if any(r['overall'] == v for r in runs))
    ax.add_patch(Rectangle((x + 0.01, y + 0.02), 0.98, 0.96, color=FILL[verdict]))
    ax.text(x + 0.5, y + 0.70, verdict, ha='center', va='center', color=INK, fontsize=15, fontweight='bold')
    ax.text(x + 0.5, y + 0.44, f'{len(runs)} runs: {counts}', ha='center', va='center', color=INK, fontsize=10.5)
    lo, hi = min(r['halts'] for r in runs), max(r['halts'] for r in runs)
    ax.text(x + 0.5, y + 0.22, f'HALTs {lo if lo == hi else f"{lo}-{hi}"} per run   max|y| {max(r["y"] for r in runs):.2f} m',
            ha='center', va='center', color=INK, fontsize=10.5)
ax.set_xlim(0, 2); ax.set_ylim(0, 4)
ax.set_xticks([0.5, 1.5]); ax.set_xticklabels(['unloaded', 'loaded'], fontsize=13)
ax.set_yticks([3.5, 2.5, 1.5, 0.5]); ax.set_yticklabels(ROWS, fontsize=12)
ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.set_title(f'7-cell matrix (world x friction x payload)\n{len(passes)} runs per cell on the current code, {DATE}', fontsize=14, color=INK)
ax.legend(handles=[Patch(color=FILL[v], label=v) for v in ('PASS', 'MARGINAL', 'FAIL')], loc='upper center', bbox_to_anchor=(0.5, -0.07),
          ncol=3, frameon=False, fontsize=12)
fig.tight_layout()
fig.savefig(OUT)
print(f'wrote {OUT}')
