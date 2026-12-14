# Round trips and missions on the either-LiDAR stall detector (2026-12-14)

The stall detector changed in `6856124`. These are the construction-site runs behind
`docs/results.md`, repeated on that code. Criteria were written first
(`PREREGISTRATION.md`). Every gated criterion is met.

Host: mains, `performance` profile, headless, one guarded fresh launch per run, no run
starved or repeated by the guard. `HG_LOW_RTF=0.85` was set and never came into play:
the lowest sample in any run was 0.968.

| run | gated result | HALTs | earlier HALTs | mean RTF |
|---|---|---|---|---|
| Floor-1 round trip, loaded | all legs ok, min margin 0.463 | 13 | 13-22 | 0.999 |
| Floor-1 round trip, unloaded | all legs ok, min margin 0.872 | 14 | 21-40 | 0.999 |
| two-ramp trip, unloaded | 5 of 5 legs, no mislabelled state sample | 12 | 13 | 0.995 |
| two-ramp trip, loaded | 5 of 5 legs, no mislabelled state sample | 13 | 12 | 0.994 |
| ramp-2 traversal, unloaded | PASS, final pose (76.55, 0.000, 6.675) | 6 | 14 | 0.999 |
| delivery mission 1 | 6 of 6 legs, released, on the dock at y = 0.795 | 12 | 9-10 | 0.990 |
| delivery mission 2 | 6 of 6 legs, released, on the dock at y = 0.744 | 15 | 9-10 | 0.988 |
| delivery mission 3 | 6 of 6 legs, released, on the dock at y = 0.756 | 12 | 9-10 | 0.991 |

Ground truth against odometry, per leg:
- Floor-1 round trips and ramp-2 traversal: 0.039 m or less.
- Two-ramp trips: -0.078 to -0.002 m.
- Delivery missions: +0.02 to -0.68 m. The large values are on the loaded ramp-1 and
  ramp-2 ascents (-0.35, -0.68, -0.38 m and -0.10, -0.63, -0.20 m). Every leg is inside
  its gate of 4 % of the leg, about 1.08 m on those legs. This is not from the detector:
  the mission re-run after the side-chute redesign already had -0.49 m and -0.44 m on
  the same two legs (`../payload_chute/README.md`). The -0.049 m worst case in
  `docs/results.md` is from the earlier top-mount payload.

Final ground-truth poses: round trip loaded (2.05, +0.84), unloaded (2.10, 0.00).
Loaded leg-4 lateral drift 0.84 m, inside the characterized 0.526-2.535 m.

## What changed against the earlier runs
- HALTs are lower on the unloaded round trip (14 against 21-40) and the ramp-2
  traversal (6 against 14), about the same on the two-ramp trips, and higher on the
  delivery mission (12, 15, 12 against 9-10). One run each, except delivery; none of
  this was tested against run-to-run spread.
- The real-time factor while driving the two-floor missions is 0.988-0.995, against the
  0.90-0.92 recorded in September. The cause was not looked into.

## One run that did not count
The first ramp-2 traversal drove all four legs and crashed in its own CSV writer before
a verdict (see the amendment in `PREREGISTRATION.md`). The script's column list was
fixed and the run repeated once.

## Files
`run_missions.sh` (driver), `analysis_mr_*.txt` (`fsm_multiramp/analyze_run.py` output).
Raw logs are in `run_logs/`, not tracked.
