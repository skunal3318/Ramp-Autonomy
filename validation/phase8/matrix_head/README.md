# The 7-cell matrix on the current code (2026-12-10)

The published matrix dated from 2026-09-20. The slip persistence gate, the multi-ramp
state machine fix and the crest trigger change all landed after it, and two later
regressions (`../halt_loop/` run 9, `../fsm_multiramp/` run 12) gave different
HALT-count verdicts. This run states what the code does now.

Criteria were written first: `PREREGISTRATION.md`.

## What was run

Six passes of the 7 cells, 42 runs, at commit `10b38b1`. `run_matrix_head.sh` calls
`../run_matrix_regression_cleanhost.sh` unchanged: the same cells, the same
`validation_test_ekf_groundtruth.py`, the same 220 s cap, the same thresholds.

Host: 12-core laptop, mains power, `performance` profile, headless. The guard was clean
before every cell. Minimum real-time factor 0.998 to 1.000, nothing starved, no lost
nodes, no pass stopped by the guard.

## Result

| Cell | Verdicts over 6 runs | HALTs per run | Max \|y\| | Completed | Descent travel |
|---|---|---|---|---|---|
| sharp / normal / unloaded | 6 MARGINAL | 1, 1, 1, 1, 2, 1 | 0.02 m | 3 of 3 | 5.59-5.73 m |
| sharp / normal / loaded | 6 MARGINAL | 1, 1, 1, 1, 1, 1 | 0.02 m | 3 of 3 | 5.67-5.77 m |
| sharp / 0.45 / loaded | 6 MARGINAL | 1, 1, 1, 1, 1, 1 | 0.02 m | 3 of 3 | 5.60-5.77 m |
| curved / normal / unloaded | 2 PASS, 4 MARGINAL | 1, 1, 0, 0, 1, 1 | 0.02 m | 3 of 3 | 5.55-5.63 m |
| curved / 0.45 / unloaded | 2 PASS, 4 MARGINAL | 1, 1, 0, 1, 0, 1 | 0.04 m | 3 of 3 | 5.61-5.63 m |
| curved / normal / loaded | 1 PASS, 5 MARGINAL | 1, 1, 1, 1, 1, 0 | 0.02 m | 3 of 3 | 5.59-5.79 m |
| curved / 0.45 / loaded | 1 PASS, 5 MARGINAL | 0, 1, 1, 2, 1, 1 | 0.02 m | 3 of 3 | 5.58-5.74 m |

6 PASS, 36 MARGINAL, 0 FAIL. By the median-HALT rule every cell is MARGINAL.

Every run passes the ground-truth ascent gate, reaches the descent and stays on the
centreline. The ascent disagreement between ground truth and odometry is -0.139 to
-0.156 m against a 0.5 m tolerance.

Completion is counted on passes 4 to 6 only, 21 of 21. Passes 1 to 3 ran without
`GT_TRACE=1`, so their logs hold no descent samples and travel cannot be computed for
them. That was an omission in the wrapper and is recorded as a dated amendment in the
pre-registration. Their verdicts are measured and are in the table.

## Against the 2026-09-20 matrix

| Cell | 2026-09-20, one run | Now, six runs |
|---|---|---|
| sharp / normal / unloaded | MARGINAL, 6 HALTs | MARGINAL, 1-2 |
| sharp / normal / loaded | FAIL, 8 HALTs | MARGINAL, 1 |
| sharp / 0.45 / loaded | MARGINAL, 4 HALTs | MARGINAL, 1 |
| curved / normal / unloaded | MARGINAL, 1 HALT | MARGINAL, 0-1 |
| curved / 0.45 / unloaded | MARGINAL, 4 HALTs | MARGINAL, 0-1 |
| curved / normal / loaded | PASS, 0 HALTs | MARGINAL, 0-1 |
| curved / 0.45 / loaded | MARGINAL, 5 HALTs | MARGINAL, 0-2 |

The FAIL is gone and HALT counts fell from 0-8 to 0-2. No cell passes reliably: the one
September PASS reads MARGINAL in 5 of 6 runs.

## Why every cell is MARGINAL: one false stall latch

The state machine logged 40 HALT entries across the 42 runs. All 40 are motion-stall
latches. None is a slip or margin HALT.

`stall_gt_check.sh` repeated one sharp and one curved cell with a ground-truth pose
recorder running, and `analyze_stall_gt.py` read the chassis displacement over the 5 s
before each latch. The criterion was fixed beforehand: under 0.05 m is a real stall,
0.5 m or more is a false latch.

| Cell | Where | Chassis moved in the prior 5 s | |
|---|---|---|---|
| sharp / normal / loaded | flat approach, reaching the ramp foot (x 2.65 to 3.88) | 1.232 m, 0.246 m/s | false latch |
| curved / normal / loaded | flat platform after the crest (x 8.13 to 9.38) | 1.255 m, 0.251 m/s | false latch |

Both latches fired on a robot moving at its commanded speed. This is the detector's
documented blind spot, straight travel over a flat floor where the profiling LiDAR sees
the same scan whatever the robot does (`docs/known-limitations.md`, and the comment
above `YAW_EVIDENCE_WINDOW_S` in `motion_stall_detector_node.py`). On the sharp cells it
costs about 5 s per run. On the curved cells it clears within about 0.1 s.

Two latches were captured, one per world. A first curved repeat had no HALT and so no
latch to measure. The other 38 latches were not measured against ground truth; they
occur at the same times and in the same states.

## Limits

- One host, one day. Six runs per cell, three of them with completion measured.
- The state machine logged 40 HALT entries and the test script counted 38. The two
  extra were not traced.
- The round trips, the two-ramp trip and the delivery mission were not re-run here.

## Files

`PREREGISTRATION.md`, `run_matrix_head.sh`, `analyze_matrix_head.py`,
`matrix_head_analysis.txt`, `plot_matrix.py` (writes
`docs/images/results/matrix_result.png`), `stall_gt_check.sh`, `analyze_stall_gt.py`,
`stall_gt_analysis.txt`. Per-run logs are in `passN_logs/` and `stall_gt_logs/`, which
are not tracked.
