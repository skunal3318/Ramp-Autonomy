# Stall detector: counting changed beams. Criteria, written before the change (2026-12-10)

## Reason for the change
`../matrix_head/` found that every HALT in 42 matrix runs was a motion-stall latch and
that the two checked against ground truth fired on a moving robot. Recorded scans
(`record_cells.sh`, `analyze_scans.py`) show why. The detector averages the range
change over all comparable beams and calls under 0.05 m "no movement". A handful of
beams that changed a lot is diluted by many that did not, and a ring LiDAR with barely
enough beams is preferred over a profile LiDAR that plainly sees motion.

## The change
In `_check_lidar_stall` only. A scan verdict of "no movement" additionally requires
that no LiDAR with at least 30 comparable beams has 3 or more beams whose range changed
by more than 0.10 m over the window. It adds movement evidence and removes none: the
installed mean test must still say "no movement" as before. Window, latch, cooldown and
gyro override are unchanged.

K = 3 and 0.10 m were chosen on the ramp-world recordings alone (stuck windows: 0 beams
over 0.10 m in all 10; moving windows: 3 or more in all 1027) before the
construction-site sessions were replayed, and are not adjusted after.

File: `src/ramp_autonomy_control/ramp_autonomy_control/motion_stall_detector_node.py`
Before: sha256 48625b76906f0bef..., kept as `motion_stall_detector_node.BEFORE_BEAMCOUNT.py`.

## What the offline replay already says
`replay_candidates.py` over the 24 recorded positive-control sessions: straight-travel
false-positive ticks fall from 5.1 % to 3.0 % and from 5.0 % to 3.1 %; none while
rotating before or after. `missed_latches.py`: in all 24 true latches the new rule
reaches "no movement", within 0.3 s of the installed rule in 21 and later in 3 (0.6,
0.7, 4.8 s), since it waits for pre-freeze motion to leave the 5 s window. The replay
cannot test a later latch live, because the recorded robot was already halted.

## Pass criteria for the live runs
1. Positive control, `../stall_detector_control/` batch of 6 freeze and 6 normal
   sessions on the construction site, scored by its own `aggregate.py`:
   every scorable forced freeze detected within its existing 8 s deadline (18 of 18 on
   the installed detector). One miss fails the change.
   Zero false latches while rotating, as now.
2. Real wedge: the unfixed-geometry cell (`curved_mu045_origgeom_TESTONLY`, loaded)
   must still latch and still end `FAIL: DID_NOT_REACH_PLATFORM`.
3. Matrix, three passes of the 7 cells with `GT_TRACE=1`: every run passes the
   ground-truth ascent gate, completes the descent (travel of at least 4.5 m) and
   stays within max |y| of 1.5 m. No FAIL verdict that the installed detector did not
   produce in `../matrix_head/`.

Reported, not gated: false latches per normal session (12.2 before), leg-3 time spent
latched, matrix HALT counts and verdicts.

If 1, 2 or 3 fails the detector is restored from the backup and the result is written
up as it is.

## Not covered
Round trips, the two-ramp trip and the delivery mission are not re-run. Guard-starved
sessions are discarded and repeated as usual; `HG_LOW_RTF` stays at its default.
