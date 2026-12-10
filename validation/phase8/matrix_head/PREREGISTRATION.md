# 7-cell matrix on current code: criteria, written before the run (2026-12-10)

## Why
The published matrix is from 2026-09-20. The slip persistence gate, the multi-ramp
state machine fix and the crest trigger change all landed after it, and two later
regressions gave different HALT-count verdicts. This run states what the code at
`10b38b1` does today.

## What runs
- `run_matrix_head.sh`, which calls `../run_matrix_regression_cleanhost.sh` unchanged:
  the same 7 cells, the same `validation_test_ekf_groundtruth.py`, the same 220 s cap.
- Three passes of the 7 cells, 21 runs. Each pass writes to its own `passN_logs/`.
- Host: mains power, `performance` profile, headless, guard clean before every cell.
  `HG_LOW_RTF` is left at its default.

## Criteria, fixed now
Per run, the test script's own verdict, with nothing changed:
- ascent: `/ramp_state` reaches EXIT, ground-truth and odometry displacement agree
  within 0.5 m, and the ground-truth platform drive completes;
- descent reached;
- ground-truth max |y| on the descent inside the panel half-width;
- HALTs: 0 is PASS, 1 to 7 is MARGINAL, 8 or more is FAIL.
Overall is the worst of those.

Completion, counted separately from the verdict: ascent PASS and ground-truth descent
travel of at least 4.5 m and max |y| of at most 1.5 m. This is the amended criterion
from `../crest_freeze/README.md` section 3, taken as it stands.

## Handling
- A pass stopped by the guard (dirty host, low real-time factor, starved cell) is not
  a result. It is kept in its own directory, named, and the pass is run again, at most
  twice more.
- Every completed run is reported, including any that fail.
- No threshold, parameter or script is changed between passes.

## What gets reported
Per cell: the three verdicts, HALT counts, max |y|, descent travel, minimum real-time
factor, and completions out of 3. Per-cell verdict for the summary table is the
verdict of the median-HALT run, with all three shown beside it.

## Amendment after passes 1 to 3 (2026-12-10, before passes 4 to 6)
Passes 1 to 3 ran without `GT_TRACE=1`, so their logs hold no ground-truth descent
samples and descent travel cannot be computed for them. That was an omission in the
wrapper, not a change of criterion. Their verdicts stand as measured. Passes 4 to 6
repeat the same 7 cells with the trace switched on and nothing else changed; completion
is counted on those 21 runs, and verdicts are reported for all 42.

## Diagnostic: is the recurring stall HALT a real stall? (written before the run)
Every HALT in the 42 runs is a motion-stall latch. `stall_gt_check.sh` repeats one sharp
and one curved cell with a ground-truth pose recorder running, and
`analyze_stall_gt.py` reads the chassis displacement over the 5 s before each latch.
- Real stall: ground-truth displacement under 0.05 m in that window.
- False latch: 0.5 m or more.
- Anything between is reported as unclear.
This is a diagnosis, not a matrix run; its verdicts are not added to the table.
