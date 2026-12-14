#!/bin/bash
# Round trips and missions on the current code. See PREREGISTRATION.md.
# usage: RAMP_WS=/path/to/ws ./run_missions.sh
WS=${RAMP_WS:?}; P8=$WS/validation/phase8; O=$P8/missions_either/run_logs; mkdir -p "$O"
G=$P8/delivery/guarded_run.sh; MR=$P8/fsm_multiramp/multiramp_nav2_test.py
export HG_LOW_RTF=0.85
on_mains() { [ "$(cat /sys/class/power_supply/A*/online | head -1)" = 1 ] || { echo "on battery, stopping"; exit 5; }; }
echo "host: profile=$(powerprofilesctl get) sha=$(git -C "$WS" rev-parse --short HEAD) at=$(date -Is)"

echo "### floor-1 round trips"
on_mains; bash "$G" "$O" rt_loaded   100.0 0.1 bash -c "cd $P8/construction_site_descent && python3 arc_turn_followpath_test_ekf.py $O/rt_loaded.csv"
on_mains; bash "$G" "$O" rt_unloaded 0.0   0.0 bash -c "cd $P8/construction_site_descent && python3 arc_turn_followpath_test_ekf.py $O/rt_unloaded.csv"
echo "### two-ramp MPPI trips"
on_mains; bash "$G" "$O" mr_unloaded 0.0   0.0 python3 "$MR" "$O/mr_unloaded.json" --legs all
on_mains; bash "$G" "$O" mr_loaded   100.0 0.1 python3 "$MR" "$O/mr_loaded.json" --legs all
echo "### ramp-2 traversal"
on_mains; bash "$G" "$O" ramp2_trav  0.0   0.0 bash -c "cd $P8/floor2 && python3 ramp2_traversal_test.py $O/ramp2_trav.csv"
echo "### delivery mission"
for i in 1 2 3; do
  on_mains; DETACHABLE=true bash "$G" "$O" mission$i 100.0 0.1 python3 "$P8/delivery/full_mission_test.py" "$O/mission$i.json"
done
echo MISSIONS DONE
