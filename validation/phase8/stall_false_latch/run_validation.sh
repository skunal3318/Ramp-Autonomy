#!/bin/bash
# Live validation of the beam-count change, in the order of PREREGISTRATION.md:
# the real-wedge cell, the positive-control batch, then three matrix passes.
# usage: RAMP_WS=/path/to/ws ./run_validation.sh
WS=${RAMP_WS:?}; P8=$WS/validation/phase8; D=$P8/stall_false_latch; L=$D/validate_logs
GUARD="python3 $P8/harness/harness_guard.py"; SC=$P8/stall_detector_control; mkdir -p "$L"
source /opt/ros/jazzy/setup.bash; source "$WS/install/setup.bash"
on_mains() { [ "$(cat /sys/class/power_supply/A*/online | head -1)" = 1 ]; }

echo "### 1. real wedge on the unfixed geometry"
for attempt in 1 2 3; do
  on_mains || { echo "on battery, stopping"; exit 5; }
  $GUARD cleanup && $GUARD preflight || { sleep 60; continue; }
  setsid nohup ros2 launch ramp_autonomy_bringup ramp_autonomy_bringup.launch.py world:=curved_mu045_origgeom_TESTONLY payload_mass:=100.0 \
      payload_cg_offset:=0.1 headless:=true > "$L/wedge_launch.log" 2>&1 < /dev/null &
  disown; sleep 25
  [[ "$(ros2 lifecycle get /controller_server 2>&1)" == *active* ]] || { $GUARD cleanup; continue; }
  $GUARD verify > "$L/wedge_verify.txt" 2>&1 || { $GUARD cleanup; sleep 60; continue; }
  python3 "$WS/visualization/gt_pose_recorder.py" "$L/wedge_gt.csv" ramp_world_curved & REC=$!
  $GUARD monitor "$L/wedge_health.json" 900 & MON=$!
  GT_TRACE=1 timeout 220 python3 "$P8/validation_test_ekf_groundtruth.py" wedge ramp_world_curved > "$L/wedge_result.log" 2>&1
  kill "$MON" "$REC" 2>/dev/null; wait "$MON" "$REC" 2>/dev/null
  $GUARD summarize "$L/wedge_health.json"; rc=$?; $GUARD cleanup
  [ $rc -eq 0 ] && { echo "wedge done"; break; }
done

echo "### 2. positive control: 6 normal and 6 freeze sessions"
for spec in "normal loaded 71" "freeze loaded 81" "normal unloaded 72" "freeze unloaded 82" \
            "normal loaded 73" "freeze loaded 83" "normal unloaded 74" "freeze unloaded 84" \
            "normal loaded 75" "freeze loaded 85" "normal unloaded 76" "freeze unloaded 86"; do
  set -- $spec; ok=0
  for attempt in 1 2 3; do
    on_mains || { echo "on battery, stopping"; exit 5; }
    bash "$SC/run_session.sh" beamcount "$1" "$2" "$3"; rc=$?
    echo "session $spec attempt $attempt rc=$rc"
    [ $rc -eq 0 ] && { ok=1; break; }
    sleep 90
  done
  [ $ok -eq 1 ] || { echo "POSITIVE CONTROL STOPPED at: $spec"; exit 2; }
done
(cd "$SC" && python3 aggregate.py beamcount) > "$D/positive_control_beamcount.txt" 2>&1

echo "### 3. matrix, three passes"
OUT=$D FIRST=1 LAST=3 bash "$P8/matrix_head/run_matrix_head.sh"
echo VALIDATION DONE
