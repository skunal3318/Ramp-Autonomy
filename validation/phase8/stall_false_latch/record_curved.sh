#!/bin/bash
# Record scans and ground truth through the four curved cells, three runs each.
# See PREREGISTRATION_CURVED_DIPS.md.  usage: RAMP_WS=/path/to/ws ./record_curved.sh
WS=${RAMP_WS:?}; P8=$WS/validation/phase8; D=$P8/stall_false_latch; L=$D/curved_dips_logs
GUARD="python3 $P8/harness/harness_guard.py"; mkdir -p "$L"
source /opt/ros/jazzy/setup.bash; source "$WS/install/setup.bash"

cell() {  # label world payload_mass payload_cg
  $GUARD cleanup && $GUARD preflight || { echo "$1: host not clean"; return 2; }
  setsid nohup ros2 launch ramp_autonomy_bringup ramp_autonomy_bringup.launch.py world:="$2" payload_mass:="$3" \
      payload_cg_offset:="$4" headless:=true > "$L/$1_launch.log" 2>&1 < /dev/null &
  disown; sleep 25
  [[ "$(ros2 lifecycle get /controller_server 2>&1)" == *active* ]] || { echo "$1: controller never active"; $GUARD cleanup; return 2; }
  $GUARD verify > "$L/$1_verify.txt" 2>&1 || { echo "$1: verify failed"; $GUARD cleanup; return 2; }
  python3 "$WS/visualization/gt_pose_recorder.py" "$L/$1_gt.csv" ramp_world_curved & REC=$!
  python3 "$D/scan_recorder.py" "$L/$1_scans.jsonl" & SREC=$!
  $GUARD monitor "$L/$1_health.json" 900 & MON=$!
  GT_TRACE=1 timeout 220 python3 "$P8/validation_test_ekf_groundtruth.py" "$1" ramp_world_curved > "$L/$1_result.log" 2>&1
  echo "$1 exit=$?"
  kill "$MON" "$REC" "$SREC" 2>/dev/null; wait "$MON" "$REC" "$SREC" 2>/dev/null
  $GUARD summarize "$L/$1_health.json"; rc=$?; echo "$1 health rc=$rc"
  $GUARD cleanup; return $rc
}

for r in 1 2 3; do
  for spec in "curved_unloaded_normal curved 0.0 0.0" "curved_unloaded_mu045 curved_mu045_TESTONLY 0.0 0.0" \
              "curved_loaded_normal curved 100.0 0.1" "curved_loaded_mu045 curved_mu045_TESTONLY 100.0 0.1"; do
    set -- $spec
    [ "$(cat /sys/class/power_supply/A*/online | head -1)" = 1 ] || { echo "on battery, stopping"; exit 5; }
    cell "${1}_r$r" "$2" "$3" "$4" || { echo "${1}_r$r stopped by the guard, repeating once"; sleep 60; cell "${1}_r${r}b" "$2" "$3" "$4"; }
  done
done
echo RECORD CURVED DONE
