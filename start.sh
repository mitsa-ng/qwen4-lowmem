#!/bin/sh
# Starts llama.cpp (Metal) with the Qwen4 weights, then basalt's server on top of it.
# usage: ./start.sh [extra llama-server flags...]      env: CTX (default 65536), LLAMA_FLAGS, MODEL, NGRAM
# NGRAM= (empty) is for a split GGUF whose second part already is the n-gram table.
# Default profile: weights stay file-mapped on the CPU, 8-bit KV, 1 GiB prompt cache. About 3 GiB private,
# plus 9 to 11 GiB of the weights in the page cache once it has run. Other profiles (numbers in REPORT.md):
#   fastest, all on the GPU, about 15 GiB:  LLAMA_FLAGS='--cache-ram 1024'
#   hard ceiling, dense layers on the GPU and an N MiB expert cache, experts read with direct I/O:
#     LLAMA_MOE_CACHE_DIRECT_IO=1 LLAMA_FLAGS='-ngl 99 -cmoe --moe-cache-mib 2048 -ctk q8_0 -ctv q8_0 --cache-ram 1024'
cd "$(dirname "$0")" || exit 1
./stop.sh >/dev/null 2>&1
mkdir -p logs
MODEL=${MODEL:-models/Swift-Qwen4-35B-A3B-GSQ-RCO-IQ3_S.gguf}
NGRAM=${NGRAM-models/Swift-Qwen4-35B-A3B-engram-IQ4_NL.gguf_file}
[ -d tok/tokenizer ] || basalt/.venv/bin/python basalt/tools/tokenizer.py --gguf "$MODEL" --out tok || exit 1
nohup llama.cpp/build/bin/llama-server -m "$MODEL" ${NGRAM:+--ple "$NGRAM"} --host 127.0.0.1 --port 8091 \
  -c "${CTX:-65536}" -np 1 ${LLAMA_FLAGS:--ngl 0 -ctk q8_0 -ctv q8_0 --cache-ram 1024} "$@" > logs/llama.log 2>&1 &
echo $! > logs/llama.pid
i=0
until curl -sf http://127.0.0.1:8091/health >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -gt 300 ] && { echo "llama-server did not come up, see logs/llama.log"; exit 1; }
  kill -0 "$(cat logs/llama.pid)" 2>/dev/null || { echo "llama-server exited, see logs/llama.log"; exit 1; }
  sleep 2
done
# sampling defaults are the model card's; a request's own fields win
(cd basalt || exit 1
 nohup .venv/bin/python -m serve.server --llama-url http://127.0.0.1:8091 --tokenizer ../tok/tokenizer \
   --alias swift-qwen4 --port 8092 --temperature 1.0 --top-p 0.95 --top-k 20 > ../logs/basalt.log 2>&1 &
 echo $! > ../logs/basalt.pid)
i=0
until curl -sf http://127.0.0.1:8092/health >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -gt 30 ] && { echo "basalt did not come up, see logs/basalt.log"; exit 1; }
  sleep 1
done
echo "ready: basalt http://127.0.0.1:8092 (OpenAI /v1, Anthropic /v1/messages) on llama.cpp http://127.0.0.1:8091"
