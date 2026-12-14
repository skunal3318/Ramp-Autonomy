# Stall detector false latches: a beam-count rule, tried and rejected

The matrix in `../matrix_head/` is MARGINAL in every cell because of motion-stall
latches on a moving robot. This folder finds why, tries one fix, and records that the
fix failed its own criterion. The installed detector is unchanged.

## Why the detector false-latches
`record_cells.sh` and `analyze_scans.py` recorded both LiDARs through one sharp and one
curved cell (`scan_analysis.txt`). The detector averages the range change over all
comparable beams and calls under 0.05 m "no movement".

- Sharp, flat approach: `/scan_360` had exactly 30 comparable beams, the minimum, with
  a mean of 0.028 m, and was preferred over `/scan`, which read 0.144 m.
- Curved, platform: `/scan` mean 0.0491 m, with 17 beams changed by more than 0.10 m.
- Stuck windows (10): mean 0.010-0.011 m, no beam over 0.10 m. Moving windows (1027):
  3 or more beams over 0.10 m in every one.

## The candidate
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

## Where this leaves it
The rule trades false latches on straight travel for a slower latch on a chassis that
creeps while blocked. A fix has to tell those two apart, and counting changed beams
alone does not. `../matrix_head/` stands as the current matrix.

## Files
- `scan_recorder.py`, `record_cells.sh`, `analyze_scans.py`, `scan_analysis.txt`: the recordings.
- `replay_candidates.py`, `missed_latches.py` and their `.txt`: offline replay on the 24
  recorded positive-control sessions. It predicted latches up to 4.8 s later and could
  not test them live.
- `run_validation.sh`: the live driver. Raw logs are not tracked.
