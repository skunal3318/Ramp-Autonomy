# Round trips and missions on the either-LiDAR stall detector: criteria, written before the run (2026-12-14)

## Why
The stall detector changed in `6856124` (`../stall_false_latch/`). The construction-site
round trips, the two-ramp trip, the ramp-2 traversal and the delivery mission in
`docs/results.md` were measured before that, and the detector sits in the HALT path of
all of them. This run states what they do on the current code.

## What runs
`run_missions.sh`, one guarded fresh launch each, with the existing drivers unchanged:
- Floor-1 round trip, loaded and unloaded (`construction_site_descent/arc_turn_followpath_test_ekf.py`)
- two-ramp MPPI trip, unloaded and loaded (`fsm_multiramp/multiramp_nav2_test.py --legs all`)
- ramp-2 traversal, unloaded (`floor2/ramp2_traversal_test.py`)
- delivery mission, loaded, three runs (`delivery/full_mission_test.py`, `detachable_payload:=true`)

Host: mains, `performance` profile, headless, `delivery/guarded_run.sh` protocol.
`HG_LOW_RTF=0.85` for every run, as in the `fsm_multiramp` regression these numbers come
from; the hard `MIN_RTF` 0.95 pre-run gate and the `min < 0.85` clause stay in force.

## Criteria, fixed now
- Floor-1 round trips: the driver reports every leg ok. Minimum stability margin is
  0.463 loaded and 0.872 unloaded, as in every earlier run.
- Two-ramp trips: 5 of 5 legs verified against ground truth, and `analyze_run.py`
  finds no `/ramp_state` sample mislabelled against ground-truth vertical velocity.
- Ramp-2 traversal: the driver's PASS, final ground-truth height on Floor 2 (6.675 m).
- Delivery: 3 of 3 runs with 6 of 6 legs ok, payload released, and landed on the dock
  (world y inside 0.44-1.44 m).

Reported, not gated: HALT counts against the earlier ones (round trips loaded 13-22,
unloaded 21-40; two-ramp 12-13; ramp-2 14; delivery 9-10), final poses, leg-4 lateral
drift, real-time factor.

## Handling
- A run the guard marks starved is discarded and repeated, at most twice, and named.
- Every completed run is reported, including a failure. A failed run is not repeated
  to get a pass.
- If a gated criterion fails, the result is published as it is and the detector change
  is brought back for discussion.

## Amendment (2026-12-14, after the first ramp-2 traversal, before its repeat)
The ramp-2 traversal drove all four legs, each physically verified, and then
`ramp2_traversal_test.py` crashed writing its CSV, before it computed a verdict. Its
column list predated the recorder's `slip_peak`, `stalled` and entry-count columns.
That is a script fault, not a result. The column list now comes from the rows, nothing
else in the script changed, and the run is repeated once. The crashed attempt is kept
as `ramp2_trav_CRASHED.*`. No criterion changes.
