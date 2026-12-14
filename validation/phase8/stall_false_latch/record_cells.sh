#!/bin/bash
# Record both LiDAR scans and ground-truth pose through three cells: two that
# false-latch on a moving robot and one on the unfixed geometry, where the robot
# really does wedge at the crest step. Exploratory; no verdict comes out of this.
# usage: RAMP_WS=/path/to/ws ./record_cells.sh
WS=${RAMP_WS:?}; P8=$WS/validation/phase8; D=$P8/stall_false_latch; L=$D/record_logs
GUARD="python3 $P8/harness/harness_guard.py"; mkdir -p "$L"
source /opt/ros/jazzy/setup.bash; source "$WS/install/setup.bash"

cell() {  # label world payload_mass payload_cg gz_world_name
  $GUARD cleanup && $GUARD preflight || { echo "$1: host not clean"; return 2; }
  setsid nohup ros2 launch ramp_autonomy_bringup ramp_autonomy_bringup.launch.py world:="$2" payload_mass:="$3" \
      payload_cg_offset:="$4" headless:=true > "$L/$1_launch.log" 2>&1 < /dev/null &
  disown; sleep 25
  [[ "$(ros2 lifecycle get /controller_server 2>&1)" == *active* ]] || { echo "$1: controller never active"; $GUARD cleanup; return 2; }
  $GUARD verify > "$L/$1_verify.txt" 2>&1 || { echo "$1: verify failed"; $GUARD cleanup; return 2; }
  python3 "$WS/visualization/gt_pose_recorder.py" "$L/$1_gt.csv" "$5" & REC=$!
  python3 "$D/scan_recorder.py" "$L/$1_scans.jsonl" & SREC=$!
  $GUARD monitor "$L/$1_health.json" 900 & MON=$!
  GT_TRACE=1 timeout 220 python3 "$P8/validation_test_ekf_groundtruth.py" "$1" "$5" > "$L/$1_result.log" 2>&1
  echo "$1 exit=$?"
  kill "$MON" "$REC" "$SREC" 2>/dev/null; wait "$MON" "$REC" "$SREC" 2>/dev/null
  $GUARD summarize "$L/$1_health.json"; echo "$1 health rc=$?"
  $GUARD cleanup
}

cell sharp_loaded_normal sharp 100.0 0.1 ramp_world_sharp
cell curved_loaded_normal curved 100.0 0.1 ramp_world_curved
cell curved_loaded_mu045_origgeom curved_mu045_origgeom_TESTONLY 100.0 0.1 ramp_world_curved
echo RECORD DONE
