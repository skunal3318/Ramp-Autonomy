# Known limitations

Current, not historical - the story behind each fixed item is in `retrospective.md`. This list reflects the project's own "closed for this
round" status as of 2026-09-20, plus later items opened since.

## Open investigations

- **Why turning in place on the curved world's crest geometry displaces the chassis 0.2-1.3 m sideways** is documented and understood well
  enough to route around (turn on flat ground instead - see `retrospective.md`'s turn-harness section), but the mechanism itself was never
  investigated further. Whether it still matters now that the crest geometry step is fixed was not re-tested.
- **No onboard ascent verification.** The ascent physical-reality gate (comparing Gazebo ground-truth displacement against odometry) exists only
  in the test harness. The robot itself has no equivalent check - it would need an exteroceptive floor-motion sensor this project does not
  model.
- **The guarded-run CSV cannot explain a HALT from its own `slip` column, and shows about a sixth of the HALTs that happen.**
  `/wheel_slip` is `|commanded - actual| / |commanded|`, and `stability_monitor_node` skips any wheel commanded below
  `MIN_COMMANDED_SPEED_RAD_S`, so the metric is 0.0 whenever the robot is not being told to move. HALT ramps `cmd_vel` to zero, so inside a HALT
  band the signal that caused it reads zero: the HALT erases its own cause. On `run12_regression`'s loaded round trip the FSM logged **41** HALT
  triggers (30 slip, 11 motion stall, 0 margin) and entered HALT **20** times, while the CSV shows **7** bands. The `slip` column's maximum over
  that run is 0.97 against the 5.02 the recorder saw live, and the triggers that fired ranged 0.52 to 2.53.

  All seven visible bands are motion stalls: each is entered on a confirmed stall, held the detector's 10 s clear window, and left on the onset
  slip of the robot pulling away from rest. The recorder now also writes `slip_peak`, the peak since the previous sample, which is the column
  that can report a slip HALT; `stalled` was added in the same pass. The remaining gap is that `state` is sampled too, so a HALT shorter than the
  interval leaves no band at all - 26 of the 41 triggers are invisible for that reason. The unloaded arm of the same regression replicates
  it: 38 triggers, 10 bands, 8 of them stall in and slip out. The recorder now also counts HALT entries on the state edge and the plotter marks
  the ones no band can be drawn for, so the figure reports 21 entries against the 7 it can draw rather than implying seven stops. A mark is not a
  band - it carries no duration and no signal values, because no sample was taken inside the episode. Full working in
  `validation/phase8/halt_attribution/`.

- **The descent brake is not shown to help.** On a 1.0 m patch of `mu` 0.35 partway down the sharp ramp, the brake intervened in all three
  braked runs and drove `ax_max` from 2.0 to its 0.4 m/s^2 floor, and the descent was the same as unbraked: 19.21 / 19.44 / 19.31 s against
  19.66 / 19.71 s, peak slip 0.64-1.04 against 0.68-0.82. One unbraked run aborted and did not repeat. So the brake is harmless, and at three
  pairs on one patch it has no measured benefit (`validation/phase8/slip_patch/`). Separately, the simulator cannot test braking load
  transfer at all, because DiffDrive imposes deceleration without passing force through the wheel joints (`validation/phase8/load_transfer/`),
  so the 2.0 m/s^2 ceiling, about 81 % of the nominal slip limit on the 16 degree ramp, stays underived
  ([#25](https://github.com/skunal3318/Ramp-Autonomy/issues/25)).
- **Odometry over-reads by 1.5-4.4 % with the payload on the side chute.** On the delivery mission the robot tracks 0.10-0.15 m off the
  centreline on flat floors while the controller holds a constant yaw-rate correction, and ground truth falls behind odometry by up to
  0.68 m on a 27 m leg, 63 % of that leg's gate. With a centreline payload the over-read is 0.2 %. The uneven wheel load from the off-centre
  payload is the likely cause; per-wheel slip was not measured. Nothing fails, but the margin depends on how hard the robot happens to
  steer (`validation/phase8/missions_either/`).
- **The local costmap describes a robot smaller than the robot.** `robot_radius` is 0.45 m against 0.559 m to the outermost wheel point, and
  `inflation_radius` is 0.4 m. `CostCritic` runs with `consider_footprint: false`, so that circle is the controller's whole collision model.
  No validated run drives near an obstacle, so nothing published depends on it
  ([#35](https://github.com/skunal3318/Ramp-Autonomy/issues/35)).
- **The margin and stall HALT triggers have no hysteresis or debounce.** Slip has a 0.25 s persistence gate; margin is a bare comparison
  against 0.15, a value that was never tuned ([#21](https://github.com/skunal3318/Ramp-Autonomy/issues/21)).
- **The HALT/recovery push loop.** Every state change while the robot is moving pushes a new MPPI parameter profile and resets the optimizer.
  Under load, a HALT recovery can trigger a state change that re-triggers the condition that caused the HALT, observed once as a 75-HALT thrash
  (84 `halt_mode`/`flat_mode` push pairs in one run). **The loop is fixed.** A 0.25 s persistence gate on the slip HALT took the relapse rate -
  leaving a HALT held at least 5 s and going straight back into a slip HALT - from 899 of 933 to 0 of 163, measured across every launch log in
  the repository, with the old state machine reinstalled on 34 control runs still showing it at 7 of 7 (`validation/phase8/halt_loop/`, section
  6). What is not fixed is the cost: 77 % of profile pushes are still HALT entering and leaving, and each one resets MPPI's optimizer. Debouncing
  the push is not the cheap fix it looks like - `velocity_smoother` runs OPEN_LOOP, so that push is also what winds it down to zero while the
  robot stops, and withholding it moves a velocity step to the HALT exit (section 7).
- **The real-time factor deficit is the construction site, not the stack.** `harness_guard.py`'s `MIN_RTF` is a hard gate of 0.95, checked before
  every guarded trial. Measured on a 12-core laptop with an RTX 3050, on mains power, with the real bringup. Ten runs per world, each a fresh launch with the host cleaned before and after, three 5 s windows per run
  (`validation/phase8/rtf_variance/`, 2026-12-06):

  | world | median | range over 10 runs | run-to-run sd | runs below 0.95 |
  |---|---|---|---|---|
  | `sharp` | **0.9987** | 0.9975-0.9993 | 0.0006 | 0 of 10 |
  | `construction_site` | **0.9755** | 0.9691-0.9818 | 0.0035 | 0 of 10 |

  So the floor is cleared on both, 0.023 apart on the same host. **Earlier versions of this entry quoted 0.9950 and 0.9428, one measurement
  each.** The construction-site figure was the low outlier of its distribution: 0.9428 did not recur in any of ten runs, and the gap it implied
  (0.053) is more than twice the measured one. Treat any single RTF reading as one draw; the ten-run spread on the expensive world is 0.0127,
  and on `sharp` 0.0018, so the variance is the world's, not the host's. Thermal and frequency scaling were tested and are not the cause - over
  30 windows the package ran 69-84 C and the mean core clock swung 1689-3536 MHz with no relationship to RTF (r = +0.11 and -0.18). See
  [#36](https://github.com/skunal3318/Ramp-Autonomy/issues/36).

  **Two earlier versions of this entry were wrong about why.** The first blamed this project's own nodes, "dominated by one unthrottled
  publisher", meaning the `/joint_states` to `/wheel_slip` chain. The second, after that was measured and failed, blamed `controller_server`.
  Neither survives measurement: removing all four Nav2 nodes in place recovers **0.0031**, MPPI optimizing costs about **0.001**, and the
  ground-truth poller that guarded trials carry costs about **0.0003**. Full working in `validation/phase8/slip_rate/`.

  The world itself is free on both (**1.0000** on the construction site with no robot and no nodes), which the earlier version of this entry
  already had right. The cost appears only once something processes the scene. `ramp_classifier_node` costs **0.0183** on the construction site against
  **0.0035** on sharp, measured three samples per condition with non-overlapping bands on the former and overlapping bands on the latter. It
  runs piecewise least-squares fits on every scan, and the construction site puts props in front of the LiDARs where the ramp world leaves
  open space - that mechanism is the obvious reading but was not itself measured. Perception does not account for all 0.053 alone; the other
  nodes were not separated individually on that world.

  The practical consequences, as re-measured: guarded trials pass on the ramp worlds, including
  [#28](https://github.com/skunal3318/Ramp-Autonomy/issues/28), and they pass on the construction site too - all ten runs cleared the floor.
  An earlier version of this paragraph said they "cannot pass `verify()` at all", which followed from the single 0.9428 reading and is wrong.
  `MIN_RTF` is still a module constant with no environment override, so a genuinely slow host has no way past it, but that is a separate
  complaint from the world being too expensive. [#5](https://github.com/skunal3318/Ramp-Autonomy/issues/5) owns the per-node attribution of
  the 0.023 that does separate the two worlds.

  Note that every earlier figure in `validation/phase8/slip_rate/`, including `attribute_rtf.py`'s per-node ladder, was taken on
  `ramp_world_sharp`. Those numbers are correct for that world and were being read as though they described the stack generally.

  Two things that do **not** fix it, both tried: `HG_LOW_RTF`, which relaxes only the health monitor's in-run clause while `MIN_RTF` is a
  separate module constant; and adding `<update_rate>` to the joint state publisher plugin, which gz-sim appears to ignore (`/joint_states`
  stayed at 758 Hz and the real-time factor did not move). Note also that `/joint_states` measured roughly **1480 Hz** on a later run rather
  than 936 Hz: the rate is not fixed, so any figure quoted for it should say when it was taken.

  The margin HALT path runs at the IMU's rate, about 96 Hz. The slip path runs about ten times faster than that (see `architecture.md`).

  **The figures above are for a stack that is up but not driving.** That is what `verify()` gates on. While the robot drives the two-floor
  missions the real-time factor is lower, about 0.90-0.92 in the recorded two-ramp and delivery runs, and the health monitor's default
  "two samples below 0.90" clause can discard a healthy run as starved. The `fsm_multiramp` and `halt_loop` sessions ran with
  `HG_LOW_RTF=0.85` for that reason, with the hard `min < 0.85` clause and the load clause still in force. The setting used for the three
  delivery runs was not recorded. Floor-1 round trips ran at 0.92-0.95 and do not need it.

  **Those driving figures did not recur.** On 2026-12-14 the two-ramp trips and three delivery missions ran at a mean of 0.988-0.995, lowest
  sample 0.968, and the Floor-1 round trips at 0.999 (`validation/phase8/missions_either/`). Why it rose from 0.90-0.92 is not known. Two candidates were
  tested and ruled out on 2026-12-15: the recording probe is the same in both sets of runs, and the power profile is not it either, since
  the same trip on `balanced` drove at 0.982. No guarded drive exists between 2026-10-02 and 2026-12-14; `gz-sim` was upgraded in that
  window, untested.

  **The idle table above is for the `balanced` power profile.** On `performance` the construction site idles at 1.000 in four of four runs
  against 0.970-0.979 on `balanced`, alternating launches (`validation/phase8/rtf_variance/`). Say which profile a figure was taken on.

  **Power state matters more than any of this.** The same machine on battery, with the governor at `powersave` and the cores held near 1 GHz
  against a 4.4 GHz maximum, runs the full stack at **0.48-0.51**. If you report a real-time factor, say whether the machine was plugged in.

## Standing scope boundaries

Not open questions - documented properties of this project as scoped, with no plan to close them within this phase of work.

- **No sim-to-real bridge.** This has been a simulation project throughout; hardware validation is explicitly a later phase, not an oversight.
- **No `planner_server`, `bt_navigator`, AMCL, or map.** There is no waypoint-following goal source. Every test in this project drives the robot
  with a manual `/cmd_vel` publish or a hand-built `FollowPath` goal.
- **The stability margin model is pitch-axis-only.** A real 3D support-polygon model accounting for roll simultaneously is a documented next
  step, not implemented.
- **`/odom` drifts under real wheel slip or when the robot is stuck.** Fixed for the controller's own localization by EKF fusion (see
  `retrospective.md`), but raw wheel odometry itself remains unreliable under slip - anything that trusts `/odom` directly, rather than
  `/odometry/filtered`, inherits this.
- **No signal in this project can detect a chassis that's genuinely jammed while its wheels keep rotating near their commanded rate, except the
  motion stall detector's LiDAR scan-consistency check** - see `retrospective.md`'s slip-metric section for why `/wheel_slip` and
  `/stability_margin` both structurally cannot see this failure mode.
- **The motion stall detector false-latches on straight travel**, roughly 11 times per construction-site session. No purely inertial signal can distinguish
  steady straight motion from a genuinely blocked chassis, and this project's simulated IMU has no sensor noise to even partially compensate
  for with a bias-subtraction scheme (a real gyro would need one; a 0.05 rad/s simulated bias was shown to mask real freezes in testing).
  On the curved ramp world this is what keeps cells at MARGINAL: all 8 HALTs across 21 runs on 2026-12-14 were stall latches. The sharp
  world had the same symptom from a different cause, the detector reading only `/scan_360` when it had barely 30 beams; it now takes
  movement from either LiDAR and the sharp cells pass 9 of 9. On the construction site the fix helps a little: with the
  two detectors run alternately, six sessions each, false latches fell from 14.5 to 11.2 per session (exact Mann-Whitney p = 0.002), all of
  it outside leg 3. Leg 3 is unchanged, 42.6 s latched against 42.0 s (p = 0.45). An earlier version of this entry compared batches months
  apart and reported no gain and a possible leg-3 rise; neither held side by side.
  Counting changed beams as extra movement evidence was tried first and rejected: it cut false latches to 8 per session but latched a
  creeping blocked chassis at 10.1 s and 10.7 s against an 8 s deadline. A 0.5 s persistence gate was tried next and also rejected. The
  curved latches are single scans that dip to 0.046-0.049 m against the 0.05 m threshold on a moving robot, and ignoring them gave a clean
  matrix, 21 PASS of 21 with no HALT. But the same gate confirmed that creeping blocked chassis at 8.9 s and 9.1 s, because the installed
  detector catches it on exactly such a single scan. The 8 s deadline is a harness constant, not a derived requirement; whether it is the
  right one is open (`validation/phase8/stall_false_latch/`).
- **`cmd_vel_watchdog_node.py` is a single point of failure for stopping the robot.** If it stops running, nothing publishes the robot's
  actuation topic at all - the robot holds its last command rather than actively stopping, because DiffDrive keeps the last command it was
  given indefinitely. **That is unchanged, and it is the part that matters.** What exists is detection, not a remedy: the watchdog is the only
  entry in `harness_guard.py`'s `REQUIRED_NODES`, so a guarded trial that loses it is marked not-a-result and `verify()` exits 4. That check
  used to share a loop with the RTF sampler, which blocks 4 s in `measure_rtf` and then waits 20 s, so a death went unnoticed for up to about
  24 s; it now runs on its own 0.5 s clock (measured at 0.04 s on a death, worst case 0.5 s). Two gaps remain: nothing acts on the detection,
  and an ordinary `ros2 launch` outside the harness has no monitor at all. The fix at the right layer is a command timeout on the DiffDrive
  plugin, requested as [gz-sim #4305](https://github.com/gazebosim/gz-sim/issues/4305). It was merged upstream on 2026-12-22 as
  `<max_command_age>` ([gz-sim #4339](https://github.com/gazebosim/gz-sim/pull/4339)), off by default and marked for backport to Harmonic.
  It is not in a Harmonic release yet, so it is not used or tested here; [#4](https://github.com/skunal3318/Ramp-Autonomy/issues/4) stays
  open until it is.
- **`/cmd_vel_scale` (from `state_machine_node.py`) has no consumer.** The MPPI profile switch provides an equivalent, planner-enforced speed
  limit per state, so this may be redundant rather than needing its own wiring - an open question for whenever planning work resumes, not a gap
  in what exists today.
- **The loaded leg-4 return-drive lateral drift is wide and characterized, not bounded.** 8 independent trials gave a range of 0.526-2.535 m
  with no active lateral correction on that leg (open-loop once the arc-turn hands off). This is why three props near the gate were removed
  permanently rather than margined against a single worst case - see `results.md`.
- **No tuning pass on `ramp_mode`/`transition_mode`'s exact speed and heading-tolerance numbers** beyond what's needed to prove the
  profile-switching mechanism itself works. The numbers are reasonable placeholders, not validated against a stated requirement.
