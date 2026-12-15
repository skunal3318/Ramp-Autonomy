#!/bin/bash
# Idle and driving real-time factor on the balanced and performance power profiles.
# See PREREGISTRATION_PROFILE.md.  usage: RAMP_WS=/path/to/ws ./profile_ab.sh
WS=${RAMP_WS:?}; P8=$WS/validation/phase8; D=$P8/rtf_variance; O=$D/profile_ab; mkdir -p "$O"
START=$(powerprofilesctl get); trap 'powerprofilesctl set "$START"' EXIT
source /opt/ros/jazzy/setup.bash; source "$WS/install/setup.bash"
on_mains() { [ "$(cat /sys/class/power_supply/A*/online | head -1)" = 1 ] || { echo "on battery, stopping"; exit 5; }; }
for i in 1 2 3 4; do
  for prof in balanced performance; do
    on_mains; powerprofilesctl set $prof; sleep 20
    python3 "$D/rtf_repeats.py" construction_site 1 "$O/idle_${prof}_$i.csv" > "$O/idle_${prof}_$i.log" 2>&1
    echo "idle $prof $i exit=$? epp=$(cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference)"
  done
done
on_mains; powerprofilesctl set balanced; sleep 20
HG_LOW_RTF=0.85 bash "$P8/delivery/guarded_run.sh" "$O" mr_loaded_balanced 100.0 0.1 \
    python3 "$P8/fsm_multiramp/multiramp_nav2_test.py" "$O/mr_loaded_balanced.json" --legs all
echo PROFILE AB DONE
