#!/bin/bash
# Live validation of a stall-detector change, in the order of its pre-registration:
# the real-wedge cell, the positive-control batch, then three matrix passes.
# usage: RAMP_WS=/path/to/ws [LABEL=beamcount BASE=70] ./run_validation.sh
# Normal sessions are numbered BASE+1.., freeze sessions BASE+11..
WS=${RAMP_WS:?}; P8=$WS/validation/phase8; D=$P8/stall_false_latch
LABEL=${LABEL:-beamcount}; BASE=${BASE:-70}; L=$D/validate_logs; [ "$LABEL" = beamcount ] || L=$D/${LABEL}_logs
GUARD="python3 $P8/harness/harness_guard.py"; SC=$P8/stall_detector_control; mkdir -p "$L"
source /opt/ros/jazzy/setup.bash; source "$WS/install/setup.bash"
# A hung ros2 daemon blocks every CLI call that goes through it (it cost one run 79 minutes).
# Lifecycle queries here and in the scripts this calls skip the daemon and cannot wait forever.
ROS2_BIN=$(command -v ros2); export ROS2_BIN
ros2() { if [ "$1" = lifecycle ]; then timeout 30 "$ROS2_BIN" "$@" --no-daemon; else "$ROS2_BIN" "$@"; fi; }
export -f ros2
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
for i in 1 2 3 4 5 6; do
  pl=loaded; [ $((i % 2)) -eq 0 ] && pl=unloaded
  for spec in "normal $pl $((BASE + i))" "freeze $pl $((BASE + 10 + i))"; do
  set -- $spec; ok=0
  for attempt in 1 2 3; do
    on_mains || { echo "on battery, stopping"; exit 5; }
    bash "$SC/run_session.sh" "$LABEL" "$1" "$2" "$3"; rc=$?
    echo "session $spec attempt $attempt rc=$rc"
    [ $rc -eq 0 ] && { ok=1; break; }
    sleep 90
  done
  [ $ok -eq 1 ] || { echo "POSITIVE CONTROL STOPPED at: $spec"; exit 2; }
  done
done
(cd "$SC" && python3 aggregate.py "$LABEL") > "$D/positive_control_$LABEL.txt" 2>&1

echo "### 3. matrix, three passes"
OUT=$L FIRST=1 LAST=3 bash "$P8/matrix_head/run_matrix_head.sh"
echo VALIDATION DONE
