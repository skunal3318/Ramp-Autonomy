# Results

This is the current, trusted state of the project - the matrix and round-trip numbers that stand after every correction documented in
`retrospective.md`. Where a number superseded an earlier one, only the final number appears here; the history of what changed and why is in the
retrospective. Every result below follows the ground-truth methodology in `validation-methodology.md`.

## The 7-cell matrix

Run on 2026-12-14 on the current code: three runs per cell, 21 in all, on a quiet host on mains power (real-time factor 0.998-1.000).
Criteria were written before the run. Full record: `validation/phase8/stall_false_latch/README.md`.

![Verdict grid for the 7-cell matrix on the current code: the three sharp cells and curved / 0.45 / unloaded PASS by their median run, the other three curved cells MARGINAL, each annotated with the verdicts of its three runs, its HALT range and max ground-truth lateral offset](images/results/matrix_result.png)
*Sharp-world unloaded was only tested at normal friction; sharp loaded was tested at both, since loaded climbing is where this project's friction floor actually binds.*

| Cell | Verdicts over 3 runs | HALTs per run | HALTs per run before the fix (6 runs) | Max \|y\| |
|---|---|---|---|---|
| sharp / normal / unloaded | 3 PASS | 0, 0, 0 | 1, 1, 1, 1, 2, 1 | 0.05 m |
| sharp / normal / loaded | 3 PASS | 0, 0, 0 | 1, 1, 1, 1, 1, 1 | 0.02 m |
| sharp / 0.45 / loaded | 3 PASS | 0, 0, 0 | 1, 1, 1, 1, 1, 1 | 0.02 m |
| curved / normal / unloaded | 1 PASS, 2 MARGINAL | 1, 1, 0 | 1, 1, 0, 0, 1, 1 | 0.02 m |
| curved / 0.45 / unloaded | 2 PASS, 1 MARGINAL | 0, 1, 0 | 1, 1, 0, 1, 0, 1 | 0.02 m |
| curved / normal / loaded | 1 PASS, 2 MARGINAL | 1, 1, 0 | 1, 1, 1, 1, 1, 0 | 0.02 m |
| curved / 0.45 / loaded | 3 MARGINAL | 1, 1, 1 | 0, 1, 1, 2, 1, 1 | 0.02 m |

13 PASS, 8 MARGINAL, 0 FAIL. All 21 runs pass the ground-truth ascent gate, reach the descent, stay on the centerline and complete it
(ground-truth descent travel 5.58-5.80 m against the 4.5 m criterion).

The sharp world passes in 9 of 9 runs. The curved world does not pass reliably: its 8 HALTs are all motion-stall latches on a moving robot,
the stall detector's blind spot on straight travel over a flat floor (`known-limitations.md`). The curved counts sit inside the spread of
the matrix before the fix, so the curved PASS verdicts are not an improvement.

### Before the stall detector fix (2026-12-10)

Six runs per cell, 42 in all: 6 PASS, 36 MARGINAL, 0 FAIL, every cell MARGINAL by its median run, completion 21 of 21 on the runs that
recorded the trace. All 40 HALTs were motion-stall latches, and the two checked against ground truth were false: the chassis had moved
1.23 m and 1.26 m in the 5 s before the latch. On the sharp world the cause was the detector reading only `/scan_360`, which had the
minimum 30 beams and a mean change of 0.028 m while `/scan` read 0.144 m. The detector now takes movement from either LiDAR; the change
kept 25 of 25 forced freezes (worst latency 5.3 s) and the real wedge. On the construction site, run alternately with the old detector, it cut false
latches from 14.5 to 11.2 per session and left leg 3 unchanged (`validation/phase8/stall_false_latch/README.md`). Record: `validation/phase8/matrix_head/README.md`.

### The earlier matrix (2026-09-20)

The matrix published until this re-run was one run per cell on older code: 1 PASS, 5 MARGINAL, 1 FAIL, HALT counts 0 to 8, the FAIL being a
HALT-count threshold on sharp / normal / loaded. The slip persistence gate, the multi-ramp state machine fix and the crest trigger change
landed after it. That session also ran the loaded cells at sample size: 48 of 48 completions across the four loaded cells (Wilson 95%
interval 93-100%), using a completion criterion that was amended after the data came in and is disclosed where it is reported. Round trips on
the original geometry with the corrected turn procedure: loaded 103% leg verification (13 total HALTs, 3 in descent, final position
(1.99, +1.56)); unloaded 103% (31 HALTs, 15 in descent; final position (1.95, -0.14)). Full tables and every sample:
`validation/phase8/crest_freeze/README.md`.

## Construction site round trips

The realistic construction site (gate -> laydown -> ramp 1 -> elevated level -> arc-turn -> ramp 1 down -> gate), full stack live, every leg
gated on ground truth vs. EKF displacement.

Re-run on 2026-12-14 on the current stall detector, one guarded run each, criteria written first (`validation/phase8/missions_either/`):

| | Loaded (100 kg, +0.1 m CG) | Unloaded |
|---|---|---|
| Leg verification | 100% | 100% |
| HALT events | 13 | 14 |
| Min stability margin | **0.463** | **0.872** |
| Final ground-truth pose | (2.05, +0.84) | (2.10, 0.00) |

Before the detector change the same trips gave 110% leg verification, 14 and 34 HALTs, and final poses (2.12, -0.88) and (1.95, -0.10);
across earlier sessions HALTs ranged 13-22 loaded and 21-40 unloaded. The unloaded count is now below that range on one run.

The stability margin floor is bit-identical across every loaded run this project has ever logged, and every unloaded run - it has not moved
once through any of the fixes described in `retrospective.md`. Loaded leg-4 lateral drift (0.84 m here) sits inside the characterized
distribution: 8 independent fresh-launch trials gave min 0.526 m, max 2.535 m, mean 1.263 m, sample standard deviation 0.695 m - a converged but
inherently wide spread, roughly 5x between smallest and largest trial. The drift is large enough that this project's own margining convention
(max observed excursion + 1.5 m buffer = 4.035 m) exceeds the access road's own half-width (3.05 m), which is why three props originally placed
near the gate were removed permanently rather than re-margined against more data.

## Floor 2 and the two-ramp site

Ramp-2 traversal to Floor 2, empty payload: PASS. Every leg physically verified against ground truth (0.003-0.039 m disagreement against a 0.5
m tolerance). Final ground-truth pose (76.55, 0.000, 6.675) - 7.5 m onto Floor 2 at the correct height. Max lateral drift from Floor 1's east
section onward: 0.000 m, 6 HALTs (14 before the detector change). Minimum clearance to any Floor-2 object along the real path: 1.98 m, measured
on the earlier run.

A full two-ramp Nav2/MPPI-driven trip (gate -> ramp 1 -> Floor 1 -> ramp 2 -> Floor 2 -> turn -> ramp 2 down -> ramp 1 down -> gate) completed
5 of 5 legs in both payload configurations, with `/ramp_state` correctly labeling both climbs ASCENT and both descents DESCENT - zero
mislabeled samples against ground-truth vertical velocity. Ground truth against odometry -0.078 to -0.002 m per leg; 12 HALTs unloaded, 13
loaded (13 and 12 before).

All of the above re-run on 2026-12-14 on the current stall detector (`validation/phase8/missions_either/`).

## The delivery mission

The full loaded round trip with an actual payload release: gate -> ramp 1 -> Floor 1 -> ramp 2 -> Floor 2 -> delivery pad -> release -> turn ->
ramp 2 down -> Floor 1 -> ramp 1 down -> gate, driven by `payload_delivery_node.py` watching the robot's own EKF pose and triggering release
after a 1 s dwell in the delivery zone.

**3 of 3 clean guarded runs pass** (2026-12-14, current stall detector, `validation/phase8/missions_either/`). Every leg is inside its
ground-truth-vs-odometry gate of 4 % of the leg. The payload landed on the delivery dock every time, at y = 0.74-0.79 m of the dock's
0.44-1.44 m span. HALTs 12, 15 and 12; real-time factor 0.99.

The loaded ramp ascents now disagree with odometry by much more than they used to: -0.35, -0.68 and -0.38 m on ramp 1 and -0.10, -0.63 and
-0.20 m on ramp 2, against a gate of about 1.08 m on those legs. That came with the side-chute payload, not the detector: the mission re-run
after the chute redesign already had -0.49 and -0.44 m (`validation/phase8/payload_chute/README.md`). With the payload off the centreline
the robot tracks 0.10-0.15 m to one side, the controller holds a constant steering correction, and odometry over-reads by 1.5-4.4 % on the
flat floors, against 0.2 % with a centreline payload (`validation/phase8/missions_either/README.md`). With the earlier top-mount payload the
three runs gave a worst case of -0.049 m, landing at y = 0.72-0.88 m, 9-10 HALTs and a real-time factor near 0.90.

## Chassis mesh swap (public-showcase, cosmetic only)

The robot's placeholder box/cylinder visuals were replaced with real MiR100 chassis and wheel meshes (DFKI-NI's `mir_robot`, BSD 3-Clause) - see
`THIRD_PARTY_LICENSES.md` for sourcing. Only `<visual>` elements changed; every link, joint, collision shape, and inertial block in the rendered
URDF is byte-identical before and after, across every payload/detachable-payload combination this project spawns with. The regression check
(full loaded construction-site round trip, complete stack live) held the same 0.463 margin floor and the same HALT/ground-truth ranges as every
other loaded run.

## The unsecured-cargo demo mode

`cargo_mode:=loose` is a separate, opt-in demo capability, not a validated finding - no regression or validation script in this project ever
passes it, and its default (`secured`) is verified byte-for-byte identical to the project's existing fixed-joint payload behavior. It exists to
illustrate what an unsecured payload does under the same physics this project already validates, not to extend the validated matrix.

Run back to back, same spawn point, same path (a closed-loop arc-turn then ramp descent): the secured payload shows zero independent motion by
construction - it is welded into the chassis rigid body, not even a separate model to poll. The loose payload rides essentially motionless
through an entire ~128 s flat-platform turn (vertical offset locked at +0.395 m the whole time), then, once the slope component of gravity
during the actual descent exceeds static friction, slides an accelerating ~0.62 m backward and down in the final several seconds - the same
window in which the chassis's own logged pitch jumps from a steady 16.00° to 31.3° and the stability margin collapses from 0.463 to 0.147,
ending in a real safety-stack abort (`SAFETY ABORT: margin=0.147 pitch=31.3`).

This was checked for being a contact or numerical artifact rather than genuine dynamics before being treated as a result: an instrumented
re-run with a real contact sensor measured penetration depth peaking at 0.0191 mm (about 1/15,000th of the payload box's height) with all four
contact points held throughout - no tunneling. Un-rotating the payload's position by the chassis's own ground-truth orientation (correcting for
the confound that a fixed local position still looks like it's moving in world-frame coordinates as the chassis pitches) confirmed the payload
genuinely crosses the chassis's own geometric support edge several seconds before the pitch spike, then tips smoothly rather than jumping
discontinuously. The event reproduced on a second, independent run under different host-load conditions with nearly identical numbers (margin
0.097 vs. 0.098, peak pitch 33.40° vs. 33.38°). Full method: `validation/phase8/mesh_swap/cargo_demo/README.md`.

A separate, more severe finding from a full gate-to-descent run (not part of the matched comparison above): loose cargo can destabilize the
robot during the ascent, before the descent leg is ever reached, via a sudden ~1.35 m relative backward slide that drove stability margin to
its absolute floor (0.000) and triggered 29 HALT events, with the robot never recovering for the rest of a 500 s run.
