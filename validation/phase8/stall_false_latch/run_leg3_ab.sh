#!/bin/bash
# Interleaved normal sessions on the detector before and after the either-LiDAR change.
# See PREREGISTRATION_LEG3.md.  usage: RAMP_WS=/path/to/ws ./run_leg3_ab.sh
WS=${RAMP_WS:?}; P8=$WS/validation/phase8; D=$P8/stall_false_latch; SC=$P8/stall_detector_control
N=$WS/src/ramp_autonomy_control/ramp_autonomy_control/motion_stall_detector_node.py
OLD=$D/motion_stall_detector_node.BEFORE_EITHER.py; NEW=$D/motion_stall_detector_node.BEFORE_LEG3AB.py
NEW_SHA=7e56215a8374a9fa; OLD_SHA=48625b76906f0bef
sha() { sha256sum "$1" | cut -c1-16; }
[ "$(sha "$N")" = $NEW_SHA ] && [ "$(sha "$OLD")" = $OLD_SHA ] || { echo "unexpected detector checksums, stopping"; exit 6; }
cp "$N" "$NEW"
restore() { cp "$NEW" "$N"; echo "restored detector: $(sha "$N")"; }
trap restore EXIT
for i in 1 2 3 4 5 6; do
  pl=loaded; [ $((i % 2)) -eq 0 ] && pl=unloaded
  for arm in abold abnew; do
    [ $arm = abold ] && cp "$OLD" "$N" || cp "$NEW" "$N"
    ok=0
    for attempt in 1 2 3; do
      [ "$(cat /sys/class/power_supply/A*/online | head -1)" = 1 ] || { echo "on battery, stopping"; exit 5; }
      bash "$SC/run_session.sh" $arm normal $pl $((110 + i)); rc=$?
      echo "$arm $pl $((110 + i)) detector=$(sha "$N") attempt $attempt rc=$rc"
      [ $rc -eq 0 ] && { ok=1; break; }
      sleep 90
    done
    [ $ok -eq 1 ] || { echo "STOPPED at $arm $pl $i"; exit 2; }
  done
done
echo LEG3 AB DONE
