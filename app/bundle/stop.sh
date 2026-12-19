#!/bin/sh
L="$HOME/Library/Application Support/Qwen4/logs"
for p in "$L/basalt.pid" "$L/llama.pid"; do
  [ -f "$p" ] && kill "$(cat "$p")" 2>/dev/null
  rm -f "$p"
done
