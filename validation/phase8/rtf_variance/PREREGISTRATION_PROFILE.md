# Does the power profile explain the real-time factor? Criteria, written before the run (2026-12-15)

## Why
On 2026-12-06 the construction site idled at a median of 0.9755 over ten runs, and the
September two-floor missions drove at 0.90-0.92. On 2026-12-14 the pre-run checks read
0.997-1.000 and the same missions drove at 0.99. The recording probe is the same in
both (sample counts within 4 %), so it is not the cause. The 2026-12-06 runs recorded
the governor as `powersave`, which is the `balanced` profile; every run since
2026-12-10 used `performance`.

## What runs
`profile_ab.sh`, on mains, headless:
1. Idle: `rtf_repeats.py construction_site 1`, four runs on `balanced` and four on
   `performance`, alternating, starting with `balanced`. Three 5 s windows per run.
2. Driving: one loaded two-ramp trip (`fsm_multiramp/multiramp_nav2_test.py --legs all`)
   on `balanced`, guarded, `HG_LOW_RTF=0.85`. The `performance` arm is the 2026-12-14
   run (mean 0.994, lowest sample 0.989).

## Prediction, fixed now
The profile is the cause if all three hold:
- `balanced` idle run medians fall inside 0.960-0.990 (the 2026-12-06 range was
  0.9691-0.9818);
- `performance` idle run medians are all 0.995 or higher;
- the `balanced` driving run has a mean below 0.95.

If the idle arms overlap, or the `balanced` drive stays at 0.98 or above, the profile
is not the explanation and that is what gets written. Anything in between is reported
as unclear. Every run is reported.

The profile is put back to what it was when the script ends.
