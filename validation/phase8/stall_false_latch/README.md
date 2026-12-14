# Stall detector false latches: one fix rejected, one narrower fix installed

The matrix in `../matrix_head/` is MARGINAL in every cell because of motion-stall
latches on a moving robot. This folder finds why and tries two fixes. Counting changed
beams failed its own criterion. Reading movement from either LiDAR passed and is
installed; it clears the sharp world and nothing else.

## Why the detector false-latches
`record_cells.sh` and `analyze_scans.py` recorded both LiDARs through one sharp and one
curved cell (`scan_analysis.txt`). The detector averages the range change over all
comparable beams and calls under 0.05 m "no movement".

- Sharp, flat approach: `/scan_360` had exactly 30 comparable beams, the minimum, with
  a mean of 0.028 m, and was preferred over `/scan`, which read 0.144 m.
- Curved, platform: `/scan` mean 0.0491 m, with 17 beams changed by more than 0.10 m.
- Stuck windows (10): mean 0.010-0.011 m, no beam over 0.10 m. Moving windows (1027):
  3 or more beams over 0.10 m in every one.

## First candidate: counting changed beams (rejected)
"No movement" additionally requires fewer than 3 beams changed by more than 0.10 m on
any LiDAR with 30 comparable beams. Criteria were written first, in
`PREREGISTRATION.md`. The candidate is kept as
`motion_stall_detector_node.BEAMCOUNT_CANDIDATE.py`; it is not installed.

## Result: criterion 1 failed
Live runs, 2026-12-10, mains power, guard clean, `HG_LOW_RTF` at its default.

| step | result |
|---|---|
| Real wedge (criterion 2) | passed: 5 stall confirmations, `FAIL: DID_NOT_REACH_PLATFORM` |
| Positive control (criterion 1) | **failed** after 4 of 12 sessions |
| Matrix (criterion 3) | not run |

All 8 scorable freezes were latched, but the long arc freeze took 10.09 s and 10.73 s,
once in each freeze session, against the 8 s deadline. The installed detector's worst
case over 18 freezes is 5.05 s. One miss fails the change, so the run stopped there and
the remaining sessions and the matrix were not run.

Ground truth shows the cause. In both episodes the pinned chassis crept about 6 degrees
in yaw and 5 cm between 2 s and 6 s after the freeze began, then went still. The latch
came 4 to 5 s after the creep ended. That a few degrees of yaw moves 3 or more beams by
0.10 m in a cluttered scene is the likely mechanism; it was not replayed beam by beam.

Reported, not gated, from the two normal sessions: 8 false latches per session against
12.2, and 26.8 % of leg 3 spent latched against 27.4 %. Session 73 was interrupted and
is not counted (`positive_control_beamcount_partial.txt`).

## Second candidate: movement on either LiDAR (installed)
"No movement" now needs a mean change under 0.05 m on every LiDAR with 30 comparable
beams, not only on `/scan_360`. No new threshold. Criteria are in
`PREREGISTRATION_EITHER.md`, the offline replay in `replay_either.txt`.
Detector sha256 48625b76906f0bef... before, 7e56215a8374a9fa... after.

Live runs, 2026-12-14, mains power, `performance` profile, guard clean, `HG_LOW_RTF`
at its default, no session or cell repeated.

| criterion | result |
|---|---|
| 1. Positive control, 6 freeze and 6 normal sessions | passed: 25 of 25 freezes latched, worst latency 5.3 s against 8.0 s, no false latch while rotating |
| 2. Real wedge | passed: 4 stall latches, `FAIL: DID_NOT_REACH_PLATFORM`, 0.03 m of 2.4 m |
| 3. Matrix, three passes | passed: 21 of 21 ascents and completions, travel 5.58-5.80 m, max abs y 0.05 m, no FAIL |

Matrix HALTs per cell, six baseline runs from `../matrix_head/` against three now
(`matrix_either_analysis.txt`):

| cell | before | now | verdict of the median run |
|---|---|---|---|
| sharp / normal / unloaded | 1 1 1 1 2 1 | 0 0 0 | PASS |
| sharp / normal / loaded | 1 1 1 1 1 1 | 0 0 0 | PASS |
| sharp / 0.45 / loaded | 1 1 1 1 1 1 | 0 0 0 | PASS |
| curved / normal / unloaded | 1 1 0 0 1 1 | 1 1 0 | MARGINAL |
| curved / 0.45 / unloaded | 1 1 0 1 0 1 | 0 1 0 | PASS |
| curved / normal / loaded | 1 1 1 1 1 0 | 1 1 0 | MARGINAL |
| curved / 0.45 / loaded | 0 1 1 2 1 1 | 1 1 1 | MARGINAL |

13 PASS, 8 MARGINAL, 0 FAIL. The sharp world has no stall latch in 9 runs, against at
least one in all 18 before. The curved world is unchanged: its 8 HALTs are all stall
latches and sit inside the earlier spread, so the one curved PASS is not an
improvement.

The construction site did not improve. False latches per normal session are 12.0
against 12.2 (`positive_control_either.txt`), and leg 3 spent 31.9 % of its time
latched against 27.4 %, with 6.0 false latches in leg 3 against 4.7 in the installed
detector's own batch. The replay had predicted about a fifth fewer; live it did not
happen. Whether the leg-3 rise is the change or run-to-run spread was not tested.

## Where this leaves it
The sharp-world false latch was a sensor-choice fault and is fixed. The curved
platform and the construction site still false-latch on straight travel, where both
LiDARs read under 0.05 m on a moving robot. That needs a different signal, not a
different threshold.

## Files
- `scan_recorder.py`, `record_cells.sh`, `analyze_scans.py`, `scan_analysis.txt`: the recordings.
- `replay_candidates.py`, `missed_latches.py` and their `.txt`: offline replay on the 24
  recorded positive-control sessions. It predicted latches up to 4.8 s later and could
  not test them live.
- `replay_either.py`, `replay_either.txt`: offline replay of the second candidate.
- `run_validation.sh`: the live driver for both (`LABEL`, `BASE`). Raw logs are not tracked.
