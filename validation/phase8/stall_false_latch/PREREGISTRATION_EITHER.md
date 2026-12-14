# Stall detector: movement on either LiDAR. Criteria, written before the change (2026-12-14)

## Reason for the change
The beam-count rule in `PREREGISTRATION.md` failed its positive control. This is the
narrower fix. The detector reads `/scan_360` whenever it has 30 comparable beams and
ignores `/scan` in that case. On the sharp world's flat approach `/scan_360` had
exactly 30 beams with a mean change of 0.028 m while `/scan` read 0.144 m, and the
robot was halted after moving 1.23 m.

## The change
In `_check_lidar_stall` only. "No movement" now requires a mean change under 0.05 m on
every LiDAR that has at least 30 comparable beams, instead of on the preferred one.
No new threshold. Window, latch, cooldown and gyro override are unchanged. `/scan`'s
flat-floor blind spot makes it read "no movement" wrongly, never "movement", so
`/scan_360` still decides wherever it sees motion.

File: `src/ramp_autonomy_control/ramp_autonomy_control/motion_stall_detector_node.py`
Before: sha256 48625b76906f0bef..., kept as `motion_stall_detector_node.BEFORE_EITHER.py`.
After: sha256 7e56215a8374a9fa... (line added after the runs; the file did not change between the edit and the runs).

## What the offline replay already says (`replay_either.py`, `replay_either.txt`)
- Ramp-world recordings: "no movement" on moving windows falls from 2 to 0 on sharp and
  stays at 1 on curved; all 10 stuck windows are still "no movement".
- 24 construction-site sessions: straight-travel false-positive ticks 5.0 % to 4.7 %,
  none while rotating, open-loop false latches 292 to 226, true latches 24 of 24, and
  no blocked episode latched more than 0.3 s later than the installed rule.
- The replay is open-loop. On the two creeping arc freezes recorded under the
  beam-count candidate both rules latch at 8.7 s and 8.9 s, but those recordings follow
  a different detector's halts and say nothing about a live run.

The expected effect is small: fewer HALTs on the sharp cells, none on the curved
platform latch.

## Pass criteria for the live runs
1. Positive control, `../stall_detector_control/`, 6 freeze and 6 normal sessions on
   the construction site (label `either`), scored by `aggregate.py`: every scorable
   forced freeze detected, and every latch latency 8.0 s or less. `aggregate.py` does
   not itself enforce the 8 s, so the maximum latency is read from its table. One miss
   or one late latch fails the change. Zero false latches while rotating.
2. Real wedge: `curved_mu045_origgeom_TESTONLY`, loaded, must still latch and still end
   `FAIL: DID_NOT_REACH_PLATFORM`.
3. Matrix, three passes of the 7 cells with `GT_TRACE=1`: every run passes the
   ground-truth ascent gate, completes the descent (travel of at least 4.5 m) and
   stays within max |y| of 1.5 m. No FAIL verdict.

Reported, not gated: false latches per normal session (12.2 before), leg-3 time
latched (27.4 % before), matrix HALT counts and verdicts against `../matrix_head/`.
A matrix no better than `../matrix_head/` is reported as that.

If 1, 2 or 3 fails the detector is restored from the backup and the result is written
up as it is. All three steps run even if an earlier one fails, so the write-up is
complete.

## Not covered
Round trips, the two-ramp trip and the delivery mission are not re-run. Guard-starved
sessions are discarded and repeated; `HG_LOW_RTF` stays at its default.
