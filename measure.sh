#!/bin/sh
# usage: ./measure.sh LABEL [llama-server flags...]   starts the stack with those flags, runs bench.py 3 times, stops it
cd "$(dirname "$0")" || exit 1
label=$1; shift
LLAMA_FLAGS="${LLAMA_FLAGS:--ngl 99}" ./start.sh "$@" >/dev/null || { echo "$label: start failed"; tail -5 logs/llama.log; exit 1; }
python3 bench.py "$label" 3 | tee -a logs/bench.jsonl
sysctl -n vm.swapusage
./stop.sh; sleep 6
