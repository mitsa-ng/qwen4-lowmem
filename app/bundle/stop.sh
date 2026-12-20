#!/bin/sh
L="$HOME/Library/Application Support/Qwen4/logs"
for p in "$L/dsh-web.pid" "$L/basalt.pid" "$L/llama.pid"; do
  pid=$(cat "$p" 2>/dev/null) && kill "$pid" 2>/dev/null && {
    # wait for the exit: a llama-server cancelling a task keeps port 8091 for a while, and the next start would lose the bind
    i=0; while kill -0 "$pid" 2>/dev/null && [ $i -lt 40 ]; do sleep 0.5; i=$((i + 1)); done
    kill -9 "$pid" 2>/dev/null
  }
  rm -f "$p"
done
# the billion-context plugin starts its own daemon and leaves it running; only this app's copy matches the path
pkill -f "Qwen4/dsh-home/profiles/[a-z]*/node_modules/billion-context/dist/index.js start"
exit 0
