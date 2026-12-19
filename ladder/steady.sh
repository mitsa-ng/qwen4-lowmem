#!/bin/sh
# Steady decode speed on the coding workload. usage: steady.sh LABEL 'llama flags'   env passes through
cd "$(dirname "$0")/.." || exit 1
label=$1
ev() { basalt/.venv/bin/python -c "
import sys; sys.path.insert(0, 'ladder'); import ladder
print('model_in_page_cache_gib', round(ladder.page_cache(ladder.MODEL, evict=$1), 2), 'ngram', round(ladder.page_cache(ladder.NGRAM, evict=$1), 2))"; }
ev True >/dev/null
LLAMA_FLAGS="$2 -ctk q8_0 -ctv q8_0 --cache-ram 1024 -lv 4" ./start.sh >/dev/null || { echo "$label: start failed"; exit 1; }
ev True >/dev/null   # drop the loader's read-ahead
{ python3 ladder/workload.py "$label" 1800 | cut -c1-210; ./mem.sh; ev False
  grep -a 'llama_moe_cache: ubatch <= 8\|direct I/O:' logs/llama.log | sed 's/.*llama_moe_cache: //'; } | tee -a ladder/out/steady.txt
./stop.sh; sleep 6; cp logs/llama.log "ladder/out/steady-$label.log"
