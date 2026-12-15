# Did the either-LiDAR detector make leg 3 worse? Criteria, written before the run (2026-12-15)

## Why
With the either-LiDAR detector the six normal construction-site sessions spent 31.9 % of
leg 3 stall-latched, with 6.0 false latches in leg 3. The installed detector's own batch
had 26.8 % and 4.7. Those batches are months apart, on different power profiles and a
different real-time factor (`../rtf_variance/`), so the comparison says nothing yet.

## What runs
`run_leg3_ab.sh`: twelve normal sessions of `../stall_detector_control/run_session.sh`,
alternating the detector before the change (sha256 48625b76906f0bef, label `abold`) and
the installed one (7e56215a8374a9fa, label `abnew`), six each, three loaded and three
unloaded per arm. Mains, `performance` profile, guard clean before each session.
The detector file is swapped by the script and the installed one is put back and its
checksum checked when the script ends, however it ends.

## What is compared, fixed now
Per session, from `aggregate.py`: seconds stall-latched in leg 3, false latches in
leg 3, false latches in the whole session, leg-3 duration.

- The change made leg 3 worse if seconds latched in leg 3 are higher on `abnew` with a
  two-sided exact Mann-Whitney p below 0.05.
- If p is 0.05 or more, the result is "no difference found at six per arm", with both
  arms' numbers given.
- The same test is reported for the other three measures, not gated.

A starved session is discarded and repeated as usual. Nothing in either detector is
changed whatever the result; a worse leg 3 goes into `docs/known-limitations.md` as a
cost of the change and is brought back for discussion.
