#!/bin/bash
# Three passes of the 7-cell matrix on the current code. See PREREGISTRATION.md.
# usage: RAMP_WS=/path/to/ws [OUT=dir] [FIRST=n LAST=m] ./run_matrix_head.sh
WS=${RAMP_WS:?}; P8=$WS/validation/phase8; D=${OUT:-$P8/matrix_head}
FIRST=${FIRST:-1}; LAST=${LAST:-3}; MAX_ATTEMPTS=3
# Prints the ground-truth descent samples the completion criterion needs. It changes no behaviour.
export GT_TRACE=1

host_state() {
  echo "ac=$(cat /sys/class/power_supply/A*/online 2>/dev/null | head -1)" \
       "profile=$(powerprofilesctl get 2>/dev/null)" \
       "epp=$(cat /sys/devices/system/cpu/cpu0/cpufreq/energy_performance_preference 2>/dev/null)" \
       "load1=$(cut -d' ' -f1 /proc/loadavg)" "sha=$(git -C "$WS" rev-parse --short HEAD)" "at=$(date -Is)"
}

for pass in $(seq "$FIRST" "$LAST"); do
  for attempt in $(seq 1 $MAX_ATTEMPTS); do
    tag=pass${pass}; [ "$attempt" -gt 1 ] && tag=pass${pass}_attempt${attempt}
    L=$D/${tag}_logs; mkdir -p "$L"
    host_state > "$L/host_before.txt"
    [ "$(cat /sys/class/power_supply/A*/online | head -1)" = 1 ] || { echo "$tag: on battery, stopping"; exit 5; }
    LOGDIR=$L bash "$P8/run_matrix_regression_cleanhost.sh" > "$D/${tag}_full.log" 2>&1
    rc=$?
    host_state > "$L/host_after.txt"
    echo "$tag exit=$rc"
    [ $rc -eq 0 ] && break
    mv "$L" "$D/${tag}_STOPPED_logs"; mv "$D/${tag}_full.log" "$D/${tag}_STOPPED_full.log"
    sleep 90
  done
done
echo MATRIX HEAD DONE
