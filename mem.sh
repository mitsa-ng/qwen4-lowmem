#!/bin/sh
# Memory of the running llama-server. footprint = what macOS charges to the process (no clean file pages);
# rss also counts the file-mapped weights currently resident, which the system may drop under pressure.
cd "$(dirname "$0")" || exit 1
pid=$(cat logs/llama.pid) || exit 1
rss=$(ps -o rss= -p "$pid" | awk '{printf "%.2f", $1 / 1048576}')
# footprint can stall on a machine that is swapping hard, hence the alarm
fp=$(perl -e 'alarm 40; exec @ARGV' footprint "$pid" 2>/dev/null | awk '/phys_footprint:/ {print $2 $3}')
wired=$(vm_stat | awk '/wired/ {printf "%.2f", $NF * 16384 / 2^30}')
echo "footprint=${fp:-?}  rss=${rss}GiB  system_wired=${wired}GiB  swap_used=$(sysctl -n vm.swapusage | awk '{print $6}')"
