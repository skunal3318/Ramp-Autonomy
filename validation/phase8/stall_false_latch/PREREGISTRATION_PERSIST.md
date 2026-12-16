# Stall detector: a 0.5 s persistence gate. Criteria, written before the change (2026-12-16)

## Reason for the change
The curved cells stay MARGINAL on one false stall latch per run. Thirteen recorded
curved runs (`curved_dips_analysis.txt`, and one in `scan_analysis.txt`) hold seven
latches and all seven are the same thing: `/scan` reads 0.046-0.049 m against the
0.05 m threshold for a single scan, on a robot that moved 1.25 m in the 5 s before, and
reads movement again 0.1 s later. The detector latches on the first scan that says "no
movement". A wedged robot holds that verdict continuously.

## The change
In `_check_lidar_stall` only. A stall is latched only once "no movement" has held
without a break for `STALL_PERSIST_S = 0.5`. The scan threshold, window, beam floor,
cooldown, unlatching and gyro override are unchanged. 0.5 s was fixed in
`PREREGISTRATION_CURVED_DIPS.md` before the curved recordings and is not adjusted.

The cost is stated: a real stall is confirmed about 0.5 s later.

File: `src/ramp_autonomy_control/ramp_autonomy_control/motion_stall_detector_node.py`
Before: sha256 7e56215a8374a9fa..., kept as `motion_stall_detector_node.BEFORE_PERSIST.py`.
After: sha256 a84f8e23c4be4d5d..., recorded before the first run.

## What the offline work already says
- Curved: none of the seven recorded latches would fire.
- Construction site, open-loop replay on 18 sessions (`replay_persist.txt`): false
  latches 199 to 146, all 26 latched freezes still reach the condition, worst latency
  6.24 s. The replay cannot be trusted beyond that, since the recorded robot was halted
  by the live detector; one freeze fell outside its recorded window.
- The three recorded real-wedge latches hold "no movement" throughout.

## Pass criteria for the live runs
1. Positive control, `../stall_detector_control/`, 6 freeze and 6 normal sessions on
   the construction site (label `persist`): every scorable forced freeze detected, and
   the largest latch latency in `aggregate.py`'s table 8.0 s or less. One miss or one
   late latch fails the change. Zero false latches while rotating.
2. Real wedge: `curved_mu045_origgeom_TESTONLY`, loaded, must still latch and still end
   `FAIL: DID_NOT_REACH_PLATFORM`.
3. Matrix, three passes of the 7 cells with `GT_TRACE=1`: every run passes the
   ground-truth ascent gate, completes the descent (travel of at least 4.5 m) and stays
   within max |y| of 1.5 m. No FAIL verdict.

Reported, not gated: matrix HALT counts and verdicts against the 2026-12-14 matrix
(13 PASS, 8 MARGINAL), false latches per normal session against the side-by-side figure
of 11.2, leg-3 time latched, and the freeze latencies against 5.3 s.

If 1, 2 or 3 fails the detector is restored from the backup and the result is written
up as it is. All three steps run even if an earlier one fails.

## Not covered
Round trips, two-ramp trips and the delivery mission are not re-run in this pass. If the
change passes they are due again before `docs/results.md` is touched for them.
`HG_LOW_RTF` stays at its default.
