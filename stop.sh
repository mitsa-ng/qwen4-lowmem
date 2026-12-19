#!/bin/sh
cd "$(dirname "$0")" || exit 1
for p in logs/basalt.pid logs/llama.pid; do
  [ -f "$p" ] && kill "$(cat "$p")" 2>/dev/null
  rm -f "$p"
done
