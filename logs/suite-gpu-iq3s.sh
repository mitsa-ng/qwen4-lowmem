#!/bin/bash
# Second full sample of the capability suite, 3-bit weights with everything on the GPU (the video's defaults).
cd "$(dirname "$0")/.." || exit 1
LLAMA_FLAGS='--cache-ram 1024 -lv 4' ./start.sh || exit 1
source ./env.sh
cd eval
TASK_TIMEOUT=3000 python3 run_agentic.py gpu-iq3s 01-textutil 02-ttlcache 03-schedule 05-loganalyze 06-ratelimit 07-routes
python3 run_single.py http://127.0.0.1:8092 swift-qwen4 graded/single-gpu-iq3s.jsonl
cd .. && ./mem.sh; sysctl -n vm.swapusage
cp logs/llama.log logs/llama-gpu-iq3s-suite.log; ./stop.sh
echo SUITE-DONE
