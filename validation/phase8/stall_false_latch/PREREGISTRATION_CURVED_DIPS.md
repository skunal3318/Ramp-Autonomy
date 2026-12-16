# Are the curved-world stall latches short dips? Criteria, written before the run (2026-12-15)

## Why
The one curved latch recorded so far was a single 0.1 s tick: `/scan` read 0.0491 m on a
robot that had moved 1.25 m, and 0.0865 m on the next scan. A latch that needs "no
movement" to hold for 0.5 s would not have fired. `replay_persist.txt` says such a gate
is worth about a quarter of the construction-site false latches. Before changing the
detector and spending a full validation on it, this checks whether the curved latches
are generally of that kind. One recording is not enough to say.

## What runs
`record_curved.sh`: the four curved matrix cells, three runs each, on the installed
detector, with `scan_recorder.py` and the ground-truth pose recorder. Mains,
`performance` profile, guard clean before each run. Nothing in the stack is changed.

## How a latch is classified, fixed now
For every `MOTION STALL CONFIRMED`, from the recorded scans and ground truth:
- false latch: the chassis moved 0.5 m or more in the 5 s before it;
- short dip: a false latch where the installed rule's "no movement" condition was false
  again within 0.5 s of the latch while the chassis was still moving (over 0.02 m in
  that 0.5 s);
- anything else is "not a short dip", including a condition that stays true while the
  robot coasts to its stop, since the halt cuts the observation off.

## Decision rule
- 8 or more of every 10 false latches are short dips: the 0.5 s gate goes forward to a
  pre-registered validation.
- Fewer than 5 of 10: it does not, and the curved cells need a different signal.
- In between: reported as it is and decided with the numbers on the table.
A run the guard stops is repeated once and named. Verdicts from these runs are not added
to the published matrix.
