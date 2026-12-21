#!/bin/sh
# The app's copy of the project's start.sh: everything is read from the app, logs go to Application Support.
# Default is the fastest profile (all on the GPU, about 15 GiB). env: CTX, LLAMA_FLAGS (see the project's start.sh).
R="$(cd "$(dirname "$0")" && pwd)"
S="$HOME/Library/Application Support/Qwen4"
L="$S/logs"
# --cache-ram: one dsh conversation's saved state is ~600 MiB at 20k tokens, so 2048 keeps ~3 of them and
# switching conversations need not re-read a whole prompt.
# the app's 模式 menu writes $S/mode; LLAMA_FLAGS from the environment wins over it
if [ -z "$LLAMA_FLAGS" ] && [ "$(cat "$S/mode" 2>/dev/null)" = light ]; then
  export LLAMA_MOE_CACHE_DIRECT_IO=1
  LLAMA_FLAGS='-ngl 99 -cmoe --moe-cache-mib 2048 -ctk q8_0 -ctv q8_0 --cache-ram 2048'
elif [ -z "$LLAMA_FLAGS" ] && [ "$(cat "$S/mode" 2>/dev/null)" = half ]; then
  # the 2-bit file all on the GPU, 128k context in a 4-bit KV cache, no host prompt cache: 11.8 GiB pinned (the hard
  # limit is 12), 22 tok/s; perplexity +5% for 2-bit weights, +1.4% more for the 4-bit KV (NOTES.md)
  MODEL=Swift-Qwen4-35B-A3B-IQ2_XXS-00001-of-00002.gguf CTX=${CTX:-131072}
  LLAMA_FLAGS='-ngl 99 -ub 512 -b 512 -ctk q4_0 -ctv q4_0 --cache-ram 0'
elif [ -z "$LLAMA_FLAGS" ] && [ "$(cat "$S/mode" 2>/dev/null)" = code ]; then
  # Qwen3.8-Flash-Next GSQ-RCO Coder, abliterated in its weights (Abiray), 27.8 GiB: dense layers and a 3.5 GiB expert
  # cache on the GPU, the other experts read from the SSD with direct I/O. --no-repack: repacking moved 8.6 GiB of
  # experts into anonymous CPU memory that swapped under the cap and halved the speed. 256k context (36 of 48 layers
  # keep no KV), 11.8 GiB pinned, 2.6-3 tok/s, prompt 62 tok/s (NOTES.md)
  export LLAMA_MOE_CACHE_DIRECT_IO=1
  MODEL=coder/Qwen3.8-Flash-Next-Orca-Abliterated-Coder-IQ1_M-00001-of-00002.gguf
  PLE=coder/Qwen3.8-Flash-Next-GSQ-RCO-IQ1_M-00002-of-00002.gguf CTX=${CTX:-262144}
  LLAMA_FLAGS='-ngl 99 -cmoe --no-repack --moe-cache-mib 3584 -ub 1024 -b 1024 -ctk q4_0 -ctv q4_0 --cache-ram 0'
elif [ -z "$LLAMA_FLAGS" ] && [ "$(cat "$S/mode" 2>/dev/null)" = coder4 ]; then
  # Qwen4-35B-A3B Coder, abliterated (master-is-six, mradermacher i1-IQ2_S): the same 3B-active model as the 12 GiB
  # mode; its n-gram table is inside the file and is read lazily, not pinned. 96k: 128k pinned 12.11 GiB, 96k 11.73.
  # 18-22 tok/s, prompt 175-214 tok/s (NOTES.md)
  MODEL=coder4/Qwen4-35B-A3B-Coder-Uncensored-Abliterated.i1-IQ2_S.gguf PLE=none CTX=${CTX:-98304}
  LLAMA_FLAGS='-ngl 99 -ub 512 -b 512 -ctk q4_0 -ctv q4_0 --cache-ram 0'
fi
# dsh and billion-context plan their compression against the context window: give them this mode's
CTX=${CTX:-65536}
sed -i '' -E "s/contextWindow: [0-9]+/contextWindow: $CTX/" "$S"/dsh-home/profiles/*/cordis.patch.yml 2>/dev/null
sed -i '' -E "s/\"context\": [0-9]+/\"context\": $CTX/" "$S/xdg/config/billion-context/billion-context.json" 2>/dev/null
"$R/stop.sh" >/dev/null 2>&1
for port in 8091 8092 8093; do
  curl -s -m 2 -o /dev/null "http://127.0.0.1:$port/" && { echo "port $port is still in use by another program; quit it and reopen Qwen4"; exit 1; }
done
mkdir -p "$L"
# the weights (about 70 GB) live outside the app, so that signing the app does not hash them; an app that still
# carries its own models/ uses those
D="$R/models"; [ -d "$D" ] || D="$S/models"
# the n-gram table: a separate file, or none when the model file carries its own
if [ "$PLE" = none ]; then set --; else set -- --ple "$D/${PLE:-Swift-Qwen4-35B-A3B-engram-IQ4_NL.gguf_file}"; fi
nohup "$R/engine/llama-server" -m "$D/${MODEL:-Swift-Qwen4-35B-A3B-GSQ-RCO-IQ3_S.gguf}" \
  "$@" --host 127.0.0.1 --port 8091 \
  -c "$CTX" -np 1 ${LLAMA_FLAGS:---cache-ram 2048} > "$L/llama.log" 2>&1 &
echo $! > "$L/llama.pid"
i=0
until curl -sf http://127.0.0.1:8091/health >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -gt 300 ] && { echo "llama-server did not come up, see $L/llama.log"; exit 1; }
  kill -0 "$(cat "$L/llama.pid")" 2>/dev/null || { echo "llama-server exited, see $L/llama.log"; exit 1; }
  sleep 2
done
# sampling defaults are the model card's; a request's own fields win
cd "$R/basalt" || exit 1
# --fit-max-tokens: a prompt near the window gets a shorter max_tokens instead of a 400, so billion-context's
# emergency compress nudge reaches the model (a 400 there ended a 113k-token test, NOTES.md)
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$R/site-packages" nohup "$R/python/bin/python3.13" -m serve.server \
  --llama-url http://127.0.0.1:8091 --tokenizer "$R/tok/tokenizer" --alias swift-qwen4 --port 8092 \
  --temperature 1.0 --top-p 0.95 --top-k 20 --fit-max-tokens > "$L/basalt.log" 2>&1 &
echo $! > "$L/basalt.pid"
i=0
until curl -sf http://127.0.0.1:8092/health >/dev/null 2>&1; do
  i=$((i + 1)); [ $i -gt 30 ] && { echo "basalt did not come up, see $L/basalt.log"; exit 1; }
  sleep 1
done
# DeepSeek Harness' own browser UI, on the same model; it prints its login URL (with a token) once it listens
mkdir -p "$HOME/Qwen4-workspace" && cd "$HOME/Qwen4-workspace" || exit 1
rm -f "$L/dsh-web.url"
# full access: the agent operates this Mac (bash anywhere, apps) without asking per command; the UI can switch it back
DSH_PERMISSION_MODE=danger-full-access nohup "$R/dsh.sh" --profile web --patch "$R/web.patch.yml" --no-open --host 127.0.0.1 --port 8093 > "$L/dsh-web.log" 2>&1 &
echo $! > "$L/dsh-web.pid"
i=0
until sed -n 's/^dsh web: //p' "$L/dsh-web.log" | grep -q .; do
  i=$((i + 1)); [ $i -gt 120 ] && { echo "dsh web did not come up, see $L/dsh-web.log"; exit 1; }
  kill -0 "$(cat "$L/dsh-web.pid")" 2>/dev/null || { echo "dsh web exited, see $L/dsh-web.log"; exit 1; }
  sleep 1
done
sed -n 's/^dsh web: //p' "$L/dsh-web.log" | head -1 > "$L/dsh-web.url"
echo "ready: basalt http://127.0.0.1:8092 (OpenAI /v1, Anthropic /v1/messages) on llama.cpp http://127.0.0.1:8091, dsh web $(cat "$L/dsh-web.url")"
