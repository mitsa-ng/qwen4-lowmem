#!/bin/sh
L="$HOME/Library/Application Support/Qwen4/logs"
for p in "$L/dsh-web.pid" "$L/basalt.pid" "$L/llama.pid"; do
  [ -f "$p" ] && kill "$(cat "$p")" 2>/dev/null
  rm -f "$p"
done
# the billion-context plugin starts its own daemon and leaves it running; only this app's copy matches the path
pkill -f "Qwen4/dsh-home/profiles/[a-z]*/node_modules/billion-context/dist/index.js start"
